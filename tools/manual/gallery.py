"""The pictures of README.md and of the manual: which ones, their captions and what they must show.

The files are docs/media/<name>.png. A manual picture that does not exist yet becomes a comment in manual/manual.md.
usage: python -I -X utf8 tools/manual/gallery.py          lists every name with its state
       python -I -X utf8 tools/manual/gallery.py readme   fills the part of README.md between <!-- shots --> and <!-- /shots -->

Never use a picture with the title screen, the guest cooks or the "behind the scenes" window: they show a real performer.
"""
import os
import re
import sys

R = __file__.replace("\\", "/").rsplit("/tools/", 1)[0] + "/"
MEDIA = "docs/media/"

# name: (caption, what the picture must show); at most 13
MANUAL = {
    "era": ("Choose an Era", "the Choose an Era window with the five eras of the start, a new restaurant"),
    "street": ("The main window: a restaurant in Edo", "the main window of the Edo sample at midday with guests at the tables"),
    "status": ("The Status window", "the Status window while the restaurant is open"),
    "closing": ("The Closing window", "the Closing window after a normal day"),
    "exterior": ("Outer wall and entrance", "General Settings, page Change Exterior, with both parts selected"),
    "equipment": ("Equipment and sage arts", "General Settings, page Equipment, before the restaurant opens"),
    "furnishings": ("Tables and decorations", "General Settings, page Furnishings, together with the plan of the restaurant"),
    "seating": ("Seating Layout", "the Seating Layout window with tables, waiters and triangles"),
    "staff": ("A waiter's profile", "Staff, page Waiter Profile, with morale, speed, charm and wage; not a guest cook"),
    "dish": ("Dish Settings", "Dishes/Menu, page Dish Settings, with one dish selected before opening"),
    "advertising": ("Advertising", "the Advertising window in the Edo era"),
    "event": ("A prize for a place in the local magazine", "the event window with the prize of the magazine"),
    "report": ("The Monthly Report", "the Monthly Report after the first month"),
}
README_TOP = "street"
ERAS = {"jomon": "Jomon era: a new restaurant at night", "heian": "Heian era: a restaurant by the water at night",
        "sengoku": "Sengoku era: a restaurant in a military camp", "taisho": "Taisho era: a restaurant opposite a theatre"}   # README only
README_ROWS = list(ERAS) + ["era", "seating", "closing", "advertising", "furnishings", "equipment", "dish", "staff"]    # pairs of similar height


def exists(name):
    return os.path.exists(R + MEDIA + name + ".png")


def manual_picture(name):
    caption, shows = MANUAL[name]
    return f"![{caption}](../{MEDIA}{name}.png)" if exists(name) else f"<!-- picture: {shows} -->"


def cell(name, width):
    c = ERAS.get(name) or MANUAL[name][0]
    return f'<td width="{width}%" align="center"><img src="{MEDIA}{name}.png" alt="{c}" width="100%"><br><sub>{c}</sub></td>\n'


def readme():
    missing = [n for n in [README_TOP] + README_ROWS if not exists(n)]
    if missing:
        raise SystemExit("missing pictures: " + ", ".join(missing))
    c = MANUAL[README_TOP][0].replace("The main window: a", "A")
    body = f'<p align="center">\n  <img src="{MEDIA}{README_TOP}.png" alt="{c}" width="100%">\n  <br><sub>{c}</sub>\n</p>\n\n<table>\n'
    for i in range(0, len(README_ROWS), 2):
        body += "<tr>\n" + "".join(cell(n, 50) for n in README_ROWS[i:i + 2]) + "</tr>\n"
    path = R + "README.md"
    s = open(path, encoding="utf-8").read()
    if "<!-- shots -->\n" not in s:
        raise SystemExit("README.md has no <!-- shots --> section")
    s = re.sub(r"(<!-- shots -->\n).*?(<!-- /shots -->)", lambda m: m[1] + "\n" + body + "</table>\n\n" + m[2], s, flags=re.S)
    open(path, "w", encoding="utf-8", newline="\n").write(s)


assert len(MANUAL) <= 13

if __name__ == "__main__":
    if "readme" in sys.argv:
        readme()
    else:
        for n, (_, shows) in MANUAL.items():
            print("ok     " if exists(n) else "missing", n + ":", shows)
