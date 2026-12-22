"""Compile the self-contained Setup EXE with Windows' own C# compiler (.NET Framework 4.x csc.exe; no SDK needed).
The patch JSON is embedded uncompressed as the resource "patch.json", next to the small "Uninstall.exe".

usage: python -I installer/build_setup.py <patch.json> <out.exe>
"""
import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("game", HERE.parent / "tools" / "game" / "game.py")
game = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(game)
# The movies' English lettering (made by tools/game/movies.py), embedded as "movies.dat". Without it Setup keeps the
# original movies and reports a warning (test builds only; the release check must require it).
MOVIES = HERE.parent / "translation" / "movies.dat"
# Compiled together. MovieConvert.cs, MovieEdits.cs, Cinepak.cs, CinepakEnc.cs and AviIO.cs put the lettering into the
# movies; MovieHook.cs connects them to Setup.
SOURCES = ["setup.cs", "SetupUI.cs", "DiscImage.cs", "Is6Cab.cs", "MovieHook.cs", "MovieConvert.cs", "MovieEdits.cs",
           "Cinepak.cs", "CinepakEnc.cs", "AviIO.cs"]
_WIN = Path(r"C:\Windows\Microsoft.NET")
FW = next((d for d in (_WIN / "Framework64" / "v4.0.30319", _WIN / "Framework" / "v4.0.30319") if (d / "csc.exe").exists()),
          _WIN / "Framework64" / "v4.0.30319")
REFS = ["System.dll", "System.Core.dll", "System.Drawing.dll", "System.Windows.Forms.dll", "System.Web.Extensions.dll",
        "System.IO.Compression.dll"]


def build(patch_json: Path, out: Path, movies: Path = MOVIES) -> Path:
    """Setup carries the patch as plain JSON (not compressed: the file can be inspected, and the result doesn't depend on
    the Python version's zlib) and a small Uninstall.exe: the same sources compiled without the patch and the movies."""
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        app = Path(td) / "App.cs"
        app.write_text(game.setup_constants(), encoding="utf-8", newline="\n")
        man = Path(td) / "setup.manifest"
        man.write_text((HERE / "setup.manifest").read_text(encoding="utf-8").replace("{SLUG}", game.SLUG)
                       .replace("{TITLE}", game.PRODUCT + " Setup").replace("{VERSION}", game.VERSION + ".0"),
                       encoding="utf-8", newline="\n")

        def compile_exe(name: str, resources: list) -> bytes:
            exe = Path(td) / name                          # csc stores this name in the file: never the caller's
            cmd = [str(FW / "csc.exe"), "/nologo", "/optimize+", "/warnaserror+", "/platform:anycpu", "/target:winexe",
                   "/debug-", "/out:" + str(exe), "/win32manifest:" + str(man)]
            cmd += [f"/resource:{p},{n}" for p, n in resources]
            cmd += ["/r:" + str(FW / r) for r in REFS]
            cmd += [str(app)] + [str(HERE / s) for s in SOURCES]
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode:
                raise SystemExit("csc failed:\n" + r.stdout + r.stderr)
            return reproducible(exe.read_bytes())

        un = Path(td) / "un.bin"
        un.write_bytes(compile_exe("Uninstall.exe", []))
        res = [(patch_json, "patch.json"), (un, "Uninstall.exe")]
        if movies.exists():
            res.append((movies, "movies.dat"))
        else:
            print("note: no movies.dat, so the movies keep their original lettering")
        out.write_bytes(compile_exe(game.SLUG + "Setup.exe", res))
    return out


def reproducible(b: bytes) -> bytes:
    """The .NET Framework csc has no /deterministic: it stamps the build time into the PE header and a random module
    id (MVID) into the metadata, mostly the same id also as text in "<PrivateImplementationDetails>{...}". Replace them with
    values derived from the rest of the file, so the same sources always give the same Setup (release check)."""
    import hashlib
    import re
    import struct
    import uuid
    b = bytearray(b)
    pe = struct.unpack_from("<I", b, 0x3C)[0]
    struct.pack_into("<I", b, pe + 8, 0)                      # TimeDateStamp
    # the module id: first entry of the #GUID stream of the metadata, found through the CLI header
    sections, count = pe + 24 + struct.unpack_from("<H", b, pe + 20)[0], struct.unpack_from("<H", b, pe + 6)[0]

    def offset(rva: int) -> int:
        for i in range(count):
            size, va, raw, at = struct.unpack_from("<4I", b, sections + 40 * i + 8)
            if va <= rva < va + max(size, raw):
                return rva - va + at
        raise SystemExit("reproducible: address outside the sections")

    cli = offset(struct.unpack_from("<I", b, pe + 24 + (208 if struct.unpack_from("<H", b, pe + 24)[0] == 0x10B else 224))[0])
    root = offset(struct.unpack_from("<I", b, cli + 8)[0])
    p = root + 16 + struct.unpack_from("<I", b, root + 12)[0]
    streams, p = struct.unpack_from("<H", b, p + 2)[0], p + 4
    guid = None
    for _ in range(streams):
        start = struct.unpack_from("<I", b, p)[0]
        end = b.index(0, p + 8)
        if b[p + 8:end] == b"#GUID":
            guid = root + start
        p += 8 + (end - p - 8) // 4 * 4 + 4
    if guid is None:
        raise SystemExit("reproducible: the module id was not found")
    mvid = bytes(b[guid:guid + 16])
    text = str(uuid.UUID(bytes_le=mvid)).upper().encode("ascii")
    named = [m.start() for m in re.finditer(re.escape(text), b)]    # none if the sources have no constant arrays
    for i in named:
        b[i:i + 36] = b"0" * 36
    b[guid:guid + 16] = bytes(16)
    new = uuid.UUID(bytes=hashlib.sha256(bytes(b)).digest()[:16], version=4)
    b[guid:guid + 16] = new.bytes_le
    for i in named:
        b[i:i + 36] = str(new).upper().encode("ascii")
    return bytes(b)



if __name__ == "__main__":
    print(build(Path(sys.argv[1]), Path(sys.argv[2])))
