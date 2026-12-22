"""English for the five sample restaurants (sample/*.bi3). Same method as our Bistro 2 edition.

The saves are MFC CArchive streams. Text is stored as CStrings (length byte, or 0xFF + u16, then Big5 bytes), already
processed by the game: '%n' became CRLF, '%%' became '%', a lone '%' was dropped. The saves also hold stale buffer slack
with fragments of script files; those are not CStrings the game reads.

A CString is replaced only when its whole text is a known text of the game's scripts, so a byte run that only looks like
a length prefix is never touched. 
usage: python -I -X utf8 tools/game/samples.py <game folder> <out folder>
"""
import csv
import hashlib
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools" / "exe"), str(Path(__file__).resolve().parent)]
import currency  # noqa: E402
import units  # noqa: E402

EXTRA = {  # texts of older scripts: sha1[:12] of the bytes -> English, or "@" and the id of the text that replaced it
    "6f2cb4deb3e2": '@Menu/Edo/J5/R0Edo3.men:31:0',
    "51220f23ae6a": '@Menu/Jyo/J2/R1Zyo7.men:31:0',
    "70ea12cb79f5": "What a rare guest!\r\nNakatomi no Kamatari (614-669)\r\nIn the mid-7th century the Soga clan aimed to seize power. Kamatari brought them down and carried out the Taika Reform, ending private ownership of land and reshaping the state. Given the name Fujiwara, he laid the ground for his clan's later glory.",
    "44849a2ed150": '@Menu/Edo/J5/R1Edo6.men:31:0',
    "e04738216d52": '@Menu/Edo/J5/R0Edo1.men:31:0',
    "8df0e4209141": '@Menu/Edo/J5/R1Edo4.men:31:0',
    "a1bd47a5f750": '@Menu/Edo/J5/R1Edo5.men:31:0',
    "dc0f9847f338": '@Menu/Edo/J5/R3Edo10.men:31:0',
    "5ebbe68db538": '@Menu/Edo/J5/R3Edo7.men:31:0',
    "531da711bd53": 'Local Magazine Ranking Up',
    "96140ade3110": 'You went up in the magazine ranking and won ¥1 million!',
    "b030d434e85b": '@Menu/Hei/J7/R0Hei1.men:31:0',
    "9862366f2d7c": 'Muginawa Noodles',
    "23a194ddd8ab": '@Menu/Hei/J7/R0Hei2.men:31:0',
    "743895255651": '@Menu/Hei/J7/R0Hei3.men:31:0',
    "1c11232c5786": '@PERSON/Jyo/WAITER/R0WTJ02.PSN:19:0',
    "aac2351457f3": '@PERSON/Jyo/WAITER/R0WTJ03.PSN:19:0',
    "c7dbdc23acb2": '@Menu/Jyo/J2/R0Zyo1.men:31:0',
    "86a00b9139e1": '@Menu/Jyo/J2/R0Zyo2.men:31:0',
    "ae1eefc64682": '@Menu/Jyo/J2/R1Zyo5.men:31:0',
    "117c8c7d66b6": '@Menu/Jyo/J2/R1Zyo6.men:31:0',
    "e2c74e8d9bd8": '@Menu/Jyo/J2/R1Zyo8.men:31:0',
    "06c0941f32fb": '@Menu/Jyo/J2/R2Zyo10.men:31:0',
    "762ad77d6f38": '@Menu/Jyo/J2/R2Zyo9.men:31:0',
    "2fdca5539d62": 'Miso Soup',
    "2e08824a3ce6": '@Menu/Sen/J3/R0Sen1.men:31:0',
    "9ee04a144bfe": '@Menu/Sen/J3/R0Sen2.men:31:0',
    "38c90614ea83": '@Menu/Sen/J3/R0Sen3.men:31:0',
    "40c421614e75": '@Menu/Tai/J4/R0Tai1.men:31:0',
    "bf6fbfd35a27": "Pretty nice in here.\r\nIt's so spacious in here!\r\nWow, that's cheap!",
    "b483e8ae7359": "Jomon",                            # restaurant name: 30 spaces and one stray character
    "445b2daf2ec2": "What an unpleasant place.\r\nIt's so spacious in here!",
}


