"""Write every translatable text of the game as TSV (id, kind, sha1, source) for the translators. The output holds the
original text: it goes to work/ only, never to git.

  scripts.tsv  units of the script files (tools/game/units.py); sha1 over the raw bytes
  exe.tsv      menus, dialogs, string table, start-up items of lists (sha1 over UTF-16LE) and .data strings
               (id data:<sha1>, raw bytes)

usage: <venv python with pefile> -I tools/game/extract_text.py <clean game folder> <out folder>
"""
import hashlib
import os
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "exe")]
import dump_res  # noqa: E402
import game  # noqa: E402
import pefile  # noqa: E402
import units  # noqa: E402

BIG5 = re.compile(rb"[\xa1-\xf9][\x40-\x7e\xa1-\xfe]")


def data_strings(pe):
    """Big5 strings in .data/.rdata that exactly one absolute dword in the image points to (the EXE has no
    relocations, so references are found by value). Returns dicts va, bytes, room, refs, text, raw."""
    img, base, rows = pe.get_memory_mapped_image(), pe.OPTIONAL_HEADER.ImageBase, []
    for s in pe.sections:
        if s.Name.rstrip(b"\0") not in (b".data", b".rdata"):
            continue
        d = s.get_data()
        for m in re.finditer(rb"[^\x00]{2,}\x00", d):
            b = m.group()[:-1]
            if not BIG5.search(b):
                continue
            try:
                t = b.decode("big5")
            except UnicodeDecodeError:
                continue
            if sum(1 for c in t if ord(c) > 0x3000) < 2:
                continue
            va = base + s.VirtualAddress + m.start()
            refs = [base + r.start() for r in re.finditer(re.escape(struct.pack("<I", va)), img)]
            if len(refs) != 1:
                continue
            end = m.end()
            while end < len(d) and d[end] == 0:
                end += 1
            rows.append({"va": va, "bytes": len(b), "room": min(end - m.start() - 1, len(b) + 3 & ~3),
                         "refs": refs, "text": t, "raw": b})
    return rows


def dlginit(pe):
    """Start-up items of combo and list boxes (RT_DLGINIT): [(dialog id, record number, control id, raw text bytes)].
    build.py numbers the records the same way."""
    out = []
    for t in pe.DIRECTORY_ENTRY_RESOURCE.entries:
        for e in t.directory.entries if t.id == 240 else ():
            for lang in e.directory.entries:
                d, q, i = pe.get_data(lang.data.struct.OffsetToData, lang.data.struct.Size), 0, 0
                while q + 8 <= len(d) and struct.unpack_from("<H", d, q)[0]:
                    ctl, _msg, n = struct.unpack_from("<HHI", d, q)
                    out.append((e.id, i, ctl, d[q + 8:q + 8 + n].split(b"\0")[0]))
                    q, i = q + 8 + n, i + 1
    return out


def flat(t):
    return t.replace("\t", " ").replace("\r", "").replace("\n", " / ")


def main(gamedir, out):
    os.makedirs(out, exist_ok=True)
    n = 0
    with open(Path(out) / "scripts.tsv", "w", encoding="utf-8", newline="\n") as fh:
        fh.write("id\tkind\tsha1\tsource\n")
        for rel, ln0, k, _, b, t in units.iter_units(gamedir):
            fh.write(f"{units.uid(rel, ln0, k)}\tscript\t{units.h(b)}\t{flat(t)}\n")
            n += 1
    exe, dst = str(Path(gamedir) / game.EXE), str(Path(out) / "exe.tsv")
    dump_res.main(exe, dst)
    pe = pefile.PE(exe)
    rows, lists = data_strings(pe), 0
    with open(dst, "a", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            h = hashlib.sha1(r["raw"]).hexdigest()[:12]
            fh.write(f"data:{h}\tdata:{r['room']}\t{h}\t{flat(r['text'])}\n")
        for rid, i, ctl, b in dlginit(pe):
            if b.isascii():
                continue
            try:
                s = b.decode("big5")
            except UnicodeDecodeError:
                s = b.decode("shift_jis", "replace")         # Japanese leftovers, read as build.py reads them
            fh.write(f"dlginit:{rid}:{i}\tdlginit:{ctl}\t{hashlib.sha1(s.encode('utf-16le')).hexdigest()[:12]}\t{flat(s)}\n")
            lists += 1
    print(f"{n} script units, {lists} list items, {len(rows)} data strings -> {out}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
