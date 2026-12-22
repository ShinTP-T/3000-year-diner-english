"""Writes manual/manual.md: the text of prose.py with its @@TABLE@@ marks filled from the game's data files.

usage: python -I -X utf8 tools/manual/gen.py [--check]     (--check: compare only, write nothing)

All numbers come from the unpacked game (private-extracted/CLEAN), all names from translation/*.tsv (see en.py, db.py).
@@PIC name@@ becomes the picture docs/media/<name>.png if it exists, otherwise a comment (see gallery.py).
"""
import collections
import os
import re
import sys
import textwrap

R = __file__.replace("\\", "/").rsplit("/tools/", 1)[0] + "/"
sys.path.insert(0, R + "tools/manual")
import gallery  # noqa: E402
import prose  # noqa: E402
from db import D, files, lines, parse  # noqa: E402

Y = "\u00a5"
SPOT = {d: parse(f"SPOT/{d}.spt") for d in D}
ERA = {d: SPOT[d]["name"] for d in D}
NORMAL = D[:5]                                        # the eras offered from the start; D[5] is the hidden one
O = {}

# Left out on purpose (public pages show nothing of the real performer, and nothing doubtful):
HIDE_STAFF = re.compile(r"/(PSD\d+|R0ck[hjest]0[5-9])\.(psn|PSN)$")       # file names; the hired guest cooks are written in lower case
HIDE_TUNE = ("onelife.wav",)
HIDE_DISH = ("Menu/Mir/J1/R0Mir13.men",)
# The message of this event has no closing quotation mark in the original, so it has no row in translation/
UNTRANSLATED_GUEST = {}


def yen(v):
    v = int(v)
    return ("-" if v < 0 else "") + Y + f"{abs(v):,}"


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    for line in out:
        assert "??" not in line, "untranslated name: " + line
    return "\n".join(out)


def num(p, key):
    return int(p.get(key) or 0)


# ---- eras and stars
def eras():
    rows = []
    for d in D:
        t = [int(x) for x in SPOT[d]["_s"]["temp"] if re.match(r"-?\d+$", x)]
        assert len(t) == 12, (d, t)
        rows.append([ERA[d], yen(SPOT[d]["deposit"]), yen(SPOT[d]["price"]), f"{min(t)} to {max(t)} C"])
    O["ERAS"] = table(["Era", "Deposit", "Rent/mo", "Outside temperature"], rows)


def ranks():
    rk = {}
    for d in D:
        for i in range(1, 6):
            for line in SPOT[d]["_s"][f"rank{i}"]:
                m = re.match(r"(\w+)\s*[<>]=\s*(-?\d+)", line)
                rk[d, i, m[1]] = int(m[2])
    n = lambda v: f"{v:,}"
    profit = lambda v: yen(v) if v > 0 else "no loss" if v == 0 else "loss up to " + yen(-v)
    rate = lambda v: "-" if v > 40 else f"{v} or better"
    cond = [("Total Guests", "acount", n), ("Local rating", "jeval", n), ("Profit/mo", "mprofit", profit),
            ("Sales/mo", "msales", yen), ("Guests/mo", "mcount", n), ("Best local rank", "jmax", rate),
            ("Cook skill", "techavg", n), ("Waiter speed", "poweravg", n), ("Staff morale", "satavg", n),
            ("Awareness", "bsimpact", n), ("Total stars", "starcount", n)]

    def cell(group, i, k, f):
        vals = collections.OrderedDict()
        for d in group:
            vals.setdefault(rk[d, i, k], []).append(ERA[d])
        common = max(vals, key=lambda v: len(vals[v]))
        show = lambda v: "-" if v == 0 and k != "mprofit" else f(v)
        return show(common) + "".join(f" ({', '.join(e)}: {show(v)})" for v, e in vals.items() if v != common)

    for name, group in (("RANKS", NORMAL), ("RANKS_FUTURE", D[5:])):
        rows = [[label] + [cell(group, i, k, f) for i in range(1, 6)] for label, k, f in cond]
        O[name] = table(["Condition", "1 star", "2 stars", "3 stars", "4 stars", "5 stars"],
                        [r for r in rows if set(r[1:]) != {"-"}])
    for i in range(1, 6):                                # stated in the text of the manual
        assert {rk[d, i, "asales"] for d in D} == {0} and {rk[d, i, "balance"] for d in D} == {15000000}


