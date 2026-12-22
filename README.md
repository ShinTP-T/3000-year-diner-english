<p align="center">
  <img src="docs/media/banner.png" alt="3,000-Year Diner - English Edition" width="100%">
</p>

# 3,000-Year Diner

<p align="center">
  <a href="../../releases/latest"><b>Download the English Edition 1.0.0</b></a> &nbsp;&middot;&nbsp;
  Windows 11 (Windows 10 is expected to work but has not been tested) &nbsp;&middot;&nbsp;
  English &nbsp;&middot;&nbsp;
  <a href="LICENSE.md">Licence: MIT and CC BY 4.0</a>
</p>

<p align="center">
  <a href="#about">About</a> &nbsp;&middot;&nbsp;
  <a href="#installation">Installation</a> &nbsp;&middot;&nbsp;
  <a href="#screenshots">Screenshots</a> &nbsp;&middot;&nbsp;
  <a href="#features">Features</a> &nbsp;&middot;&nbsp;
  <a href="manual/manual.md">Player's Manual</a> &nbsp;&middot;&nbsp;
  <a href="#technical-overview">Technical overview</a> &nbsp;&middot;&nbsp;
  <a href="#faq">FAQ</a>
</p>

<p align="center">
  <b>First time playing?</b> The <a href="manual/manual.md#1-quick-start">quick start</a> in the manual describes the
  first restaurant step by step.
</p>

<br>

## About

