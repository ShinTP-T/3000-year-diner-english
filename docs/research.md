# Research notes

These notes describe how the game was examined, translated and adapted. Addresses refer to `3000nen.exe` version 1.0.0.0 of
the Taiwanese edition.

## Background

*3,000-Year Diner* is a restaurant simulation by PSD (PRIME System Development). This project uses the Taiwanese edition
published by Waei International, whose program was linked on 22 May 2000. The Japanese edition was examined only as a reference
for the meaning of the text. The program is written in Visual C++ 6.0 with MFC and shares its engine with *The Bistro 2* and
*Only You* by the same developer. The programs were compiled separately, however, so patches do not carry over: each location
was found again through its strings, Windows functions, message tables and code patterns.

The disc stores its files in InstallShield 6 cabinets. A reader for this format was written in Python
(`tools/extract/is6cab.py`) and in C# for the installer (`installer/Is6Cab.cs`). The English edition uses 3,626 of the files.

## Text

| Place | Encoding | Contents |
|---|---|---|
| Script files | Big5 | Events, dishes, staff profiles, eras and items |
| Program resources | UTF-16 | Dialogs, menus and messages |
| Program data | Big5 | A small number of fixed strings and lists |
| Sample restaurants | Big5 | Text copied into the saved games |

Each text is identified by its location and a short hash of the source string. The translation files hold the identifier, the
hash and the English, and no Chinese or Japanese source text; they are not published in this repository. The build replaces
more than 2,400 texts and stops if a text is missing or longer than its field.

The script reader (0x41EBC0) converts every line to lower case before it searches for keywords. This has no effect on Chinese
but would remove the capitals from English; the patched reader leaves quoted text unchanged.

Amounts are shown with the yen sign. The program is not a Unicode program, and the sign is not available in every Windows
code page. The English text therefore carries a marker byte, which is replaced with the yen sign at the moment the text
reaches a window. The result is independent of the language settings of Windows.

## Pictures and movies

Lettering in pictures is redrawn at build time from recipes, which contain only text, positions, fonts and colours. The
original lettering is filled from the surrounding pixels, and the English lettering is drawn over it in the picture's own
palette.

The movies use the Cinepak format, which Windows 11 still plays. The installer decodes the movies that contain lettering,
replaces the lettering with English and stores them again. The edit file holds only the project's own lettering and
coordinates; the background behind the old lettering is computed from the player's own copy during installation.

## Compatibility with current versions of Windows

| Area | Change |
|---|---|
| Disc check | The check for the disc (0x40DE20) is satisfied, because all data is installed on the hard disk. |
| Display | The 640x480 picture is enlarged in a resizable window or a borderless full screen, and mouse positions are converted accordingly. |
| Timing | The frame limiter uses a timer with a resolution of one millisecond, so that frames are evenly spaced. |
| Second start | The original program treats data belonging to other programs' windows as its own when it is started twice, which causes a crash. The patched program compares the window's class and title. |
| Status panel | The close button is removed, because a closed panel could not be opened again in the same session. |
| Opening window | The original prints the number of the weekday as the day of the month (0x43F31E). The patched program uses the game's clock. |

## Installer

The release contains patches in the form of instructions: ranges to be copied from the player's own files, and the project's
own bytes. A check in the release build searches every literal piece for matches with the original files; none reaches 32
bytes. The installer verifies each original file before and each English file after patching.

## Known limitations in 1.0

- Signs in the scenery, such as shop curtains and banners, keep their original lettering.
- The bonus for the fourth star is announced as ¥4,000,000, but ¥400,000 is added, as in the original game.
- The songs and one movie about the making of the game are unchanged.
