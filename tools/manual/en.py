"""Data files of the game with the English of translation/ in place of the original text.

lines(rel) returns the lines of a script without comments; every translated text stands between LQ and RQ.
usage: python -I en.py <file in the game folder> ...   (prints the file)
"""
import glob
import os
import sys

R = __file__.replace("\\", "/").rsplit("/tools/", 1)[0] + "/"
sys.path.insert(0, R + "tools/game")
sys.path.insert(0, R + "tools/text")
import units  # noqa: E402

G = R + "private-extracted/CLEAN"
LQ, RQ = "\u00ab", "\u00bb"


def load(pattern="scripts_*.tsv"):
    d = {}
    for f in sorted(glob.glob(R + "translation/" + pattern)):
        for line in open(f, encoding="utf-8"):
            p = line.rstrip("\n").split("\t")
            if len(p) >= 3:
                d[p[0]] = p[2]
    return d


T = load()
S = {}
MISSING = []
for rel, ln, n, sp, b, t in units.iter_units(G):
    uid = units.uid(rel, ln, n)
    if uid not in T:
        MISSING.append(uid)
    S.setdefault((rel.replace("\\", "/"), ln), []).append((sp, T.get(uid, "??" + uid)))


def lines(rel):
    out = []
    for i, raw in enumerate(open(G + "/" + rel, "rb").read().split(b"\r\n")):
        code, _ = units.scripts.split_comment(raw.replace(b"\x1a", b" "))
        s, p = "", 0
        for sp, e in S.get((rel, i), []):
            s += units.decode(code[p:sp[0]]) + LQ + e + RQ
            p = sp[1]
        out.append(s + units.decode(code[p:]))
    return out


if __name__ == "__main__":
    print("missing", MISSING, file=sys.stderr)
    for rel in sys.argv[1:]:
        print("#####", rel)
        for line in lines(rel):
            if line.strip():
                print(line)
