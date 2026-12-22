"""Make translation/movies.dat: the English lettering for the game's movies.

  python -I tools/game/movies.py <MOVIE folder of a clean copy> <cvconv.exe> [out.dat] [folder for decoded movies] [movie...]

Needs numpy and Pillow; cvconv.exe is built by tools/video/build.ps1. Only needed to change the lettering: the result is
applied by installer/MovieEdits.cs (format described there) while Setup writes the English movies. The file holds our own
drawings, masks and numbers, no picture data of the movies. Frames count from 0.
  open.avi    speech bubbles and narration
  about2.AVI  "Lives of the Great": title, page headers and 33 biography cards
  GREAT.AVI   title and the last line of the credits
  about.AVI   title
"""
import gzip
import json
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONTS = Path(r"C:\Windows\Fonts")
SERIF, ROUND = "palab.ttf", "ARLRDBD.TTF"
NONE, SELF, COMPOSED = 65535, 65534, 32768
SS = 4                                                          # lettering is drawn this many times larger


class Movie:
    """Collects the edits of one movie; the methods named like the kinds of MovieEdits.cs return packed edits."""

    def __init__(self, name, v):
        self.name, self.v = name, v
        self.frames, self.h, self.w = v.shape[:3]
        self.drawings, self.masks, self.pictures, self.ops = [], [], [], {}

    @staticmethod
    def _keep(store, a):
        a = np.ascontiguousarray(a, np.uint8)
        for i, b in enumerate(store):
            if b.shape == a.shape and (b == a).all():
                return i
        store.append(a)
        return len(store) - 1

    def add(self, frame, *edits):
        self.ops.setdefault(int(frame), []).extend(edits)

    def picture(self, frame, *edits):
        self.pictures.append((frame, list(edits)))
        return COMPOSED + len(self.pictures) - 1

    def draw(self, art, alpha=1.0, base=None):
        """art: (rgba, x, y). base: only add the difference to this colour."""
        rgba, x, y = art
        return struct.pack("<BHhhBB3B", 1, self._keep(self.drawings, rgba), x, y, round(255 * min(1, max(0, alpha))), int(base is not None),
                           *(base or (0, 0, 0)))

    def _mask(self, m):
        """bool or 0..255 full-size mask -> (number, x, y), cropped."""
        m = np.where(m, 255, 0).astype(np.uint8) if m.dtype == bool else m
        ys, xs = np.where(m > 0)
        x0, y0 = int(xs.min()), int(ys.min())
        return self._keep(self.masks, m[y0:ys.max() + 1, x0:xs.max() + 1]), x0, y0

    def fill(self, mask, source=NONE, fit=False, copy=False, move=(1, 0, 1, 0)):
        return struct.pack("<BHhhBH4f", 2, *self._mask(mask), int(fit) + 2 * int(copy), source, *move)

    def mix(self, mask, *parts):
        """parts: (source, weight)"""
        return struct.pack("<BHhhB", 3, *self._mask(mask), len(parts)) + b"".join(struct.pack("<Hf", *p) for p in parts)

    def cells(self, mask, source, cells):
        """cells: (x, y, source x, source y) of 4x4 squares"""
        return struct.pack("<BHhhHH", 4, *self._mask(mask), source, len(cells)) + b"".join(
            struct.pack("<BBbb", x // 4, y // 4, sx - x, sy - y) for x, y, sx, sy in cells)

    def level(self, mask, source, gain=(1, 1, 1), add=(0, 0, 0), move=(0, 0)):
        return struct.pack("<BHhhHhh6f", 5, *self._mask(mask), source, *move, *gain, *add)

    def figure(self, mask, source, background, dx, dy, level, gain=1.0):
        return struct.pack("<BHhhHHhhBf", 6, *self._mask(mask), source, background, dx, dy, level, gain)

    def pack(self):
        n = self.name.encode("ascii")
        lst = lambda e: struct.pack("<H", len(e)) + b"".join(e)  # noqa: E731
        out = [bytes([len(n)]) + n + struct.pack("<HHH", self.w, self.h, self.frames)]
        for store in (self.drawings, self.masks):
            out.append(struct.pack("<H", len(store)) + b"".join(struct.pack("<HH", a.shape[1], a.shape[0]) + a.tobytes() for a in store))
        out.append(struct.pack("<H", len(self.pictures)) + b"".join(struct.pack("<H", f) + lst(e) for f, e in self.pictures))
        out.append(struct.pack("<H", len(self.ops)) + b"".join(struct.pack("<H", f) + lst(e) for f, e in sorted(self.ops.items())))
        return b"".join(out)


# ---------------------------------------------------------------- picture helpers
def lum(a):
    return a.astype(np.float32).mean(-1)


def dilate(m, r):
    return np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(2 * r + 1))) > 0


