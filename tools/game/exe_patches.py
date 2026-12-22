"""Engine patches for 3000nen.exe 1.0.0.0 (addresses are for that file only; found from the Only You edition's). Each patch checks the bytes it replaces.
p: tools/exe/pepatch.PE; log: list of one-line notes for the build report."""
import struct

import game

BASE = 0x400000


def swap(p, va, old, new, what):
    o = p.off(va - BASE)
    old, new = bytes.fromhex(old), bytes.fromhex(new)
    got = bytes(p.b[o:o + len(old)])
    if got != old or len(new) != len(old):
        raise SystemExit(f"{what}: unexpected bytes at {va:X}: {got.hex()}")
    p.b[o:o + len(new)] = new


def no_cd(p, log):
    """CD check (0x40DE20): looks for a CD-ROM drive whose disc is called '3000' and returns its letter, 0 if there is none; called
    once, at start-up (0x40DF7D), which only tests the result. Setup installs all data: answer 1."""
    swap(p, 0x40DF7D, "e89efeffff", "b001909090", "disc check")
    log.append("disc check skipped (all data is installed)")



def asm(va, parts):
    """Tiny assembler: parts are bytes, ('label', name) or (opcode_byte, name) for a short jump/jcc to a label,
    or ('call', target_va)."""
    def size(x):
        return 0 if x[0] == "label" else 5 if x[0] == "call" else 2
    pos, labels = 0, {}
    for x in parts:
        if isinstance(x, bytes):
            pos += len(x)
        else:
            if x[0] == "label":
                labels[x[1]] = pos
            pos += size(x)
    out = bytearray()
    for x in parts:
        if isinstance(x, bytes):
            out += x
        elif x[0] == "label":
            continue
        elif x[0] == "call":
            out += b"\xe8" + struct.pack("<i", x[1] - (va + len(out) + 5))
        else:
            rel = labels[x[1]] - (len(out) + 2)
            assert -128 <= rel <= 127, x
            out += bytes([x[0]]) + struct.pack("<b", rel)
    return bytes(out)


def jump(p, at, old, code, what):
    """Replace the bytes at `at` with a jump to new code; code(va) -> bytes. Rest of the old bytes: nop."""
    va = p.alloc_code(code)
    swap(p, at, old, (b"\xe9" + struct.pack("<i", va - (at + 5))).ljust(len(bytes.fromhex(old)), b"\x90").hex(), what)


def back(va, code, target):
    return code + b"\xe9" + struct.pack("<i", target - (va + len(code) + 5))


def keep_case(p, log):
    """The script line reader (0x41EBC0) lower-cases every line (CString::MakeLower) so that keywords match. New version:
    a line that is one quoted text loses its quotes and keeps its case; otherwise only text outside quotes is lowered."""
    at = 0x41EC64
    o = p.off(at - BASE)
    old = struct.unpack_from("<i", p.b, o + 1)[0] + at + 5
    assert p.b[o] == 0xE8 and old == 0x4ABB35, "lowercase: unexpected call"
    h = bytes.fromhex
    JE, JNE, JB, JBE, JA, JMP = 0x74, 0x75, 0x72, 0x76, 0x77, 0xEB

    def cave(va):
        return asm(va, [
            h("56"), h("8bf1"), ("call", 0x4AB67C), h("8b36"),        # push esi; esi=this; CopyBeforeWrite; esi=data
            h("803e22"), (JNE, "low"),                                # first char '"'?
            h("8bc6"), ("label", "f"), h("803800"), (JE, "fe"), h("40"), (JMP, "f"),
            ("label", "fe"), h("48"), h("3bc6"), (JBE, "low"),        # eax = last char, len >= 2
            h("803822"), (JNE, "low"),
            h("c60000"),                                              # drop closing quote
            h("8bd6"), ("label", "m"), h("8a4201"), h("8802"), h("42"), h("84c0"), (JNE, "m"),  # shift left 1
            h("836ef802"), h("5e"), h("c3"),                          # nDataLength -= 2
            ("label", "low"), h("33d2"),
            ("label", "l"), h("8a06"), h("84c0"), (JE, "done"),
            h("3c22"), (JNE, "n1"), h("80f201"), (JMP, "next"),
            ("label", "n1"), h("3c81"), (JB, "n2"), h("807e0100"), (JE, "next"), h("46"), (JMP, "next"),
            ("label", "n2"), h("84d2"), (JNE, "next"),
            h("3c41"), (JB, "next"), h("3c5a"), (JA, "next"), h("0c20"), h("8806"),
            ("label", "next"), h("46"), (JMP, "l"),
            ("label", "done"), h("5e"), h("c3"),
        ])
    va = p.alloc_code(cave)
    struct.pack_into("<i", p.b, o + 1, va - (at + 5))
    log.append("script reader: keeps quoted text's case")


