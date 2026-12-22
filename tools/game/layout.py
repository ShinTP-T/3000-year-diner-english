"""Dialog layout of the English edition: changes the generic widening (tools/exe/dlgfit.py) can't make.

Item numbers and positions: 3000nen.exe 1.0.0.0 dialog templates (dialog units). Checked with an off-screen gallery of
all dialogs. The money formatter already writes the yen sign, so the unit labels after such values are hidden; the
wage boxes are plain numbers and get the sign in front."""
import copy

import game

LEFT, CENTER, RIGHT = 0, 1, 2
WS_VISIBLE = 0x10000000
YEN = "¥"

# {dialog: {item: {attribute: value}}}; "align" sets the static's text alignment
GEOMETRY = {
    "D134": {5: {"x": 246, "cx": 25}, 10: {"x": 246, "cx": 25}},                    # Build
    "D135": {5: {"x": 267, "cx": 24}, 10: {"x": 267, "cx": 24}},
    "D137": {24: {"x": 124, "cx": 36}, 8: {"cx": 70}, 11: {"cx": 70}, 14: {"cx": 70}, 17: {"cx": 70},
             9: {"cx": 46}, 12: {"cx": 46}, 15: {"cx": 46}, 18: {"cx": 48},
             20: {"y": 129}, 21: {"y": 163}, 22: {"y": 129}, 23: {"y": 163}},       # name, then price and Buy
    "D138": {9: {"x": 72}},
    **{d: {0: {"cx": 180}, **{n: {"x": 189, "cx": 65} for n in (7, 9, 10, 11, 12)}, 6: {"x": 189}} for d in ("D139", "D185")},
    "D140": {n: {"x": 170, "cx": 84} for n in (10, *range(11, 21))},                # dish names
    "D141": {**{n: {"x": 122, "cx": 95} for n in (4, 5, 6, 7, 8, 9, 15, 17, 19, 21, 23)}, 1: {"x": 66, "cx": 40}},
    "D142": {4: {"x": 60}},
    "D143": {1: {"x": 11, "cx": 23}, 0: {"x": 35, "cx": 12, "align": LEFT},        # Month 2
             53: {"x": 22, "cx": 30}},
    "D145": {8: {"cx": 38}, 28: {"cx": 38}},
    "D149": {5: {"cx": 39}, 11: {"x": 182}},
    "D150": {6: {"cx": 38}},
    "D152": {6: {"cx": 41}},
    "D153": {19: {"x": 132, "cx": 44}},
    "D155": {3: {"title": ""}, 4: {"title": ""}},       # status panel: sample values that show until the restaurant opens
    "D156": {5: {"cx": 38}},
    "D170": {2: {"align": RIGHT}, 3: {"x": 61, "cx": 4}, 4: {"x": 65, "cx": 10, "align": LEFT},
             5: {"cx": 1, "title": ""}, 6: {"x": 78}},                              # 4/3 (Wed)
    "D171": {3: {"cx": 42}},
    "D173": {1: {"cx": 75, "align": LEFT}},
    "D175": {**{n: {"x": 48, "cx": 48} for n in (6, 7, 12, 14, 16, 18, 20, 22, 53, 55, 57)},
             **{n: {"x": 14, "cx": 33} for n in (4, 5, 11, 13, 15, 17, 19, 21, 52, 54, 56)},
             2: {"x": 11, "cx": 23}, 1: {"x": 35, "cx": 12, "align": LEFT}},        # Month 2
    "D178": {n: {"cy": 8} for n in (46, 49, 52, 55, 58, 61, 64)},
    "D179": {n: {"cy": 8} for n in (46, 49, 52, 55, 58, 61, 64, 67)},
    "D154": {5: {"cx": 110}},                                                       # name of the cleaning art
    **{d: {0: {"cx": 45}, 1: {"x": 52, "cx": 36},
           **{n: {"x": 2, "cx": 32} for n in (9, 10, 11, 31, 32, 33)}} for d in ("D182", "D183")},
}
# Final alignment pass, applied after GEOMETRY: straight columns, room for two-line names and for amounts of 8 digits.
_YRS = {11: {"x": 182}, 12: {"x": 168}, 9: {"x": 155}, 25: {"x": 193}, 6: {"x": 116}}
POLISH = {
    "D100": {1: {"title": "Copyright (C) 1999\rPRIME System Development Co., Ltd."}},
    "D130": {3: {"y": 216}, 10: {"y": 159}, 7: {"y": 174}},
    "D134": {2: {"cy": 18}, 7: {"cy": 18}, 20: {"x": 206, "y": 120}, 21: {"x": 206}, 24: {"x": 221}},
    "D135": {2: {"cy": 18}, 7: {"cy": 18}, 14: {"x": 223}, 21: {"x": 223}, 20: {"y": 120}, 23: {"x": 244}, 24: {"x": 245}},
    "D137": {5: {"cy": 18}, **{n: {"x": 170, "y": y} for n, y in ((8, 120), (9, 131), (10, 141), (11, 154), (12, 165), (13, 175))},
             **{n: {"x": 240, "y": y} for n, y in ((14, 120), (15, 131), (16, 141), (17, 154), (18, 165), (19, 175))},
             21: {"cy": 12}, 23: {"cy": 12}},
    **{d: {2: {"x": 6}, 32: {"x": 189}, **{n: {"x": 180, "cx": 42} for n in (5, 34, 36)},
           **{n: {"x": 257, "y": y, "cx": 20, "cy": 8} for n, y in ((8, 62), (13, 75), (14, 88), (15, 101), (16, 114))}}
       for d in ("D139", "D185")},
    "D140": {2: {"x": 7}, 4: {"cx": 20}, 3: {"x": 112}, 6: {"x": 112}, 8: {"x": 112, "cx": 38}, **{n: {"x": 150, "cx": 42} for n in (5, 7, 9)},
             29: {"x": 255}, 30: {"x": 255}},
    "D141": {0: {"y": 7}, 1: {"y": 7}, 2: {"x": 150, "cx": 38}, 25: {"x": 150}, 27: {"x": 150, "cx": 38}},
    "D142": {0: {"x": 17}, 22: {"x": 17}, 21: {"x": 17, "y": 59, "cx": 110}, 4: {"x": 17, "y": 72, "cx": 70},
             5: {"x": 17, "y": 83, "cx": 70}, 8: {"x": 91, "y": 72}, 9: {"x": 91, "y": 83, "cx": 23}, 23: {"x": 17, "y": 100},
             25: {"x": 91, "y": 100, "cx": 23, "cy": 8}, 1: {"y": 19}, 18: {"title": ""}},
    "D143": {**{n: {"x": 54, "cx": 42} for n in (17, 19, 21, 54, 56)}, **{n: {"x": 18, "cx": 36} for n in (3, 4, 10, 12, 14, 16, 18, 20, 51, 53, 55)},
             22: {"x": 109}},
    "D145": {6: {"cx": 38}, 7: {"x": 45}, 11: {"x": 4, "cx": 36}, 13: {"x": 4}, 12: {"x": 42, "cx": 50}, 29: {"x": 96}, 32: {"x": 97}, 34: {"x": 97}},
    "D149": _YRS,
    "D150": {8: {"cy": 10}, 10: {"x": 192}, 21: {"x": 149}, 24: {"x": 188}, 20: {"x": 114}, 25: {"x": 114}, 26: {"x": 114}},
    "D151": {7: {"y": 25}, 8: {"y": 40}, 11: {"x": 206}},
    "D152": {7: {"y": 25}, 8: {"y": 40}, 11: {"x": 206}},
    "D153": {**{n: {"x": 13} for n in (9, 10, 13, 14)}, 20: {"x": 180, "y": 158, "cx": 32}},
    "D178": {1: {"cx": 88}, 3: {"x": 98}, **{n: {"cx": 80} for n in range(5, 45, 2)}},
    "D179": {1: {"cx": 88}, 3: {"x": 98}, **{n: {"cx": 80} for n in range(5, 45, 2)}},
    "D175": {23: {"x": 109}, 24: {"cx": 69}, 47: {"cx": 69}, **{n: {"x": 11, "cx": 37} for n in (4, 5, 11, 13, 15, 17, 19, 21, 52, 54, 56)}},
    "D180": {2: {"x": 49, "cx": 58}, 3: {"x": 108, "cx": 10}, 4: {"x": 120, "cx": 8}},
    "D171": {7: {"x": 120}, 9: {"y": 41}, 12: {"y": 78}, 27: {"cy": 81}},
    **{d: {**{n: {"x": 203, "cx": 42} for n in (3, 5, 7)}, **{n: {"x": 159, "cx": 42} for n in (2, 4, 6)}, **{n: {"x": 6} for n in (0, 8)}, 1: {"x": 52, "cx": 36},
           **{n: {"x": 2, "cx": 32} for n in (9, 10, 11, 31, 32, 33)},
           **{first + i: {"x": 35 + 45 * (i % 6), "cx": 43} for first in (13, 34) for i in range(18)},          # amounts
           **{n: {"x": 50 + 45 * i, "cx": 28} for i in range(6) for n in ((12, 52, 53, 54, 55, 56)[i], 57 + i)}}  # months
       for d in ("D182", "D183")},
}
HIDDEN_UNITS = {                                        # after money
    "D151": (12,), "D152": (12,), "D155": (12, 14), "D170": (13,), "D171": (13, 14, 15, 16), "D173": (2, 10, 18, 19, 20)}
