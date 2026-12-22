"""Everything that names this game or edition, in one place. The build tools import it, and installer/build_setup.py
writes Setup's constants (class App, the assembly texts and the Windows manifest) from it.
(Not called profile.py: Python has a standard module of that name.)
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# names; everything else follows from TITLE and REPO
TITLE = "3,000-Year Diner"
SHORT = "3,000-Year Diner"
PRODUCT = TITLE + " - English Edition"
VERSION = "1.0.0"
REPO = "3000-year-diner-english"
FOLDER = "3000-Year Diner English"               # default install folder; no colon or comma in folder names
SLUG = "Diner3000English"                        # uninstall key, temporary files, manifest name
YEAR = "2000"
GENRE = "a restaurant simulation"                # Setup's first page: "<TITLE>, <GENRE> by PSD (<YEAR>)"
SETUP_NAME = "3000-Year-Diner-English-Setup"     # + -<version>.exe
MANUAL_MD = "manual/manual.md"
TITLE_ZH = ""                                    # the game's own title (escaped), the only Chinese allowed ...
TITLE_IN = ("README.md", "docs/guide/installing.md")   # ... and only in these pages

# the original game (Taiwanese release, 2000)
EXE = "3000nen.exe"
EXE_SIZE = 1101824
EXE_SHA256 = "6b6e0ec44e068c54d87ede49176062d875a273e47db8c402c1767a7bbe9124b7"
MANIFEST = ROOT / "manifests" / "original.csv"
SAVE_EXT = ".bi3"
ENCODING = "big5"
# sample saves with Chinese names, told apart by size: size -> English name
SAMPLES = {32119: 'sample/Jomon.bi3', 27294: 'sample/Heian.bi3', 48978: 'sample/Edo.bi3', 33272: 'sample/Sengoku.bi3', 44337: 'sample/Taisho.bi3'}
# on the disc but not part of the game (screen saver installers, wallpaper)
EXTRAS = {"setup.exe", "a-setup.exe", "wallpaper.zip"}
TEXT_DIR = ROOT / "translation"

# the English edition
PATCH_FORMAT = "3000-year-diner-english-patch/1"
APP_NAME = TITLE                                 # string 57344 of the English EXE: the game's name and registry key
PSD_KEY = r"Software\PSD"
GAME_KEY = PSD_KEY + "\\" + APP_NAME             # must differ from the original's key and from every other PSD game
UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall" + "\\" + SLUG
SHORTCUT = SHORT + " (English).lnk"
MANUAL_SHORTCUT = SHORT + " Manual.lnk"
MANUAL = "Manual.html"
CURRENCY = "\u00a5"
CURRENCY_BYTE = 0x7F                             # stands for the yen sign in the game's ANSI text, as in Bistro 2
INSTALLED_MB = 330
MAX_TARGET = 150                                 # the 2000 ANSI game builds longer paths from the install folder

# Registry values the game needs, as its own installer writes them (read from SETUP.INX).
# Setup reads them from here.
REG_VERIFIED = True
REG_FOLDERS = [                                  # name, folder below the install folder (%s = the location)
    ("BGM", r"sounds\BGM"), ("CLEAN", "clean"), ("COOK", r"person\%s\cook"), ("ENTRANCE", r"item\%s\entrance"),
    ("EQUITEM", r"item\%s\equitem"), ("EVENT", r"event\%s"), ("FLOOR", r"item\%s\floor"), ("MOVIE", "movie"),
    ("ORNER", r"person\orner"), ("SAMPLE", "sample"), ("SE", r"sounds\se"), ("SPOT", "spot"),
    ("TABLEITEM", r"item\%s\TabItem"), ("UNIFORM", "uniform"), ("VISITOR", r"person\%s\visitor"),
    ("WAITER", r"person\%s\waiter"), ("WALL1", r"item\%s\wall1"), ("WALL2", r"item\%s\wall2"), ("MENU", r"menu\%s")]
REG_IMAGE = ["image", "world"]                   # value IMAGE: these folders, joined with ;
REG_DATE = 7
REG_TIMES = ["070000 112959 30", "113000 135959 180", "140000 182959 40", "183000 215959 120", "220000 235959 10",
             "000000 065959 1"]
REG_OPTIONS = {"BGM": 1, "SE": 1, "Volume": 0, "Speed": 3}   # BGM and SE are always 1 in a new installation
REG_DISPLAY = 2                                  # our display patch: 0 window, 1 maximized, 2 full screen

# movies in which Setup replaces the lettering: path -> frames. All five movies are Cinepak, which Windows still plays;
# makiyo.avi is installed as it is.
MOVIES = {"MOVIE/open.avi": 1080, "MOVIE/about2.AVI": 1731, "MOVIE/GREAT.AVI": 500, "MOVIE/about.AVI": 599}


def load_manifest():
    """[[path, size, sha256], ...]"""
    with open(MANIFEST, encoding="ascii") as fh:
        return [[r["path"], int(r["size"]), r["sha256"]] for r in csv.DictReader(fh)]


def setup_constants():
    """C# source: assembly texts and class App."""
    q = lambda s: '@"' + s.replace('"', '""') + '"'  # noqa: E731
    # room for the original files and one movie twice; the English movies are smaller (INSTALLED_MB is measured)
    need = -(-sum(r[1] for r in load_manifest()) // 10_000_000) * 10     # MB, rounded up
    strings = {
        "Title": PRODUCT + " Setup", "Product": PRODUCT, "Name": TITLE, "ShortName": SHORT, "Version": VERSION,
        "DefaultFolderName": FOLDER, "SuggestedTarget": "C:\\Games\\" + FOLDER, "GameExe": EXE,
        "GameExeSha": EXE_SHA256, "UninstallExe": "Uninstall.exe", "RecordFile": "Uninstall.dat",
        "Manual": MANUAL, "RecordHeader": PRODUCT + " install record v1", "UninstallKey": UNINSTALL_KEY,
        "PsdKey": PSD_KEY, "GameKey": GAME_KEY, "ShortcutName": SHORTCUT, "ManualShortcutName": MANUAL_SHORTCUT,
        "Year": YEAR, "Genre": GENRE, "ImageFolders": ";".join(REG_IMAGE),
        "Publisher": SHORT + " English fan translation", "TempName": SLUG, "PatchFormat": PATCH_FORMAT, "SaveExt": SAVE_EXT,
    }
    if not REG_VERIFIED:
        raise SystemExit("game.py: the REG_* values are not verified for this game yet")
    numbers = {"MaxTargetLength": MAX_TARGET, "GameExeSize": EXE_SIZE, "GameMB": INSTALLED_MB, "NeedMB": need + 100,
               "MinImageSize": 20_000_000}
    out = ["// Generated by installer/build_setup.py from tools/game/game.py.", "using System.Reflection;",
           f"[assembly: AssemblyTitle({q(strings['Title'])})]", f"[assembly: AssemblyProduct({q(PRODUCT)})]",
           f"[assembly: AssemblyDescription({q('Installs the unofficial English translation of ' + TITLE)})]",
           f"[assembly: AssemblyCompany({q(strings['Publisher'])})]",
           '[assembly: AssemblyCopyright("Fan translation; game (c) PSD")]',
           f'[assembly: AssemblyVersion("{VERSION}.0")]', f'[assembly: AssemblyFileVersion("{VERSION}.0")]',
           "namespace EnglishSetup", "{", "    public static partial class App", "    {"]
    out += [f"        public const string {k} = {q(v)};" for k, v in strings.items()]
    out += [f"        public const int {k} = {v};" for k, v in numbers.items()]
    flat = [x for pair in REG_FOLDERS for x in pair]
    out += ["        public static readonly string[] Folders = { " + ", ".join(q(x) for x in flat) + " };",
            "        public static readonly string[] Times = { " + ", ".join(q(x) for x in REG_TIMES) + " };",
            f"        public const int Date = {REG_DATE}, Volume = {REG_OPTIONS['Volume']}, Speed = {REG_OPTIONS['Speed']}, "
            f"Display = {REG_DISPLAY};"]
    out += ["        public static readonly MovieInfo[] Movies =", "        {"]
    out += [f"            new MovieInfo {{ Path = {q(p)}, Frames = {n} }}," for p, n in MOVIES.items()]
    out += ["        };", "    }", "}", ""]
    return "\n".join(out)