def outline_font(p, log):
    """Outlined text asks for a Shift-JIS font without a name (its face buffer 0x4F60FC is never filled). Ask for Arial."""
    face = struct.pack("<I", BASE + p.alloc(b"Arial\0"))
    swap(p, 0x46881F, "68fc604f00", "68" + face.hex(), "outline font")
    swap(p, 0x46882C, "6880000000", "6800000000", "outline font charset")
    log.append("outline font: Arial")


def morning_check(p, log):
    """0x447250 decides if the restaurant may open; it compares the age of kitchen, register and restroom (this+0x1C0/1C4/1C8)
    without checking that they exist (the same code crashed Bistro 2 when one was missing). Missing: answer 'may not open'."""
    h = bytes.fromhex

    def cave(va):
        c = asm(va, [(0xEB, "chk"), ("label", "bad"), h("32c0c3"), ("label", "chk"),
                     h("8b81c001000085c0"), (0x74, "bad"), h("8b81c401000085c0"), (0x74, "bad"),
                     h("8b81c801000085c0"), (0x74, "bad"), h("558bec6aff")])
        return back(va, c, 0x447255)
    jump(p, 0x447250, "558bec6aff", cave, "morning check")
    log.append("morning check: no crash when an installation is missing")


def floating_frame(p, log):
    """Status panel frame (MFC CMiniDockFrameWnd::Create, 0x4B5F55): without WS_SYSMENU Windows draws no close button,
    which would lose the panel for good. Then there is no system menu to edit: skip both blocks that do."""
    for at, lo in ((0x4B5F5E, "3b"), (0x4B5F75, "33")):
        swap(p, at, f"b800{lo}c880", f"b800{lo}c080", "floating frame style")
    swap(p, 0x4B5FC4, "ff151c064d00", "83c408eb3f90", "floating frame menu")      # drop 2 args, go to 0x4B6008
    swap(p, 0x4B6023, "741f", "eb1f", "floating frame 'Hide'")
    log.append("status panel: no close button")


def panel_title(p, log):
    """The panel's caption is empty. After it is floated, 0x469C18 stores its frame (eax); set the frame's title and the
    dock bar's (MFC copies that one to the frame on later updates)."""
    imp = {i.name: struct.pack("<I", i.address) for e in p.pe.DIRECTORY_ENTRY_IMPORT for i in e.imports if i.name}
    h, title = bytes.fromhex, struct.pack("<I", BASE + p.alloc(b"Status\0"))

    def cave(va):
        c = h("8945d4") + b"\x68" + title + h("ff701c") + b"\xff\x15" + imp[b"SetWindowTextA"]     # frame
        c += h("8b45c4ffb0d8000000") + b"\xff\x15" + imp[b"GetParent"]                           # bar = this+0xBC
        c += b"\x68" + title + h("50") + b"\xff\x15" + imp[b"SetWindowTextA"] + h("6a00")
        return back(va, c, 0x469C1D)
    jump(p, 0x469C18, "8945d46a00", cave, "panel title")
    log.append("status panel title: Status")


def title_separator(p, log):
    """Main window title: 'app name' + ' ' + 'file' -> ' - '."""
    swap(p, 0x469D4E, "68e0e84e00", "68" + struct.pack("<I", BASE + p.alloc(b" - \0")).hex(), "title separator")
    log.append("window title: name - file")


def empty_reservations(p, log):
    """Opening, today's and yesterday's data: rows without a reservation grey out their 'guests' labels (EnableWindow); hide them
    (ShowWindow) instead."""
    for at in (0x42BB5B, 0x42E56B, 0x472A40):
        swap(p, at, "e8" + struct.pack("<i", 0x4AADA4 - (at + 5)).hex(), "e8" + struct.pack("<i", 0x4AAD62 - (at + 5)).hex(),
             "empty reservations")
    log.append("reservations: empty rows hide their labels")