def cells(m, k=2):
    """Grow a mask to whole k x k squares (Cinepak's colours change in steps of 2 pixels)."""
    h, w = m.shape
    c = m.reshape(h // k, k, w // k, k).any((1, 3))
    return np.repeat(np.repeat(c, k, 0), k, 1)


def blur(a, r):
    k = 2 * r + 1
    p = np.pad(a.astype(np.float64), ((r + 1, r), (r + 1, r)), "edge").cumsum(0).cumsum(1)
    return (p[k:, k:] - p[:-k, k:] - p[k:, :-k] + p[:-k, :-k]) / k / k


def box_mask(shape, box):
    m = np.zeros(shape, bool)
    x0, y0, x1, y1 = box
    m[y0:y1, x0:x1] = True
    return m


def font(name, px):
    return ImageFont.truetype(str(FONTS / name), round(px * SS))


def cropped(rgba):
    ys, xs = np.where(rgba[..., 3] > 0)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    return rgba[y0:y1, x0:x1], int(x0), int(y0)


def layers(size, parts):
    """Compose (alpha 0..1 array, colour) parts back to front to straight RGBA."""
    a, c = np.zeros(size[::-1]), np.zeros(size[::-1] + (3,))
    for pa, pc in parts:
        c = c * (1 - pa[..., None]) + np.array(pc, float) * pa[..., None]
        a = a * (1 - pa) + pa
    rgb = np.where(a[..., None] > 0, c / np.maximum(a, 1e-6)[..., None], 0)
    return np.dstack([rgb, a * 255]).round().clip(0, 255).astype(np.uint8)


def coverage(size, lines, stroke=0):
    """lines: (text, font name, px, x, y, anchor)."""
    im = Image.new("L", (size[0] * SS, size[1] * SS))
    d = ImageDraw.Draw(im)
    for text, name, px, x, y, anchor in lines:
        d.text((x * SS, y * SS), text, 255, font(name, px), anchor=anchor, stroke_width=round(stroke * SS))
    return im


def small(im, size, soft=0.0):
    if soft:
        im = im.filter(ImageFilter.GaussianBlur(soft * SS))
    return np.asarray(im.resize(size, Image.BOX), float) / 255


def narration(size, lines, px, x, y, lead, anchor="ma"):
    """White serif letters with a soft dark glow; lines from y on, one every "lead" pixels."""
    at = [(t, SERIF, px, x, y + i * lead, anchor) for i, t in enumerate(lines)]
    glow = np.maximum(small(coverage(size, at, 2.2), size, 1.4), 0.62 * small(coverage(size, at, 5), size, 3.2)) ** 0.8
    edge = small(coverage(size, at, 0.9), size, 0.45)
    return cropped(layers(size, [(glow * 0.86, (0, 0, 0)), (edge, (0, 0, 0)), (small(coverage(size, at), size), (255, 255, 255))]))


# ---------------------------------------------------------------- what lettering hides, seen in other frames
class Finder:
    """Collects questions for "cvconv --complete" (tools/video/Complete.cs)."""

    def __init__(self, cvconv, avi, v, folder):
        self.cvconv, self.avi, self.v, self.folder = cvconv, avi, v, Path(folder)
        self.masks, self.of, self.targets = [], [NONE] * len(v), []

    def hide(self, frame, mask):
        """Lettering in a frame (may be called several times)."""
        old = self.of[frame]
        new = mask if old == NONE else mask | self.masks[old]
        self.of[frame] = self.number(new)

    def number(self, mask):
        for i, m in enumerate(self.masks):
            if m is mask or (m == mask).all():
                return i
        self.masks.append(mask)
        return len(self.masks) - 1

    def ask(self, frame, mask, sources, reach):
        self.targets.append((frame, self.number(mask), reach, sources))

    def run(self):
        """{frame: [(mask, source frame, [(x, y, source x, source y)])]}"""
        job, out = self.folder / (self.avi.stem + ".job"), self.folder / (self.avi.stem + ".found")
        with open(job, "wb") as f:
            f.write(struct.pack("<H", len(self.masks)) + b"".join(m.astype(np.uint8).tobytes() for m in self.masks))
            f.write(struct.pack(f"<{len(self.of)}H", *self.of) + struct.pack("<H", len(self.targets)))
            for frame, m, reach, src in self.targets:
                f.write(struct.pack(f"<HHBBB{len(src)}H", frame, m, *reach, len(src), *src))
        old = self.folder / (self.avi.stem + ".asked")          # the search takes minutes: keep its answer for the same questions
        if not (out.exists() and old.exists() and old.read_bytes() == job.read_bytes()):
            subprocess.run([str(self.cvconv), "--complete", str(self.avi), str(job), str(out)], check=True)
            shutil.copy(job, old)
        b, p, found = out.read_bytes(), 0, {}
        for frame, number, _, _ in self.targets:
            n = struct.unpack_from("<I", b, p)[0]
            cells = np.frombuffer(b, "<u2", n * 5, p + 4).reshape(n, 5).tolist()
            p += 4 + n * 10
            by = {}
            for x, y, src, sx, sy in cells:
                by.setdefault(src, []).append((x, y, sx, sy))
            found.setdefault(frame, []).extend((self.masks[number], src, c) for src, c in sorted(by.items()))
        return found


# ---------------------------------------------------------------- opening
# name: box of the original lettering, frames where it stands still, frames to look for its fades
NARRATION = {
    "t1": ((550, 40, 632, 360), range(205, 290, 6), (180, 306)), "t2": ((280, 40, 360, 440), range(232, 290, 6), (200, 306)),
    "t3": ((20, 40, 70, 300), range(256, 290, 6), (225, 306)), "t4": ((545, 48, 624, 430), range(352, 430, 6), (331, 452)),
    "t5": ((300, 48, 350, 180), range(384, 430, 6), (359, 452)), "t6": ((18, 48, 92, 430), range(406, 430, 4), (391, 452)),
    "t7": ((30, 20, 150, 440), range(480, 590, 6), (451, 606)), "t8": ((545, 20, 624, 440), range(646, 655, 2), (634, 700)),
    "t9": ((26, 50, 96, 420), range(786, 824, 4), (769, 838)), "t10": ((552, 20, 634, 440), range(880, 975, 8), (851, 1080)),
    "t11": ((465, 20, 540, 450), range(884, 980, 8), (863, 1080)), "t12": ((196, 90, 240, 190), range(950, 1050, 8), (928, 1080)),
    "t13": ((10, 20, 80, 420), range(1000, 1054, 6), (974, 1080))}
ENGLISH = {                                                     # lines, size, x, y of the first line, anchor
    "t1": (["Across the endless ages,", "our forebears hand things down to us."], 23, 320, 112, "ma"),
    "t2": (["Government and language, music and dance:", "the great ones of the past built up this history."], 23, 320, 208, "ma"),
    "t3": (["And then, the history of food..."], 23, 320, 304, "ma"),
    "t4": (["They say the whole course of food in the Land of the Rising Sun", "is recorded in one single scroll:"], 20, 320, 26, "ma"),
    "t5": (["the Great Cookbook."], 28, 320, 92, "ma"),
    "t6": (["With every dish added to the Great Cookbook,", "the culture of food grows one dish richer."], 20, 320, 414, "ma"),
    "t7": (["One morning, a disciple driven by curiosity", "reached out for the Great Cookbook, which no one may touch."], 20, 320, 26, "ma"),
    "t8": (["The moment the Great Cookbook was opened,", "a whirl of letters and light burst from it and pierced the heavens."], 20, 320, 410, "ma"),
    "t9": (["In the open Great", "Cookbook, not a single", "letter was left."], 20, 24, 382, "la"),
    "t10": (["The loss of the Great Cookbook, the crystal of all food history,", "means the ruin of food culture itself."], 20, 320, 26, "ma"),
    "t11": (["By sage arts the disciple crossed", "into the past, to bring back", "the Great Cookbook."], 20, 296, 286, "la"),
    "t12": (["But..."], 20, 296, 372, "la"),
    "t13": (["what its completion would mean,", "the disciple had no way to know."], 20, 296, 402, "la")}
LEAD = 26


def lettering(v, name):
    """(mask of the original lettering, how strong it is in each frame of its span)"""
    (x0, y0, x1, y1), still, span = NARRATION[name]
    part = lambda i: lum(v[i][y0:y1, x0:x1])  # noqa: E731
    stack = np.stack([part(i) for i in still])
    med, low = np.median(stack, 0), stack.min(0)
    around = blur(med, 4)
    white, black = (med > 200) & (med > around + 45), (med < 60) & (med < around - 45)
    white, black = white & dilate(black, 3), black & dilate(white, 3)
    level = lambda i: float(part(i)[white].mean() - part(i)[black].mean())  # noqa: E731
    full = np.median([level(i) for i in still])
    alpha = {i: min(1.0, max(0.0, level(i) / full)) for i in range(*span)}
    ink = dilate(black, 5) | (dilate((low > 100) & (around < 90), 3) if name in ("t1", "t2", "t3", "t7", "t8", "t9") else dilate(white, 3))
    m = np.zeros(v.shape[1:3], bool)
    m[y0:y1, x0:x1] = ink
    return cells(m), alpha


STILL = {"t4": 330, "t5": 356, "t6": 390, "t8": 630, "t10": 850, "t11": 858, "t12": 926, "t13": 964}     # the same view without it
SCENES = {"t7": [(448, 606)], "t8": [(656, 669), (670, 677), (678, 683)]}         # moving views
NEAR = (1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 15)


YELLOW = (247, 220, 131)
BUBBLE_TEXT = ROOT / "translation" / "bubbles.json"                # the lines of each bubble (kept with the texts)
BUBBLES = [                                                     # box, a still frame, one without it, frames, size, colour, shift
    ((48, 206, 332, 356), 25, 46, (15, 46), 24, (128, 16, 8), 0),
    ((331, 116, 606, 290), 50, 76, (45, 77), 21.5, (16, 64, 150), 4),
    ((327, 126, 583, 276), 84, 106, (76, 107), 20, (190, 24, 96), 4),
    ((34, 150, 326, 303), 112, 135, (107, 136), 21.5, (72, 32, 140), -4),
    ((276, 156, 599, 300), 150, 166, (134, 166), 26, (176, 16, 16), 4)]


def bubbles(m, v):
    words = json.loads(BUBBLE_TEXT.read_text(encoding="utf-8"))
    for ((x0, y0, x1, y1), still, without, span, px, colour, shift), lines in zip(BUBBLES, words):
        a, b = v[still].astype(np.float32), v[without].astype(np.float32)
        near = np.abs(a - np.array(YELLOW)).max(-1) < 60
        ys, xs = np.where(near & box_mask(near.shape, (x0, y0, x1, y1)))
        # the bubble itself, without its tail: columns and rows that hold a good deal of yellow
        rows, cols = np.bincount(ys, minlength=m.h) > 40, np.bincount(xs, minlength=m.w) > 14
        x0, x1, y0, y1 = np.where(cols)[0].min(), np.where(cols)[0].max() + 1, np.where(rows)[0].min(), np.where(rows)[0].max() + 1
        cx, cy, ax, ay = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
        yy, xx = np.mgrid[0:m.h, 0:m.w]
        inside = ((xx - cx) / (ax - 7)) ** 2 + ((yy - cy) / (ay - 7)) ** 2 < 1
        ink = inside & (np.abs(a - np.array(YELLOW)).max(-1) > 24)
        ink = cells(dilate(ink, 2))
        area = (slice(int(y0), int(y1)), slice(int(x0), int(x1)))
        lead = round(px * 1.35)
        at = [(t, ROUND, px, cx + shift, cy + (i - 0.5) * lead, "mm") for i, t in enumerate(lines)]
        art = cropped(layers((m.w, m.h), [(small(coverage((m.w, m.h), at), (m.w, m.h)), colour)]))
        two = np.stack([a[area].ravel(), b[area].ravel()], 1)
        for n in range(*span):
            now = v[n][area].astype(np.float32).ravel()
            use = now < 250
            alpha = float(np.linalg.lstsq(two[use], now[use], rcond=None)[0][0])
            if alpha < 0.03:
                continue
            m.add(n, m.fill(ink), m.draw(art, alpha, YELLOW))


CLIFF = 850                                                     # the cliff without lettering, disciple at the left
WALK = (985, 1078)                                              # frames in which the disciple passes behind the letters
STEP, PACE, CLIMB = 40, 102, -0.17                              # frames of a double step, pixels it leads to the right; rise per frame


def disciple(m, v, hidden):
    """Behind the letters the disciple is copied from the same moment of an earlier double step."""
    top, bottom, wide = 96, 262, 92
    left = box_mask(v.shape[1:3], (0, 0, 440, 480))
    empty = m.picture(CLIFF, m.mix(left & box_mask(left.shape, (250, 60, 440, 270)), (1015, 1.0)))   # the cliff without anybody
    bg = v[CLIFF].astype(np.float32)
    bg[60:270, 250:440] = v[1015][60:270, 250:440]
    place = lambda n: 372 + (n - 985) * PACE / STEP  # noqa: E731
    for n in range(*WALK):
        now, ink = v[n].astype(np.float32), hidden[n]
        sky = ~ink & box_mask(ink.shape, (100, 60, 180, 230))
        gain = float((now[sky] * bg[sky]).sum() / (bg[sky] ** 2).sum())
        m.add(n, m.level(ink, CLIFF, (gain,) * 3))
        x0 = round(place(n))
        x1 = min(m.w, x0 + wide)
        if x0 >= m.w - 8 or gain < 0.05:
            continue
        seen = ~ink[top:bottom, x0:x1]

        def differs(k, dx, dy, step):
            if x0 - dx < 246 or x1 - dx > 462:
                return 1e9
            view = (slice(top - dy, bottom - dy, step), slice(x0 - dx, x1 - dx, step))
            a, b, to = v[k][view].astype(np.float32), bg[view], (slice(top, bottom, step), slice(x0, x1, step))
            there = np.clip(np.abs(a - b).max(-1, keepdims=True) / 11 - 1, 0, 1)
            figure = bg[to] * (1 - there) + a * there
            return float(np.abs(figure * gain - now[to])[seen[::step, ::step]].mean())

        best = (1e9,)
        for back in (1, 2, 3):
            for k in range(max(934, n - back * STEP - 4), min(986, n - back * STEP + 5)):
                far, up = round(place(n) - place(k)), round((n - k) * CLIMB)
                for dx in range(far - 8, far + 9, 2):
                    for dy in range(up - 8, up + 9, 2):
                        best = min(best, (differs(k, dx, dy, 3), k, dx, dy))
        if len(best) > 1:
            _, k, dx, dy = best
            best = min((differs(k, dx + i, dy + j, 1), k, dx + i, dy + j) for i in range(-2, 3) for j in range(-2, 3))
        zone = ink & box_mask(ink.shape, (x0, top, x1, bottom))
        if len(best) > 1 and zone.any():
            m.add(n, m.figure(zone, best[1], empty, best[2], best[3], 11, gain))


PLATE = 177


def plates(m, v):
    """The narration over the dishes. They slide down over black without turning, so what the letters hide of a dish is seen
    beside or between them in other frames; only the brightness differs."""
    (x0, y0, x1, y1), _, _ = NARRATION["t9"]
    low = np.stack([lum(v[i][y0:y1, x0:x1]) for i in range(776, 824, 2)]).min(0)
    ink = np.zeros(v.shape[1:3], bool)
    ink[y0:y1, x0:x1] = dilate(low > 45, 2)
    ink = cells(ink | ~dilate(~dilate(ink, 2), 2))
    yy, xx = np.mgrid[0:m.h, 0:m.w]
    clean = {n: v[n].astype(np.float32) for n in range(764, 838)}
    # some frames are in colour, others nearly grey: copy from the same kind
    tint = {n: float((c := f[f.max(-1) > 40]).size and ((c.max(-1) - c.min(-1)) / c.max(-1)).mean()) for n, f in clean.items()}
    dishes = []
    for ref, (cx, cy, ax, ay), power, frames, step in ((768, (PLATE, 151, 124, 74), 2.5, range(769, 802), 5),
                                                      (812, (32, 285, 82, 82), 2, range(787, 834), 7)):
        shape = np.abs((xx - cx) / ax) ** power + np.abs((yy - cy) / ay) ** power <= 1
        py, px = np.where(shape & ~ink)
        at = {ref: (0, 0)}
        for order in ([n for n in frames if n > ref], [n for n in frames if n < ref][::-1]):
            old = (0, 0)
            for n in order:                                     # follow the dish
                best = (-1.0, old)
                for dy in range(old[1] - 3 * step, old[1] + 3 * step + 1):
                    for dx in range(old[0] - 2, old[0] + 3):
                        qx, qy = px + dx, py + dy
                        ok = (qx >= 0) & (qx < m.w) & (qy >= 0) & (qy < m.h)
                        ok[ok] = ~ink[qy[ok], qx[ok]]
                        if ok.sum() < 1200:
                            continue
                        a, b = clean[ref][py[ok], px[ok]].mean(-1), clean[n][qy[ok], qx[ok]].mean(-1)
                        a, b = a - a.mean(), b - b.mean()
                        best = max(best, (float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1)), (dx, dy)))
                if best[0] < 0.3:
                    break
                at[n] = old = best[1]
        dishes.append((shape, at))
    for n in lettering(v, "t9")[1]:
        m.add(n, m.level(ink, n, (0, 0, 0)))
        for shape, at in dishes[::-1]:
            if n not in at:
                continue
            if shape is dishes[0][0]:                           # the plate of rice balls: its left end is the right one mirrored
                todo = ink & moved(shape, *at[n])
                if todo.any():
                    m.add(n, m.fill(todo, n, fit=True, move=(-1, 2 * PLATE + 2 * at[n][0], 1, 0)))
                continue
            there = lambda k, s=shape: moved(s, *at[k])  # noqa: E731
            todo = ink & there(n)
            for k in sorted(at, key=lambda k: (abs(k - n) + 150 * abs(tint[k] - tint[n]), k)):
                dx, dy = at[k][0] - at[n][0], at[k][1] - at[n][1]
                if k == n or not todo.any() or abs(tint[k] - tint[n]) > 0.12:
                    continue
                free = moved(there(k) & ~ink if k > 768 else there(k), -dx, -dy)
                use, both = todo & free, there(n) & free & ~ink
                if use.sum() < 12 or both.sum() < 300:
                    continue
                here, far = clean[n][both], clean[k][np.where(both)[0] + dy, np.where(both)[1] + dx]
                if far.mean() < 12:
                    continue
                gain = [float(min(4, (here[:, c] * far[:, c]).sum() / ((far[:, c] ** 2).sum() + 1))) for c in range(3)]
                m.add(n, m.level(use, k, gain, move=(dx, dy)))
                todo &= ~use
            if todo.any():
                m.add(n, m.fill(todo))
    return ink


