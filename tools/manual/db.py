"""The game's data files as Python values (English names from translation/, see en.py)."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from en import G, LQ, RQ, lines  # noqa: E402

D = ["Jyo", "Hei", "Sen", "Edo", "Tai", "Mir"]          # folder names, in the order of BCountry.lst


def parse(rel):
    """{key: first value of '*key value'} plus _s: sections as lists of lines, _k: keys per section, R: required stars"""
    d, sec, secs, keys = {}, None, {}, {}
    for line in lines(rel):
        line = line.strip()
        m = re.match(r"\[(\w+)\]", line)
        if m:
            sec = m[1].lower()
            if sec != "end":
                secs.setdefault(sec, [])
            continue
        if not line or sec in (None, "end"):
            continue
        secs[sec].append(line.replace(LQ, "").replace(RQ, ""))
        m = re.match(r"\*(\w+)\s*(.*)", line)
        if m:
            v = m[2].strip().strip('"').replace(LQ, "").replace(RQ, "")
            keys.setdefault((sec, m[1]), []).append(v)
            d.setdefault(m[1], v)
    d["_s"], d["_k"], d["_f"] = secs, keys, rel
    m = re.match(r"[rR](\d)", os.path.basename(rel))
    d["R"] = int(m[1]) if m else None
    return d


def files(sub):
    out = []
    for r, _, fs in os.walk(G + "/" + sub):
        for f in sorted(fs):
            out.append(os.path.relpath(r + "/" + f, G).replace("\\", "/"))
    return sorted(out, key=str.lower)