def processed(s):
    """Text as the game keeps it after reading a script line: %n -> CRLF, %% -> %, other '%' dropped."""
    out, i = [], 0
    while i < len(s):
        if s[i] == "%" and i + 1 < len(s):
            nx = s[i + 1]
            if nx == "n":
                out.append("\r\n")
                i += 2
                continue
            if nx == "%":
                out.append("%")
                i += 2
                continue
            i += 1
            continue
        out.append(s[i])
        i += 1
    return "".join(out)


def text_map(base):
    """Processed source bytes -> processed English, for every script text."""
    en = {}
    for p in (ROOT / "translation").glob("scripts_*.tsv"):
        with open(p, encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE):
                en[r["id"]] = r["en"].replace("\\n", "\r\n").replace("\\t", "\t")
    m = {}
    for rel, ln0, n, _, src, _ in units.iter_units(str(base)):
        e = en.get(units.uid(rel, ln0, n))
        if e is None:
            continue
        if e.endswith('"') and not src.endswith(b'"'):      # closes a quote that the original leaves open
            e = e[:-1]
        key = processed(src.decode("latin-1")).encode("latin-1")
        m.setdefault(key, processed(e))
        m.setdefault(key + b"\r\n", processed(e) + "\r\n")     # some texts are kept with a line break at the end
    for k, e in EXTRA.items():
        m[k] = processed(en[e[1:]]) + "\r\n" if e[0] == "@" else e
    return m


def cstrings(b):
    """Yield (prefix_offset, text_offset, length) for every length-prefixed byte run of Big5/ASCII text."""
    pat = re.compile(rb"(?:[\x81-\xfe][\x40-\xfe]|[\x20-\x7e\r\n\t])+")
    for i in range(len(b) - 2):
        n, st = b[i], i + 1
        if n == 0xFF:
            n, st = struct.unpack_from("<H", b, i + 1)[0], i + 3
        if n < 2 or st + n > len(b):
            continue
        s = b[st:st + n]
        if re.search(rb"[\x81-\xfe]", s) and pat.fullmatch(s):
            yield i, st, n


def pack(raw):
    return (bytes([len(raw)]) if len(raw) < 0xFF else b"\xff" + struct.pack("<H", len(raw))) + raw


def translate(b, tmap):
    hits = []
    for i, st, n in cstrings(b):
        s = b[st:st + n]
        en = tmap.get(s) or tmap.get(s.rstrip(b"\t ")) or tmap.get(hashlib.sha1(s).hexdigest()[:12])
        if en:
            hits.append((i, st, n, en))
    for a, c in zip(hits, hits[1:]):
        if c[0] < a[1] + a[2]:
            raise ValueError(f"sample: overlapping strings at {a[0]:#x} / {c[0]:#x}")
    out = bytearray(b)
    for i, st, n, en in reversed(hits):
        out[i:st + n] = pack(currency.encode_text("sample", en).encode("ascii"))
    return bytes(out), len(hits)


def leftovers(b):
    """Real Big5 texts still in a sample. Pieces of script files in unused buffer space (with "[section]") do not count."""
    end = 0
    for i, st, n in cstrings(b):
        t = b[st:st + n].decode("cp950", "replace")
        han = sum("\u4e00" <= c <= "\u9fff" for c in t)
        if i >= end and han >= 2 and han >= len(t) * 0.35 and "\ufffd" not in t:
            end = st + n
            if "[" not in t and "]" not in t:
                yield f"{hashlib.sha1(b[st:st + n]).hexdigest()[:12]} at {i:#x}"


def build(base, out, log):
    tmap = text_map(base)
    for p in sorted((Path(base) / "sample").glob("*.bi3")):
        new, n = translate(p.read_bytes(), tmap)
        (Path(out) / "sample" / p.name).write_bytes(new)
        if left := list(leftovers(new)):
            raise ValueError(f"sample {p.name}: untranslated: {left}")
        if not new[13:13 + new[12]].isascii():             # the restaurant's name, right after the file mark
            raise ValueError(f"sample {p.name}: the restaurant's name is not in English")
        log.append(f"sample {p.name}: {n} texts, none left untranslated")


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2], lines := [])
    print("\n".join(lines))