def chart_legend(p, log):
    """Guest charts: the legend starts 65 pixels from the right edge, too narrow for English. Make it 115."""
    swap(p, 0x40A1D8, "83ea41", "83ea73", "chart legend")
    log.append("charts: wider legend")


def second_start(p, log):
    """Started again while it runs, the game looks for its own window and brings it to the front. The original treats
    every window's private data as a pointer (0x411AD0, called by EnumWindows), which crashes today. Compare the window's
    class and title instead."""
    imp = {i.name: struct.pack("<I", i.address) for e in p.pe.DIRECTORY_ENTRY_IMPORT for i in e.imports if i.name}
    h, name = bytes.fromhex, game.APP_NAME.encode("ascii")[:8]
    ask = h("6a5a8d45a050ff7508ff15")                              # f(hwnd, buffer at ebp-0x60, 90)

    def cave(va):
        return asm(va, [
            h("558bec83ec60"),
            ask, imp[b"GetClassNameA"], h("817da0") + b"Afx:", (0x75, "no"),
            ask, imp[b"GetWindowTextA"], h("817da0") + name[:4], (0x75, "no"), h("817da4") + name[4:], (0x75, "no"),
            h("8b45088b4d0c890133c0"), (0xEB, "end"),                 # found: *result = hwnd, stop
            ("label", "no"), h("b801000000"), ("label", "end"), h("c9c20800")])
    jump(p, 0x411AD0, "558bec516aeb", cave, "second start")
    log.append("second start: shows the running game instead of crashing")


def name_spaces(p, log):
    """The restaurant and owner names may not hold any character of this list. Take the space out (it becomes a second '#')."""
    swap(p, 0x4ED66C, "222023253b2f5c", "222323253b2f5c", "name spaces")
    log.append("restaurant and owner name: spaces allowed")


def dish_lists(p, log):
    """Status panel lists. 841 (running low): the dishes are joined as ' ' + name; 523 (ordered): as name + ','. Use ', ' in
    both; the first loses its leading, the second its trailing separator."""
    h, sep = bytes.fromhex, BASE + p.alloc(b", \0")
    for at, old in ((0x45AB33, 0x4EE71C), (0x45ADDC, 0x4EE730), (0x45B37D, 0x4EE740)):
        swap(p, at, "68" + struct.pack("<I", old).hex(), "68" + struct.pack("<I", sep).hex(), "dish list separator")

    def low(va):                                                 # text = list + 2
        return back(va, h("8b45cc83c002"), 0x45B4EA)
    jump(p, 0x45B4E2, "8d4dcce8866cfaff", low, "low stock list")

    def ordered(va):                                             # cut two characters in place (the string is not shared)
        return back(va, asm(va, [h("8b85d0fbffff8b48f883f902"), (0x7C, "go"), h("83e9028948f8c6040800"), ("label", "go")]), 0x45B409)
    jump(p, 0x45B3FE, "8d8dd0fbffffe8676dfaff", ordered, "order list")
    log.append("status panel: dish names joined with ', '")


def opening_date(p, log):
    """The Opening window prints the number of the weekday (view+0x2F4) as the day of the month. Use the clock (CTime at
    view+0x2E8, GetDay 0x41B580), as the status panel does."""
    def cave(va):
        return back(va, asm(va, [bytes.fromhex("8d88e8020000"), ("call", 0x41B580), bytes.fromhex("8bc8")]), 0x43F324)
    jump(p, 0x43F31E, "8b88f4020000", cave, "opening date")
    log.append("Opening window: shows the real day of the month")


def import_filter(p, log):
    """File type in the window that opens a save of the first Bistro (Japanese text in .data)."""
    new = BASE + p.alloc(b"The Bistro Files (*.bis)|*.bis||\0")
    swap(p, 0x47E166, "682cef4e00", "68" + struct.pack("<I", new).hex(), "import filter")
    log.append("import of an earlier save: file type in English")


ALL = (no_cd, keep_case, outline_font, morning_check, floating_frame, panel_title, title_separator, empty_reservations,
       chart_legend, second_start, name_spaces, dish_lists,
       opening_date, import_filter)