# ---- building, equipment, tables
def items():
    parts = [("Outer wall", "WALL1"), ("Entrance", "ENTRANCE"), ("Interior wall", "WALL2"), ("Floor", "FLOOR")]
    rows = []
    for label, sub in parts:
        for d in D:
            for p in sorted((parse(f) for f in files(f"Item/{d}/{sub}")), key=lambda p: p["R"]):
                rows.append([label, ERA[d], p["name"], p["R"], yen(p["price"]), yen(p["mainte"]), num(p, "grade"), num(p, "cool")])
    O["PARTS"] = table(["Part", "Era", "Name", "Stars", "Cost", "Upkeep/mo", "Luxury", "Trend"], rows)

    kinds = [("kitchen", "Kitchen", 10000), ("register", "Register", 5000), ("toilet", "Restroom", 5000)]
    rows = []
    for cls, label, per_day in kinds:
        for d in D:
            for p in (parse(f) for f in files(f"Item/{d}/EQUITEM")):
                if p["_s"]["class"] == [cls]:
                    price = int(p["price"])
                    rows.append([label, ERA[d], p["name"], p["R"], yen(price), num(p, "grade"), f"{price // per_day} days", yen(price // 4)])
    O["EQUIPMENT"] = table(["Item", "Era", "Name", "Stars", "Cost", "Luxury", "Lasts", "Repair"], rows)

    rows, decor = [], []
    for d in D:
        sets = collections.OrderedDict()
        for f in files(f"Item/{d}/TABITEM"):
            p = parse(f)
            m = re.search(r"/R(\d)TB(\d)", f, re.I)
            if m:
                sets.setdefault((int(m[1]), re.sub(r" \(\d\)$", "", p["name"])), {})[int(m[2])] = p
            else:
                decor.append([ERA[d], p["name"], p["R"], yen(p["price"]), num(p, "grade"), num(p, "cool"), num(p, "comf")])
        for (stars, name), s in sets.items():
            assert sorted(s) == [1, 2, 4, 6], (d, name, sorted(s))
            val = lambda k: (lambda v: str(v[0]) if len(set(v)) == 1 else " / ".join(map(str, v)))([num(s[n], k) for n in (1, 2, 4, 6)])
            rows.append([ERA[d], name, stars] + [yen(s[n]["price"]) for n in (1, 2, 4, 6)] + [val("grade"), val("cool"), val("comf")])
    O["TABLES"] = table(["Era", "Name", "Stars", "1 seat", "2 seats", "4 seats", "6 seats", "Luxury", "Trend", "Comfort"], rows)
    O["DECOR"] = table(["Era", "Name", "Stars", "Cost", "Luxury", "Trend", "Comfort"], decor)


# ---- staff and dishes
CUISINE = {}


def cuisines():
    for d in D:
        for line in lines(f"Menu/{d}/menu1.mcl"):
            m = re.match(r"\s*\u00ab(.+?)\u00bb\s+(J\d+)", line)
            if m:
                assert CUISINE.setdefault(m[2], m[1]) == m[1], m[2]


def staff():
    wait, cook = [], []
    for d in D:
        for kind, rows in (("WAITER", wait), ("COOK", cook)):
            for f in files(f"PERSON/{d}/{kind}"):
                if HIDE_STAFF.search(f):
                    continue
                p = parse(f)
                assert p["R"] == 0, f                     # stated in the text: everyone can be hired from the start
                row = [ERA[d], p["name"], num(p, "age"), num(p, "nensu"), yen(p["supply"])]
                if kind == "WAITER":
                    rows.append(row + [num(p, "power"), num(p, "cool"), num(p, "study")])
                else:
                    bonus = [b.split() for b in p["_k"].get(("setting", "jtec"), [])]
                    good = ", ".join(f"{CUISINE[c]} +{v}" for c, v in bonus if int(v) > 0 and c in CUISINE)
                    bad = ", ".join(f"{CUISINE[c]} {v}" for c, v in bonus if int(v) < 0 and c in CUISINE)
                    rows.append(row + [num(p, "tech"), num(p, "power"), num(p, "study"), good or "-", bad or "-"])
    O["WAITERS"] = table(["Era", "Name", "Age", "Exp.", "Asking/hr", "Speed", "Charm", "Learning"], wait)
    O["COOKS"] = table(["Era", "Name", "Age", "Exp.", "Asking/hr", "Skill", "Speed", "Learning", "Strong in", "Weak in"], cook)


def dishes():
    rows, drinks = [], set()
    for d in D:
        own = []
        for f in files(f"Menu/{d}"):
            if not f.lower().endswith(".men") or f in HIDE_DISH:
                continue
            p = parse(f)
            if p["_s"].get("class") == ["menu"]:
                own.append([ERA[d], p["name"], p["R"], yen(p["stcost"]), f"{p['time']} min", num(p, "stand"), num(p, "basepoint")])
            else:
                drinks.add((p["name"], p["R"], p["stcost"], p["time"]))
        rows += sorted(own, key=lambda r: (r[2], r[1]))
    assert sorted(drinks) == [("Sage Sake", 0, "100", "5"), ("Sage Water", 0, "100", "5")], drinks   # stated in the text
    O["DISHES"] = table(["Era", "Dish", "Stars", "Standard cost", "Time", "Popularity", "Base value"], rows)


# ---- advertising, music, cleaning, sage arts
def adverts():
    rows, days = [], set()
    for d in D:
        for line in SPOT[d]["_s"]["notice"]:
            m = re.match(r"(.+?)\s+(\d+)\s+(\d+)\s+(\d+)\s+\S+\.dar", line, re.I)
            rows.append([ERA[d], m[1], yen(m[2]), int(m[3])])
            days.add(m[4])
    assert days == {"5"}                                  # stated in the text
    O["ADS"] = table(["Era", "Advertisement", "Cost", "Effect"], rows)


def music():
    names = [re.search(r"\u00ab(.+?)\u00bb\s+(\S+)", x) for x in lines("SOUNDS/BGM/Music.bcl") if "\u00ab" in x]
    O["TUNES"] = ", ".join("*" + m[1] + "*" for m in names if m[2] not in HIDE_TUNE)


# ---- events
def event(name, eras=None):
    """the event file of each era that has it; the facts used below must be the same everywhere"""
    got = collections.OrderedDict()
    for d in D:
        for f in files(f"Event/{d}"):
            if os.path.basename(f).lower() == name + ".evt":
                got[d] = parse(f)
    same = {(p.get("period"), p.get("random"), p.get("time"), str(p["_s"].get("where")), str(p["_s"].get("run")), str(p["_s"].get("proc")))
            for p in got.values()}
    assert got and len(same) == 1, (name, same)
    p = next(iter(got.values()))
    p["eras"] = "All" if len(got) == len(D) else ", ".join(ERA[d] for d in got)
    p["all"] = " ; ".join(p["_s"].get("where", []) + p["_s"].get("run", []) + p["_s"].get("proc", []))
    return p


def need(p, *parts):
    for x in parts:
        assert x in p["all"], (p["_f"], x, p["all"])


def money_in(p):
    m = re.search(r"income = income \+ (\d+)", p["all"])
    return int(m[1])


def events():
    rows = []

    def row(label, p, when, effect, protection="None"):
        per = int(p["period"])
        rows.append([label, p["eras"], when, effect, protection, f"{per} days" if per else "Any day"])

    stars = lambda p: (lambda m: f"{m[1]} star{'s' if m[1] != '1' else ''} or more" if m else "Any time")(re.search(r"level >= (\d)", p["all"]))
    p = event("boya1")
    need(p, "sec2 == 1", "*clearvisitor", "funds = funds - 5000")
    row("Kitchen fire, with Fireproof Art", p, stars(p), f"{yen(5000)} is lost and the guests leave", "This is the protected case")
    p = event("boya2")
    need(p, "sec2 == 0", "*close", "funds = funds - 800000")
    row("Kitchen fire, without Fireproof Art", p, stars(p), f"{yen(800000)} is lost and the restaurant closes", "**Fireproof Art**")
    p = event("reji1")
    need(p, "sec1 == 0", "funds = funds - sales", "sales > 0")
    row("Armed robbery", p, stars(p) + "; there are sales", "The sales of the day are lost, and the same amount is taken from the funds", "**Basic Anti-Crime Art**")
    p = event("dorobo")
    need(p, "sec3 == 0", "presales > 0", "funds = funds - presales", "*clearinterior")
    assert p["time"] == "0400"
    row("Burglary at night", p, stars(p) + "; at 4:00", "The sales of the previous day are lost, and possibly furnishings", "**Adv. Anti-Crime Art**")
    half = "The sales of the day are lost, the same amount is taken from the funds, and the rest of the funds is halved; the guests leave"
    for name, label in (("goto1", "Serious robbers"), ("hunka", "Volcanic eruption"), ("jishin", "Earthquake")):
        p = event(name)
        need(p, "sec4 == 0 || sec1 == 0", "funds > 1000000", "funds = funds / 2", "funds = funds - sales")
        row(label, p, stars(p) + f"; funds above {yen(1000000)}", half, "**Basic Anti-Crime Art** together with **Hire a Bodyguard**")
    for name, label in (("kakaku1", "Food prices soar"), ("hyougaki", "Mini ice age"), ("hanran", "Rebellion"), ("kikin", "Famine"),
                        ("kakaku2", "Food prices fall"), ("maturi", "Festival")):
        p = event(name)
        need(p, "*setstock 3")
        a, b = p["random"].split()
        row(label, p, stars(p), f"Ingredients cost {int(a) / 10:g} to {int(b) / 10:g} times the usual price for about 3 days",
            "None" if int(a) > 10 else "-")
    p = event("yachin1")
    need(p, "bdate >= 35", "rent = rent * 1.2")
    row("Rent increase", p, "From day 35", "The rent becomes 1.2 times as high")
    p = event("kuinige")
    need(p, "eatcount > 0", "*addvisstress 30")
    row("Dine and dash", p, "Any time; guests are eating", "A group leaves without paying, and the other guests are annoyed")
    for name, label in (("yame", "A waiter quits"), ("yame2", "A staff member quits")):
        p = event(name)
        need(p, "waitercount > 2", "*giveup waiter")
        row(label, p, stars(p) + "; more than 2 waiters", "A waiter leaves the restaurant for good")
    p = event("utyuujin")
    need(p, "*giveup waiter")
    row("Alien attack", p, stars(p), "A waiter is lost")
    p = event("zashi")
    need(p, "bsimpact = bsimpact + 6")
    row("Magazine coverage", p, stars(p), "**Awareness** rises by 6", "-")
    p = event("tomikuji")
    row("Lottery win", p, stars(p), f"{yen(money_in(p))} is won", "-")
    O["EVENTS"] = table(["Event", "Eras", "When it can happen", "What it does", "Protection", "Again after"], rows)

    O["PRIZES"] = table(["Result on day 1", "Prize"], [
        ["Places 2 to 20", yen(money_in(event("rankin")))],
        ["Places 2 to 20 for the first time", yen(money_in(event("rankinfs"))) + " in addition"],
        ["First place", yen(money_in(event("rank1")))],
        ["First place for the first time", yen(money_in(event("rankfst"))) + " in addition"]])
    for name, cond in (("rankin", "jrank < 21 && jrank >= 2 && day == 1"), ("rankinfs", "jrank < 21 && jrank >= 2 && day == 1"),
                       ("rank1", "jrank == 1 && day == 1"), ("rankfst", "jrank == 1 && day == 1")):
        need(event(name), cond)

    bonus = []
    for i in range(1, 6):
        p = event(f"level{i}")
        need(p, f"level == {i}")
        paid = int(re.search(r"funds = funds \+ (\d+)", p["all"])[1])
        bonus.append([i, yen(money_in(p)), yen(paid)])
    O["BONUS"] = table(["Stars", "Bonus announced", "Added to the funds"], bonus)

    rows = []
    for d in D:
        for f in files(f"Event/{d}"):
            if not re.search(r"/yu\d\.evt$", f, re.I):
                continue
            p = parse(f)
            m = re.match(r"What a rare guest!%n(.+?)%n", p.get("msg", ""))
            if m:
                assert f not in UNTRANSLATED_GUEST, f
                name = m[1]
            else:
                name = UNTRANSLATED_GUEST[f]
            need_star = re.search(r"level >= (\d)", " ".join(p["_s"]["where"]))[1]
            assert "bsimpact = bsimpact + 6" in " ".join(p["_s"]["proc"]) and p["period"] == "99999"
            rows.append([ERA[d], name, need_star, f"{int(p['time'][:2])}:{p['time'][2:]}"])
    O["FAMOUS"] = table(["Era", "Guest", "Stars", "Time"], rows)


def build():
    eras()
    ranks()
    items()
    cuisines()
    staff()
    dishes()
    adverts()
    music()
    events()
    text = prose.TEXT.strip("\n") + "\n"
    used = set(re.findall(r"@@([A-Z_]+)@@", text))
    assert used == set(O), ("tables not used or unknown", used ^ set(O))
    text = re.sub(r"@@([A-Z_]+)@@", lambda m: O[m[1]], text)
    text = re.sub(r"@@PIC (\w+)@@", lambda m: gallery.manual_picture(m[1]), text)
    out = []
    for line in text.split("\n"):                          # a list that was filled in can be too long for one line
        if len(line) > 160 and line.startswith("- "):
            out += textwrap.wrap(line, 122, subsequent_indent="  ", break_long_words=False, break_on_hyphens=False)
        else:
            out.append(line)
    return "\n".join(out)


if __name__ == "__main__":
    out = build()
    path = R + "manual/manual.md"
    if "--check" in sys.argv:
        print("up to date" if open(path, encoding="utf-8").read() == out else "DIFFERENT from manual/manual.md")
    else:
        open(path, "w", encoding="utf-8", newline="\n").write(out)
        print("manual/manual.md", len(out.encode()), "bytes,", len(O), "tables")
