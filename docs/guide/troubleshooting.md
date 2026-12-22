# Troubleshooting

[Guide home](README.md) · [Installing](installing.md) · [Settings and saved games](settings.md) · **Troubleshooting** ·
[Player's Manual](../../manual/manual.md)

---

This page lists known problems by area, each with its cause and remedy. Problems within the game, such as a restaurant that cannot
open, are covered in the [Player's Manual](../../manual/manual.md#problems). A problem that is not listed, or that persists
after the remedy, should be [reported](#reporting-a-problem).

## Contents

[Installing](#installing) · [Starting the game](#starting-the-game) · [Display](#display) ·
[Sound and movies](#sound-and-movies) · [Reporting a problem](#reporting-a-problem) · [Privacy](#privacy)

## Installing

### Download held back by the browser
Web browsers may warn about an unsigned file that is rarely downloaded. The file can be kept from the list of downloads: in
Microsoft Edge, for example, the menu (**...**) beside the download contains **Keep**.

### Windows SmartScreen warning
Windows shows the warning "Windows protected your PC" because the installer is not digitally signed. Choose **More info**,
then **Run anyway**.

### Smart App Control
Smart App Control blocks programs without a digital signature and offers no exception for a single program. The setting is
in **Windows Security > App & browser control > Smart App Control settings**. Microsoft's documentation should be consulted
before it is changed, because switching it on again may require a reset of Windows.

### Installer flagged by an antivirus program
Unsigned installers are occasionally reported by mistake. Compare the SHA-256 of the file with the value in `SHA256SUMS` on the
release page:

```powershell
Get-FileHash .\3000-Year-Diner-English-Setup-1.0.0.exe
```

If the values differ, the file must not be run and should be downloaded again from the release page. If they are equal, the
file is the one published by this project, and the false positive can be reported to the maker of the antivirus program. The
antivirus program should not be switched off.

### Copy of the game not accepted
| Message | Cause and remedy |
|---|---|
| "... is an archive" | The `.zip`, `.rar` or `.7z` file must be extracted first. |
| "The English edition appears to be installed in this folder" | The original copy of the game must be selected, not the English Edition. |
| "The following could not be read" | The disc or the image is damaged, or the download is incomplete. |
| "No copy of the game was found automatically" | Choose **File...** for a disc image or **Folder...** for the disc or an installed copy. |
| "3,000-Year Diner was not found in ..." | Another folder or image was selected. The folder or image that contains the game must be chosen. |
| "... is not a disc image Setup can read" | The image is damaged or in another format. |
| "This copy cannot be used", with files missing or changed | The copy is incomplete, modified or another edition. See [Identifying the edition](installing.md#identifying-the-edition). |

### Installation folder not accepted
The folder must be on a local drive, must be empty or contain the English Edition, and must lie outside the original copy of the
game. The path is limited to 150 characters. If the Windows user name contains characters that the game cannot read, a folder
such as `C:\Games\3000-Year Diner English` should be selected.

### Game in use
The message "The game in ... is in use" appears if the English Edition is running during an update. The game must be closed; then
choose **Back** and install again.

## Starting the game

### Missing pictures or errors after moving the folder
The game finds its files through settings stored in Windows. After the folder has been moved, run the installer again.

### Game already running
Starting the game a second time brings the window of the running game to the front.

## Display

### Black bars
The picture keeps its original proportions of 4:3. Bars at the sides are therefore normal on wide screens.

### Blurred picture
At sizes that are not a whole-number multiple of 640x480 the picture is smoothed. A window of 1280x960 pixels shows it sharply.

## Sound and movies

### Missing sound
1. Music begins when the restaurant opens for the day; the windows before opening time are silent.
2. The game is silent while another program is in use. Selecting the game's window restores the sound.
3. **BGM** and **Sound Effects** must be ticked in the **Options** menu.
4. The volume of the game in the Windows volume mixer should be checked.

### Movies that do not play
The movies use the Cinepak format, which Windows 11 plays without additional software. If the installer reported that a movie
could not be converted, that movie keeps its original lettering; running the installer again repeats the conversion. **Esc** skips
a movie.

## Reporting a problem

Problems are reported with the [bug report form](../../../../issues/new/choose). A report should contain:

- the version of the English Edition and of Windows, and the display scaling;
- the era and whether the restaurant is new or a sample;
- the steps that lead to the problem and the text of any message;
- a screenshot and, where possible, the saved game (`.bi3`) in a `.zip` file.

Screenshots and saved games should be checked for personal information before they are attached. Game files and disc images must
not be attached or linked.

## Privacy

The installer and the English Edition do not use the network and collect no data.
