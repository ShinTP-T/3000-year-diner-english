"""Checks manual/manual.md: characters, names in bold, quoted messages, style, length of lines, pictures, up to date.

usage: python -I -X utf8 tools/manual/check.py      (exit code 1 if anything is found)
"""
import glob
import re
import sys

R = __file__.replace("\\", "/").rsplit("/tools/", 1)[0] + "/"
sys.path.insert(0, R + "tools/manual")
import gen  # noqa: E402

YEN = "\u00a5"
# bold words that are not names in translation/: emphasis, headings, the window title "Status" and our own menu command
OWN = {"bold", "seven days", "4", "8", "2 stars", "5:00 or later", "23:00 or earlier", "13 hours", "Stars", "Status",
       "Hours.", "Day off.", "Music.", "Uniforms.", "Restroom:", "Restaurant:", "View a finished restaurant (optional).",
       "Start a restaurant.", "Choose an era", "Build the shell.", "Place the equipment.", "Place the tables", "Hire staff",
       "Drag the picture of an item onto the plan", "Set up the menu.", "Check the Seating Layout.", "Check the General Settings:",
       "Open for business.", "The Closing window", "When an item is worn out, the restaurant cannot open.",
       "While the restaurant is open, many settings are greyed out", "A loan therefore cannot be taken in this game.",
       "Jomon, Heian, Sengoku, Edo and Taisho", "Walls, entrances and floors", "Decorations", "Waiters", "Cooks", "Tables"}
STYLE = re.compile(r"\b(you|your|yours|we|our|let's|don't|can't|isn't|it's|won't|doesn't|aren't|there's|license)\b|!", re.I)


def bad_chars(s):
    return [(i, hex(ord(c))) for i, c in enumerate(s) if ord(c) > 126 and c != YEN or ord(c) < 32 and c != "\n"]


def names():
    out, full = set(), []
    for f in glob.glob(R + "translation/*.tsv"):
        for line in open(f, encoding="utf-8"):
            p = line.rstrip("\n").split("\t")
            text = p[2] if len(p) > 2 else p[-1]
            full.append(re.sub(r"\\n|%n", " ", text))
            s = text.split("\\t")[0].replace("&", "")
            out.add(re.sub(r"\s+", " ", s).strip().rstrip(":").strip())
    return out, re.sub(r"\s+", " ", "\n".join(full))


def main():
    t = open(R + "manual/manual.md", encoding="utf-8").read()
    known, blob = names()
    known |= {"Full Screen"} | {"Awareness", "Reserve", "Unreserve"} & set(re.findall(r"[A-Z]\w+", blob))
    found = {}
    # controls: each check must be able to fail
    assert bad_chars("\u5a9a") and bad_chars("\u2019") and not bad_chars(YEN)
    assert "Zebra Button" not in known and "Hire Waiter" in known and "Restaurant Data" in known
    assert STYLE.search("it doesn't") and STYLE.search("Your") and not STYLE.search("The youth")

    found["characters"] = bad_chars(t)[:5]
    found["long lines"] = [x[:60] for x in t.split("\n") if len(x) > 130 and not x.startswith(("|", "<!--", "!["))]
    bold = dict.fromkeys(re.sub(r"\s+", " ", x) for x in re.findall(r"\*\*(.+?)\*\*", t, re.S))
    miss = []
    for b in bold:
        if b in OWN:
            continue
        miss += [q for q in (x.strip().rstrip(":.").strip() for x in b.split(" > ")) if q and q not in known]
    assert not OWN - set(bold), OWN - set(bold)
    found["bold names not in translation"] = miss
    parts = [q for x in re.split(r"\n\n|\|", t) for q in re.sub(r"\s+", " ", x).split('"')[1::2]]
    found["quotes not in translation"] = [q for q in dict.fromkeys(parts) if q not in blob and q not in ("seems to", "Again after")]
    prose = re.sub(r'(?m)^\|.*$', "", t)
    prose = re.sub(r'"[^"]*"|(?<!\*)\*(?!\*)[^*]+\*', "", re.sub(r"\*\*.+?\*\*", "", prose.replace("<!--", "").replace("![", "["), flags=re.S))
    found["style"] = [prose[max(0, m.start() - 30):m.end() + 10].replace("\n", " ") for m in STYLE.finditer(prose)]
    # names of the people left out on purpose, read from the game files (never written down here)
    people = {gen.parse(f)["name"] for d in gen.D for k in ("COOK", "WAITER") for f in gen.files(f"PERSON/{d}/{k}") if gen.HIDE_STAFF.search(f)}
    people = {n for n in people if "??" not in n}
    people |= {w for n in people for w in n.split() if sum(w in m.split() for m in people) > 1}      # the name they share
    assert len(people) > 7, people
    found["people left out on purpose"] = [n for n in people if n in t]
    n = t.count("<!-- picture:") + len(re.findall(r"(?m)^!\[", t))
    found["pictures"] = [] if n <= 13 else [n]
    found["not as generated"] = [] if gen.build() == t else ["run tools/manual/gen.py"]
    refs = {int(x) for x in re.findall(r"chapter (\d+)", t)}
    found["references"] = [c for c in refs if not re.search(rf"(?m)^## {c}\. ", t)] + \
        [a for a in set(re.findall(r"Appendix ([A-Z])", t)) if f"\n## Appendix {a}: " not in t]
    for k, v in found.items():
        print(f"{k}: {'ok' if not v else v}")
    print(f"size {len(t.encode()):,} bytes, {n} pictures")
    return any(found.values())


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