def moved(mask, dx, dy):
    out = np.zeros_like(mask)
    h, w = mask.shape
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = mask[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return out


def opening(v, find):
    m = Movie("open.avi", v)
    marks = {name: lettering(v, name) for name in NARRATION}
    hidden = {}
    for mask, alpha in marks.values():
        for n, a in alpha.items():
            if a >= 0.02:
                find.hide(n, mask)
                hidden[n] = hidden[n] | mask if n in hidden else mask
    for name, scenes in SCENES.items():
        mask, alpha = marks[name]
        for lo, hi in scenes:
            for n in range(lo, hi + 1):
                if alpha.get(n, 0) >= 0.02:
                    find.ask(n, mask, [n + s * k for k in NEAR for s in (-1, 1) if lo <= n + s * k <= hi], (40, 30))
    found = find.run()
    for name, (mask, alpha) in marks.items():
        for n, a in alpha.items():
            if a >= 0.02 and name != "t9" and not (name in ("t10", "t11", "t12", "t13") and n >= WALK[0]):
                still = name in STILL and not (name == "t8" and 655 < n < 684)
                m.add(n, m.fill(mask, 704 if name == "t8" and n > 655 else STILL[name], fit=True) if still else m.fill(mask))
    bubbles(m, v)
    plates(m, v)
    disciple(m, v, hidden)
    for n, parts in found.items():
        m.add(n, *(m.cells(mask, src, c) for mask, src, c in parts))
    for name, (mask, alpha) in marks.items():                   # all repairs first, then the English on top
        lines, px, x, y, anchor = ENGLISH[name]
        art = narration((m.w, m.h), lines, px, x, y, LEAD, anchor)
        for n, a in alpha.items():
            if a >= 0.02:
                m.add(n, m.draw(art, a))
    return m


# ---------------------------------------------------------------- Lives of the Great
TITLE_ART = "KaushanScript-Regular.ttf"
# each page: a frame in its middle, its cards from left to right (name, years, text); then the bare cloth after it
PAGES = [
    (115, [("Empress Suiko", "554-628", "Japan's first Empress. With Prince Shotoku she made the 12 court ranks and the 17-article constitution, "
            "to put the throne at the center of politics."),
           ("Himiko", "late Yayoi, ?-c. 247", "Queen of Yamatai, one of many small countries in the Japan of her day. She had 1,000 servants, all women, "
            "and was feared for her supernatural powers.")]),
    (232, [("Nakatomi no Kamatari", "614-669", "In the mid-7th century he brought down the Soga clan and led the Taika Reform, which ended private "
            "ownership of land. He was given the name Fujiwara."),
           ("Prince Shotoku", "574-622", "To unite a land of warring clans, he helped create 12 court ranks based on ability and a 17-article "
            "constitution: 'Get along and do not quarrel.'")]),
    (370, [("Emperor Kanmu", "737-806", "Monks were gaining power and nobles were feuding, so he moved the capital to Heian-kyo, now Kyoto, to put politics "
            "right. The Heian period lasted some 400 years."),
           ("Fujiwara no Fuhito", "659-720", "Son of Kamatari. He tied his family to the imperial house, set up the Taiho Code in 701 and moved the capital "
            "from Omi (Shiga) to Nara in 710.")]),
    (492, [("Taira no Kiyomori", "1118-1181", "When the court and the Fujiwara fell out, both sides called on warriors. His Taira clan beat the Minamoto, "
            "and he became the first warrior to rule."),
           ("Murasaki Shikibu", "978-1016?", "The kana scripts developed, and writers flourished. Her masterpiece, The Tale of Genji, follows the life of a "
            "Heian noble and captures the gentle sadness of things."),
           ("Fujiwara no Michinaga", "966-1027", "The Fujiwara ruled as regents and chief advisers to the emperors. Under him and his son Yorimichi they "
            "were at their peak, with vast private estates.")]),
    (630, [("Ashikaga Takauji", "1305-1358", "He founded the Muromachi shogunate in Kyoto. It shone under Yoshimitsu, but the daimyo grew ever stronger, and "
            "100 years of war began: the Sengoku period."),
           ("Emperor Go-Daigo", "1288-1339", "He destroyed the weakened Kamakura shogunate and won power back for the court. Two years later Takauji rebelled "
            "and drove him into the mountains of Nara."),
           ("Minamoto no Yoritomo", "1147-1199", "Captured by the Taira, he was saved by Kiyomori's mother. Later he and his brother Yoshitsune crushed them, "
            "and he began warrior rule in Kamakura.")]),
    (755, [("Uesugi Kenshin", "1530-1578", "Daimyo of Echigo (Niigata). He fought Takeda Shingen five times at Kawanakajima, and neither ever won. Bold from "
            "childhood, he also loved learning and poetry."),
           ("Takeda Shingen", "1521-1573", "Daimyo of Kai (Yamanashi). He beat the Tokugawa and Oda in 1572, but soon died of illness. Kenshin, his foe for "
            "11 years, mourned him as a true hero.")]),
    (883, [("Toyotomi Hideyoshi", "1536-1598", "Born poor in Owari (Aichi), he rose under Nobunaga by his sharp wits and united Japan in 1590. He also tried "
            "to conquer Korea and Ming China, but failed."),
           ("Oda Nobunaga", "1534-1582", "With guns he beat one daimyo after another and all but ended the Sengoku wars. He built Azuchi Castle and was killed "
            "by his vassal Akechi Mitsuhide.")]),
    (1017, [("Chikamatsu Monzaemon", "1653-1724", "In the Genroku years townspeople's culture blossomed, with puppet theater and kabuki. He wrote many "
             "masterpieces for them about duty and human feeling."),
            ("Matsuo Basho", "1644-1694", "Born a samurai, he became a poet and toured the country. Works like The Narrow Road to the Deep North look deep into "
             "nature and life."),
            ("Tokugawa Ieyasu", "1542-1616", "When he was given the Kanto, Edo was just open fields. In 1600 he won at Sekigahara, then founded the Edo "
             "shogunate, which lasted 250 years.")]),
    (1141, [("Katsushika Hokusai", "1760-1849", "He took up woodblock printing at about 14 and drew it all: beauties, birds and flowers, even manga. He "
             "greatly influenced the French Impressionists."),
            ("Hiraga Gennai", "1729-1779", "An inventor called the Edison of Japan, known for his generator in a wooden box. Easily bored, he mastered no one "
             "field, and he died in jail."),
            ("Sugita Genpaku", "1733-1817", "A Dutch book of anatomy showed this doctor how wrong Japan's old charts of the body were. His translation was a "
             "giant leap for Japanese medicine.")]),
    (1272, [("Katsu Kaishu", "1823-1899", "He built the shogunate's navy and made its first Pacific crossing. In 1868 he talked with Saigo Takamori and gave up "
             "Edo Castle without bloodshed."),
            ("Sakamoto Ryoma", "1835-1867", "To topple the feeble shogunate and build a new Japan, he united the Choshu and Satsuma domains. He was "
             "assassinated at 33, just before it fell."),
            ("Saigo Takamori", "1827-1877", "When America and others demanded that Japan open up, he set out to honor the Emperor and expel the foreigners. That "
             "grew into the fall of the shogunate.")]),
    (1405, [("Ito Hirobumi", "1841-1909", "He succeeded Okubo as Meiji leader, created the cabinet system and became the first prime minister in 1885. He was "
             "later assassinated in Manchuria."),
            ("Fukuzawa Yukichi", "1835-1901", "Meiji thinker and teacher. He toured the West as a young man and founded Keio Gijuku. His book An Encouragement "
             "of Learning urged Japan to catch up."),
            ("Okubo Toshimichi", "1830-1878", "The Emperor was back at the center, Edo became Tokyo, and Japan opened up to the West. This former Satsuma "
             "samurai led the new government's reforms.")]),
    (1533, [("Natsume Soseki", "1867-1916", "He wrote Botchan while Japan raced ahead after beating Russia. He poked fun at the vulgar side of that world and "
             "raised the novel to an art."),
            ("Okuma Shigenobu", "1838-1922", "His Constitutional Reform Party helped give Japan its first parliament. He was foreign minister and prime minister, "
             "and founded Waseda University."),
            ("Itagaki Taisuke", "1837-1919", "He helped bring down the shogunate, then demanded an elected parliament. In 1881 he formed Japan's first political "
             "party, the Liberal Party.")]),
    (1657, [("Inukai Tsuyoshi", "1855-1932", "The universal suffrage law he fought for opened an age of democracy. But after a deep slump and the Great Kanto "
             "Earthquake, militarism led Japan into World War II."),
            ("Noguchi Hideyo", "1876-1928", "Surgery freed the fingers he had burned as a child, so he became a doctor. Famous for his syphilis research, he died "
             "of yellow fever while studying it.")])]
CLOTH = [293, 293, 304, 304, 815, 815, 815, 1077, 1077, 1077, 1590, 1590, 1590]     # the bare cloth of each page
PAPER = (255, 222, 189)                                         # the plain lower part of the cards
PLACES = {2: [(140, 290), (344, 494)], 3: [(41, 191), (245, 395), (449, 599)]}
CARD_TOP, CARD_BOTTOM = 160, 416
HEADER, HEADING = (4, 4, 164, 52), (4, 4, 256, 52)              # the original lettering, ours


def wrap(text, name, px, width):
    f, lines = font(name, px), [""]
    for word in text.split():
        t = (lines[-1] + " " + word).strip()
        if f.getlength(t) <= width * SS:
            lines[-1] = t
        else:
            lines.append(word)
    return lines


def biography(m, x0, x1, name, years, text):
    """Dark letters for the plain part of a card (x0..x1)."""
    px, lead, mid, y = 15.5, 18, (x0 + x1) // 2, CARD_TOP + 6
    parts = [name]
    if font("palab.ttf", 16.5).getlength(name) > (x1 - x0 - 6) * SS:
        cut = name.index(" ")
        parts = [name[:cut], name[cut + 1:]]
    lines = [(t, "palab.ttf", 16.5, mid, y + i * 18, "ma") for i, t in enumerate(parts)]
    y += 18 * len(parts) + 2
    lines.append((years, "pala.ttf", 14, mid, y, "ma"))
    y += 23
    body = wrap(text, "pala.ttf", px, x1 - x0 - 8)
    if y + len(body) * lead > CARD_BOTTOM - 1:
        raise SystemExit(f"{name}: {len(body)} lines are too many")
    lines += [(t, "pala.ttf", px, x0 + 5, y + i * lead, "la") for i, t in enumerate(body)]
    ink = np.minimum(1, small(coverage((m.w, m.h), lines), (m.w, m.h)) * 1.25)
    return cropped(layers((m.w, m.h), [(ink, (24, 12, 8))]))


def brush(m, text, px, x, y, face, edge, shadow, width=1.6, anchor="ls"):
    """Brush lettering with a light edge and a shadow, as the original title."""
    at, size = [(text, TITLE_ART, px, x, y, anchor)], (m.w, m.h)
    parts = []
    if shadow:
        parts.append((np.roll(small(coverage(size, at, width), size, 1.2), (3, 3), (0, 1)) * shadow, (20, 6, 0)))
    if edge:
        parts.append((small(coverage(size, at, width), size), edge))
    return cropped(layers(size, parts + [(small(coverage(size, at), size), face)]))


def weights(now, basis):
    """[(number in basis, weight)]: one picture, or a cross-fade of two that belong together, closest to now."""
    one = [float(((now - b) ** 2).mean()) for b in basis]
    i = int(np.argmin(one))
    best = (one[i], [(i, 1.0)])
    for i in range(len(basis) - 1):
        d = basis[i] - basis[i + 1]
        a = float(np.clip(((now - basis[i + 1]) * d).sum() / ((d * d).sum() + 1), 0, 1))
        e = float(((now - basis[i + 1] - a * d) ** 2).mean())
        if 0.03 < a < 0.97 and e < 0.9 * best[0]:
            best = (e, [(i, a), (i + 1, 1 - a)])
    return best


def settled(v, f):
    """The movie gets a little blurred twice a second; the frame most like its neighbours is a sharp one."""
    some = np.stack([v[f + i][::4, ::4].astype(np.int16) for i in range(15)])
    return f + int(np.argmin([np.median(np.abs(some - s).mean((1, 2, 3))) for s in some]))


def lives(v, find):
    m = Movie("about2.AVI", v)
    pages = [(settled(v, f), c) for f, c in PAGES]
    shape = (m.h, m.w)
    cards = lambda i: PLACES[len(pages[i][1])]  # noqa: E731
    plain = lambda i: np.logical_or.reduce([box_mask(shape, (a, CARD_TOP, b, CARD_BOTTOM)) for a, b in cards(i)])  # noqa: E731
    # page headers: black brush letters on five kinds of cloth
    x0, y0, x1, y1 = HEADER
    head = box_mask(shape, HEADER)
    ink = {}
    for era in sorted(set(CLOTH)):
        same = [pages[i][0] for i in range(len(pages)) if CLOTH[i] == era]
        dark = np.median(np.stack([lum(v[f]) for f in same]), 0)
        mark = np.zeros(shape, bool)
        mark[y0:y1, x0:x1] = (dark < np.minimum(100, blur(dark, 8) - 25))[y0:y1, x0:x1]
        ink[era] = mark
    votes = np.sum([k for k in ink.values()], 0) >= 3           # the same letters on every cloth
    letters = cells(dilate(votes, 2)) & head
    still = sorted({p[0] for p in pages} | set(CLOTH))
    for f in still:
        find.hide(f, letters)
    for f in still:
        find.ask(f, letters, [f], (120, 12))
    found = find.run()
    header = brush(m, "Lives of the Great", 34, 12, 40, (16, 10, 8), None, 0)
    pictures = {}
    for f in still:
        edits = [m.cells(mask, SELF, c) for mask, src, c in found[f]]
        for i in [i for i in range(len(pages)) if pages[i][0] == f]:
            edits.append(m.level(plain(i), SELF, (0, 0, 0), PAPER))
            for (a, b), card in zip(cards(i), pages[i][1]):
                edits.append(m.draw(biography(m, a, b, *card)))
        pictures[f] = m.picture(f, *edits, m.draw(header))
    # the title: cloth without lettering is frame 8; two bands of haze lie over it
    first, full = 8, 28
    a, b = v[first].astype(float), v[full].astype(float)
    marks = np.abs(b - a).max(-1) > 40
    signs = dilate(marks & ~box_mask(shape, (440, 304, 640, 398)), 3) & box_mask(shape, (440, 0, 640, 480))
    gain, add = haze_of(a[320:384, 260:440], b[320:384, 260:440])
    under = a * gain + add
    signs |= dilate((np.abs(b - under).max(-1) > 40) & box_mask(shape, (440, 304, 640, 398)), 3)
    signs = cells(signs)
    yy, xx = np.mgrid[0:m.h, 0:m.w]                             # the lowest band, and the round end of the middle one
    band = box_mask(shape, (222, 305, 640, 397)) | (box_mask(shape, (400, 112, 498, 204)) | ((xx - 498) ** 2 + (yy - 158) ** 2 < 45.5 ** 2))
    title = m.picture(full, m.level(signs & ~band, first), m.level(signs & band, first, (gain,) * 3, add),
                      m.draw(brush(m, "3,000-Year Diner", 58, 300, 178, (74, 22, 8), (255, 240, 224), 0.7, 2, "ms")),
                      m.draw(brush(m, "Lives of the Great", 50, 426, 368, (74, 22, 8), (255, 240, 224), 0.7, 2, "ms")))
    zone = signs | box_mask(shape, (40, 90, 620, 215)) | box_mask(shape, (215, 295, 640, 405))
    worst = 0
    look = (slice(2, 470, 3), slice(200, 620, 3))
    small_v = lambda f: v[f][look].astype(np.float32)  # noqa: E731
    for n in range(10, 45):
        e, w = weights(small_v(n), [small_v(first), small_v(full)])
        worst = max(worst, e)
        w = [(title if i else first, k) for i, k in w]
        if w != [(first, 1.0)]:
            m.add(n, m.mix(zone, *w))
    # the pages
    fronts = {p[0] for p in pages}
    order = [(8, None)] + [(p[0], i) for i, p in enumerate(pages)]
    for (f, i), (g, j) in zip(order, order[1:] + [(None, None)]):
        end = g if g else len(v)
        names = [f] + ([CLOTH[i]] if i is not None else []) + ([CLOTH[j]] if g and i is not None else []) + ([g] if g else [8])
        names = list(dict.fromkeys(names))
        # the heading, and every card by itself: they do not fade quite together
        zones = [(HEADING, (slice(2, 50, 2), slice(260, 640, 2)))]
        for a, b in sorted(set((cards(i) if i is not None else []) + (cards(j) if g else []))):
            zones.append(((a, CARD_TOP, b, CARD_BOTTOM), (slice(62, 420, 2), slice(a, b, 2))))
        for box, view in zones:
            basis = [v[k][view].astype(np.float32) for k in names]
            for n in range(45 if i is None else f, end):
                e, w = weights(v[n][view].astype(np.float32), basis)
                worst = max(worst, e)
                if box is HEADING or any(names[q] in fronts for q, _ in w):
                    m.add(n, m.mix(box_mask(shape, box), *((pictures.get(names[q], names[q]), k) for q, k in w)))
    print(f"about2: greatest difference between a frame and its mixture: {float(worst) ** 0.5:.1f}")
    return m


def haze_of(a, b):
    """b = a * gain + add (three values)"""
    ma, mb = a.reshape(-1, 3).mean(0), b.reshape(-1, 3).mean(0)
    gain = float((((a - ma) * (b - mb)).sum()) / ((a - ma) ** 2).sum())
    return gain, tuple(float(x) for x in mb - gain * ma)


# ---------------------------------------------------------------- the two credit movies
def painted(size, text, px, x, y, paint, edge, glow, face="palab.ttf", width=1.4):
    """Lettering in several colours (paint: whole picture of colours) with an edge and a glow (strength, radius, colour)."""
    at = [(t, face, px, x, y + i * round(px * 1.3), "mm") for i, t in enumerate(text)]
    core = small(coverage(size, at), size)
    parts = [(np.minimum(1, small(coverage(size, at, r / 2), size, r / 2) * k), c) for k, r, c in glow]
    parts.append((small(coverage(size, at, width), size), edge))
    rgba = layers(size, parts + [(core, (0, 0, 0))]).astype(float)
    rgba[..., :3] += paint * (core[..., None] * 255 / np.maximum(rgba[..., 3:], 1))
    return cropped(rgba.clip(0, 255).astype(np.uint8))


def ramp(size, stops, along_x):
    """Colours running through the stops: (position, colour)."""
    n = np.arange(size[0] if along_x else size[1])
    line = np.stack([np.interp(n, [p for p, _ in stops], [c[i] for _, c in stops]) for i in range(3)], -1)
    return np.broadcast_to(line[None] if along_x else line[:, None], (size[1], size[0], 3))


def great(v, find):
    """Letters that come and go on black."""
    m = Movie("GREAT.AVI", v)
    size = (m.w, m.h)
    red = painted(size, ["The Great Cookbook", "Is Complete"], 46, 320, 211, ramp(size, [(192, (62, 0, 0)), (228, (206, 58, 38)), (252, (62, 0, 0)), (288, (206, 58, 38))], False),
                  (255, 236, 226), [(0.75, 18, (120, 44, 34)), (1.3, 8, (244, 170, 150))], "georgiab.ttf", 1.4)
    white = painted(size, ["And now, on to the future..."], 30, 320, 240, ramp(size, [(0, (255,) * 3), (1, (255,) * 3)], True), (0, 0, 0), [], "palabi.ttf", 0)
    for art, box, full, span in ((red, (0, 130, 640, 350), 20, range(0, 41)), (white, (270, 40, 370, 460), 420, range(390, 454))):
        x0, y0, x1, y1 = box
        light = lambda n: float(v[n][y0:y1, x0:x1].astype(np.float32).mean())  # noqa: E731
        for n in span:
            a = min(1.0, light(n) / light(full))
            if a > 0.004:
                m.add(n, m.level(box_mask((m.h, m.w), box), n, (0, 0, 0)), m.draw(art, a))
    return m


def about(v, find):
    m = Movie("about.AVI", v)
    size, bare, full = (m.w, m.h), 22, 38
    x0, y0, x1, y1 = box = (104, 10, 168, 190)
    letters = cells(dilate((np.abs(v[full].astype(int) - v[bare]).max(-1) > 16) & box_mask((m.h, m.w), box), 2))
    stops = [(30, (236, 72, 60)), (66, (244, 156, 50)), (102, (240, 214, 84)), (138, (110, 200, 90)), (174, (84, 150, 240)), (204, (170, 100, 230)),
             (238, (236, 84, 120))]
    art = painted(size, ["3,000-Year Diner"], 27, 136, 98, ramp(size, stops, True), (20, 10, 8), [(0.6, 4, (0, 0, 0))], TITLE_ART, 1)
    a, b = v[full][y0:y1, x0:x1].astype(np.float32), v[bare][y0:y1, x0:x1].astype(np.float32)
    for n in range(bare + 1, 58):
        k = float(((v[n][y0:y1, x0:x1] - b) * (a - b)).sum() / ((a - b) ** 2).sum())
        if k > 0.015:
            m.add(n, m.level(letters, bare), m.draw(art, k))
    return m


MOVIES = {"open.avi": opening, "about2.AVI": lives, "GREAT.AVI": great, "about.AVI": about}


def decode(cvconv, avi, w, h, folder):
    raw = Path(folder) / (avi.stem + ".rgb")
    if not raw.exists():
        subprocess.run([str(cvconv), "--dump-rgb", str(avi), str(raw)], check=True)
    return np.memmap(raw, np.uint8, "r").reshape(-1, h, w, 3)


def main():
    src, cvconv = Path(sys.argv[1]), Path(sys.argv[2]).resolve()
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else ROOT / "translation" / "movies.dat"
    movies = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        folder = sys.argv[4] if len(sys.argv) > 4 else tmp
        only = sys.argv[5:]                                     # for trying things out: only these movies
        for name, make in MOVIES.items():
            if only and name not in only:
                continue
            w, h = (272, 200) if name == "about.AVI" else (640, 480)
            v = decode(cvconv, src / name, w, h, folder)
            m = make(v, Finder(cvconv, src / name, v, folder))
            movies.append(m.pack())
            print(f"{name}: {len(m.drawings)} drawings, {len(m.masks)} masks, {len(m.pictures)} pictures, {len(m.ops)} frames", flush=True)
            del m
    data = b"BMV3" + struct.pack("<H", len(movies)) + b"".join(movies)
    out.write_bytes(gzip.compress(data, 9, mtime=0))
    print(f"{out.name}: {out.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