***3,000-Year Diner*** (2000; *Sanzennen Shokudou* in Japan) is a restaurant simulation by PSD, the developer of [*The
Bistro*](https://github.com/ShinTP-T/the-bistro-english). The player opens a restaurant in one of the great ages of
Japanese history, builds and furnishes it, employs waiters and cooks, and serves the dishes of the period, from acorn
dumplings in the Jomon era to Western cuisine in the Taisho era. The aim is to earn five stars in each of the five eras.
A cookbook describes the history of each dish, and famous people of the past call as guests.

No earlier English translation is known. This project translates the Taiwanese edition, published by Waei International, in
full and adapts it to run correctly on current versions of Windows. It is built from a copy of the game that the player
owns.

> [!IMPORTANT]
> A copy of the Taiwanese edition is required: the disc, a disc image or an installed copy. Nothing from the game is
> included in the download; the installer builds the English edition on the player's PC from that copy. This is an
> unofficial fan project, not affiliated with or endorsed by PSD or Waei.

> [!NOTE]
> The descriptions of dishes and historical people are translated as they appear in the game. They are part of a
> light-hearted game and are not a reliable source on history.

## Installation

| Step | Procedure |
|---|---|
| **1. Download** | Download `3000-Year-Diner-English-Setup-1.0.0.exe` from [the latest release](../../releases/latest). |
| **2. Run the installer** | The installer is not digitally signed. If Windows shows the message "Windows protected your PC", choose **More info** > **Run anyway**. PCs with Smart App Control switched on do not run unsigned programs; see [Troubleshooting](docs/guide/troubleshooting.md#smart-app-control). |
| **3. Select the copy of the game** | The installer searches for a copy of the game. If none is found, choose **File...** for a disc image (`.iso`, `.img`, `.bin` or `.mdf`), or **Folder...** for the disc or an installed copy. Archives such as `.rar` or `.zip` must be extracted beforehand. Every file is verified, and the copy is never changed. |
| **4. Install** | Choose **Next**, then **Install**. The game is afterwards started from the Start menu or the desktop shortcut with **3,000-Year Diner (English)**; the manual is listed beside it as **3,000-Year Diner Manual**. |

Every supported form of the game, each page of the installer, updating and uninstalling are described in
[Installing](docs/guide/installing.md).

## System requirements

| | |
|---|---|
| **Windows** | Windows 11: tested. Windows 10 is expected to work but has not been tested. |
| **Game** | *3,000-Year Diner* for Windows, Taiwanese edition (Waei International, 2000): the disc, a disc image or an installed copy. The Japanese edition cannot be used. |
| **Disk space** | About 470 MB during installation, 330 MB afterwards |
| **Language settings** | No Chinese or Japanese language settings are required. |

## Screenshots

<!-- shots -->

<p align="center">
  <img src="docs/media/street.png" alt="A restaurant in Edo" width="100%">
  <br><sub>A restaurant in Edo</sub>
</p>

<table>
<tr>
<td width="50%" align="center"><img src="docs/media/jomon.png" alt="Jomon era: a new restaurant at night" width="100%"><br><sub>Jomon era: a new restaurant at night</sub></td>
<td width="50%" align="center"><img src="docs/media/heian.png" alt="Heian era: a restaurant by the water at night" width="100%"><br><sub>Heian era: a restaurant by the water at night</sub></td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/media/sengoku.png" alt="Sengoku era: a restaurant in a military camp" width="100%"><br><sub>Sengoku era: a restaurant in a military camp</sub></td>
<td width="50%" align="center"><img src="docs/media/taisho.png" alt="Taisho era: a restaurant opposite a theatre" width="100%"><br><sub>Taisho era: a restaurant opposite a theatre</sub></td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/media/era.png" alt="Choose an Era" width="100%"><br><sub>Choose an Era</sub></td>
<td width="50%" align="center"><img src="docs/media/seating.png" alt="Seating Layout" width="100%"><br><sub>Seating Layout</sub></td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/media/closing.png" alt="The Closing window" width="100%"><br><sub>The Closing window</sub></td>
<td width="50%" align="center"><img src="docs/media/advertising.png" alt="Advertising" width="100%"><br><sub>Advertising</sub></td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/media/furnishings.png" alt="Tables and decorations" width="100%"><br><sub>Tables and decorations</sub></td>
<td width="50%" align="center"><img src="docs/media/equipment.png" alt="Equipment and sage arts" width="100%"><br><sub>Equipment and sage arts</sub></td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/media/dish.png" alt="Dish Settings" width="100%"><br><sub>Dish Settings</sub></td>
<td width="50%" align="center"><img src="docs/media/staff.png" alt="A waiter's profile" width="100%"><br><sub>A waiter's profile</sub></td>
</tr>
</table>

<!-- /shots -->

## Features

<table>
<tr>
<td width="50%" valign="top">

### Translation
More than 2,400 texts are translated, including every menu, dish, event, staff profile and biography. The title screen, the
map, magazine covers and event pictures have been redrawn in English. Amounts are shown in yen, for example ¥1,000.

### Interface
All 53 windows have been laid out again for English text and use a current system font.

### Installer
The installer reads disc images directly, verifies every file and requires no administrator rights. Uninstalling the
game keeps the saved games.

</td>
<td width="50%" valign="top">

### Compatibility with current versions of Windows
The game runs in full screen or in a resizable window, with smoother movement than the original. The disc is not required
after installation.

### Player's manual
An illustrated manual, written from the game's own data, contains a quick start, a description of each screen,
troubleshooting and complete data tables.

### Movies
The narration of the opening movie, the biographies in **Lives of the Great** and the lettering of two further movies are in
English.

</td>
</tr>
</table>

## Playing the game

The following points are described in full in the [Settings and saved games](docs/guide/settings.md) page and in the
[Player's Manual](manual/manual.md), which is also installed with the game.

- **Display.** The game opens in full screen on first start and thereafter in the mode last used. **Alt+Enter** or
  **F11** switches between full screen and a window; **Esc** also leaves full screen.
- **Sound.** Music plays while the restaurant is open. The game is silent while another program is in use. **BGM** and
  **Sound Effects** can be switched on and off in the **Options** menu.
- **Speed.** **Options > Game Speed > Fast** shortens a day.
- **Sample restaurants.** The **Samples** menu contains five finished restaurants, one each for the Jomon, Heian, Sengoku, Edo
  and Taisho eras.
- **A first restaurant.** Four parts must be built (outer wall, entrance, interior wall and floor). A kitchen, a register, a
  restroom and at least one table are then dragged onto the plan.
- **Settings.** Prices, staff and the menu can be changed only while the restaurant is closed, for example from the **Closing**
  window.
- **Saved games.** On closing, the game offers to save over the open restaurant. **File > Save As** keeps a separate copy.

## Known limitations in 1.0

- The game draws a picture of 640x480 pixels. In full screen or in a larger window the picture is enlarged, with black bars at
  the sides on wide screens. It is sharpest at whole-number sizes such as 1280x960.
- Signs in the scenery, such as shop curtains, banners and the theatre in the Taisho era, keep their original lettering.
- The bonus for the fourth star is announced as ¥4,000,000, but ¥400,000 is added to the funds, as in the original game.
- The songs and one movie about the making of the game are in the original language.
- The path of the installation folder is limited to 150 characters. If the Windows user name contains characters that the
  game cannot read, the installer requests another folder, such as `C:\Games\3000-Year Diner English`.
- Windows 10 has not been tested.

Solutions to common problems are in [Troubleshooting](docs/guide/troubleshooting.md).

## Technical overview

```mermaid
flowchart LR
    A["Copy of the game<br><sub>disc image or folder</sub>"] --> B["Verification<br><sub>SHA-256 of every file</sub>"]
    B --> C["Patching<br><sub>English text, pictures,<br>fonts and dialogs</sub>"]
    C --> D["Movies<br><sub>English lettering</sub>"]
    D --> E["Installation<br><sub>per user, no administrator rights</sub>"]
```

The release contains patches and no game files. The build converts the English text and pictures into binary differences
against the original files, and the installer applies them to the player's copy. The release build includes a check that no
sequence of 32 or more bytes of original data is present in the patches.

<details>
<summary><b>Changes made by the patches</b></summary>
<br>

| Area | Change |
|---|---|
| Text | The Big5 scripts and UTF-16 resources are replaced with English, and the dialogs are laid out again to fit. |
| Currency | Amounts are shown with ¥ and thousands separators under any Windows language setting; some input fields show the plain number. The amounts are unchanged. |
| Window | Windows draws the title bar. The window can be resized and maximized, and a borderless full screen is available. |
| Status panel | The panel has no close button, because closing it removed it for the rest of the session. |
| Disc check | The checks for the disc are satisfied without it, as all data is on the hard disk. |
| Sample restaurants | The five saved restaurants are translated. |
| Corrections | Starting the game twice, or opening without a kitchen, register or restroom, no longer causes a crash, restaurant names may contain spaces, and the **Opening** window shows the correct day of the month. |
| Pictures | The title screen, the map and scrolls of the eras, the magazine covers, the Open and Closed signs and the event pictures are redrawn. |
| Movies | The lettering in four movies is replaced with English during installation. |

</details>

<details>
<summary><b>Building from source</b></summary>
<br>

The source of the installer, the build and the text, picture and movie tools is in `installer/` and `tools/`. The tools require
Python 3.12 with `pefile`, `numpy`, `Pillow` and `capstone`, and the .NET Framework C# compiler included in Windows. A verified game folder is
prepared from a copy of the game as follows:

```powershell
python -I tools/game/prepare.py <output folder> <disc image or folder>
```

A full release build (`tools/game/build.py`, `tools/game/release.py`) also requires the translation files, which are not published in
this repository.

| Folder | Contents |
|---|---|
| `translation/` | The lettering of the movies |
| `tools/` | The build, the currency patch, the picture and movie tools and the release script |
| `installer/` | The installer and uninstaller (C#), including the disc image reader and the movie tools |
| `manual/` | The player's manual |
| `manifests/` | The checksums used to verify a copy of the game |

No Chinese or Japanese source text is stored in this repository.

</details>

## Feedback

Feedback, suggestions and bug reports are welcome and are taken into account in planning updates. They are made as issues on this
repository, using the [bug report form](../../issues/new/choose). A report should state the version, the era, the steps that lead
to the problem and, where it helps, a screenshot; the details are given in
[Reporting a problem](docs/guide/troubleshooting.md#reporting-a-problem).

Game files and disc images must not be attached or linked.

## Documentation

<table>
<tr>
<td width="50%" valign="top">

### [Installation and Setup Guide](docs/guide/README.md)
- [Installing](docs/guide/installing.md): supported copies of the game, updating and uninstalling
- [Settings and saved games](docs/guide/settings.md)
- [Troubleshooting and reporting a problem](docs/guide/troubleshooting.md)

### [Changelog](CHANGELOG.md)
The contents of each release.

</td>
<td width="50%" valign="top">

### [Player's Manual](manual/manual.md)
A guide to playing the game. It covers opening a first restaurant, building and furnishing, staff, dishes, guests, events,
the magazine ranking and money, with complete data tables for the eras, waiters, cooks and dishes.

### Development
- [Research notes](docs/research.md): the methods used to translate the text and to adapt the game
- [Building from source](#technical-overview)

</td>
</tr>
</table>

## FAQ

<details>
<summary><b>Obtaining the game</b></summary>
<br>

The project cannot assist in obtaining the game, and does not host or link to game files.
</details>

<details>
<summary><b>The Japanese edition</b></summary>
<br>

The Japanese edition cannot be used. The patches are made for the files of the Taiwanese edition, and the installer refuses
any other version.
</details>

<details>
<summary><b>An installed original version</b></summary>
<br>

An installed copy of the original game can serve as the source and is left unchanged. The two versions use separate settings and
can be installed side by side.
</details>

<details>
<summary><b>Text not translated</b></summary>
<br>

All text in the game is in English, except for signs in the scenery. The songs and one movie about the making of the
game are those of the original game.
</details>

<details>
<summary><b>Safety and Windows warnings</b></summary>
<br>

The installer is not digitally signed, so Windows and web browsers may warn about it, as they do for any unsigned download.
It does not use the network. To verify the download, compare the file's SHA-256 with the value in `SHA256SUMS` on the
release page (`Get-FileHash .\3000-Year-Diner-English-Setup-1.0.0.exe` in PowerShell). **Smart App Control** blocks unsigned
installers and cannot make an exception for a single program.
</details>

<details>
<summary><b>Moving the game to another folder</b></summary>
<br>

The game must remain in the folder in which it was installed. If the folder is moved, the installer must be run again.
</details>

<details>
<summary><b>Uninstalling the game</b></summary>
<br>

In **Windows Settings > Apps > Installed apps**, select **3,000-Year Diner - English Edition** and choose
**Uninstall**. The installed files, the shortcuts and the game's settings are removed. Saved games and other files created
by the player are kept.
</details>

## Credits

JWS led the project, made the translation decisions and play-tested the game. The translation, tools and reverse engineering
were carried out with an AI assistant (Anthropic's Claude, in Claude Code), under the direction and review of JWS. Full credits are in [CREDITS.md](CREDITS.md).

English editions of five related games are also available:
[*The Bistro*](https://github.com/ShinTP-T/the-bistro-english),
[*The Bistro: Masters of Food & Wine*](https://github.com/ShinTP-T/the-bistro-ps1-english) (PlayStation),
[*The Bistro: Challenge Taiwan*](https://github.com/ShinTP-T/challenge-taiwan-english),
[*The Bistro 2*](https://github.com/ShinTP-T/the-bistro-2-english) and
[*Only You: Hostess Club King*](https://github.com/ShinTP-T/only-you-english).

## Licence

The game (its program, text, pictures, music and movies) belongs to its owners: *3,000-Year Diner* © 1999-2000 PSD (PRIME
System Development); Taiwanese edition by Waei International Digital Entertainment. It is not covered by this project's licence.
The screenshots show the game and are included only to illustrate the project. Information for rights holders is in
[docs/rights.md](docs/rights.md).

The project's code is under the MIT licence, and its English text and documents under CC BY 4.0. The full text is in
[LICENSE.md](LICENSE.md). This is a non-commercial fan project.