PLAIN_COSTS = {"D192": range(16, 23), "D174": (3, 8, 13)}   # fixed texts '\\1,500,000' (0x5C is the yen sign in Japanese fonts)
YEN_BEFORE = {"D149": (16, 14, 13), "D150": (14, 12, 11)}  # sign, wage box, label
NEW_LABELS = {}                                         # {dialog: ((copied static, x, y, text), ...)}
TITLES = dict.fromkeys(("D162", "D172", "D191"), game.SHORT)    # event and message windows had empty title bars


def align(it, how):
    it.style = it.style & ~0x1F | how


def dialog(d, ident, log):
    items = d.items
    for table in (GEOMETRY, POLISH):
        for n, geo in table.get(ident, {}).items():
            for k, v in geo.items():
                if k == "align":
                    align(items[n], v)
                else:
                    setattr(items[n], k, v)
    for n in HIDDEN_UNITS.get(ident, ()):
        assert items[n].title.strip() in ("", YEN, YEN + "10k"), (ident, n, items[n].title)
        items[n].style &= ~WS_VISIBLE
        items[n].title = ""
    if ident in PLAIN_COSTS:                                # fixed texts
        for n in PLAIN_COSTS[ident]:
            items[n].title = YEN + items[n].title.lstrip("\\")
    if ident in YEN_BEFORE:
        sign, box, label = (items[n] for n in YEN_BEFORE[ident])
        assert sign.title == YEN, (ident, sign.title)
        align(sign, RIGHT)
        sign.x, sign.y, sign.cx = box.x - 9, box.y + 2, 8
        label.cx = min(label.cx, sign.x - label.x)
    for n, x, y, title in NEW_LABELS.get(ident, ()):
        new = copy.copy(items[n])
        new.title, new.x, new.y, new.cx = title, x, y, 21
        align(new, LEFT)
        items.append(new)
    if ident in TITLES:
        d.title = d.title or TITLES[ident]
    if any(ident in t for t in (GEOMETRY, HIDDEN_UNITS, YEN_BEFORE, NEW_LABELS, TITLES)):
        log.append(f"{ident}: layout adjusted")
