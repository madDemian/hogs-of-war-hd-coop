# Hogs of War HD Co-op

**[Русский](README.md)** · [Changelog](CHANGELOG.md)

Hogs of War (2000) in HD on Windows and on Apple silicon Macs, with a new mode: **two people over the network against the computer**.

![Before and after](docs/before-after.jpg)

The game is not included, you need your own copy. The HD picture is not made here: it is the mod [Hogs of War HD](https://github.com/nlylov/hogs-of-war-hd), and this project goes on top of it.

| What this project adds | Windows | Mac |
|---|---|---|
| Network battle of two people against two computer teams | yes | yes |
| Your own server for network games | yes, needs Python | yes, starts by itself |
| Runs on M1 and later through Wine | – | yes |
| Both Ctrl keys fire | yes | yes |
| The mortar sight no longer looks at the ground when the camera is moved away | yes | yes |
| Lighter grass and shadows for the Mac | – | yes |
| 4 GB of memory for the game instead of 2 | yes | yes |

## The game

Both versions fit: [GOG](https://www.gog.com/en/game/hogs_of_war) (tested with 2.0.0.6, about €1 on 30 December 2026) and [Steam](https://store.steampowered.com/app/389900/) (the same program file, not tested here).

## Install on Windows

Windows 10 or 11 (64-bit), a DirectX 11 graphics card, about 4.5 GB of disk space.

1. Install the game from GOG or Steam.
2. Get `HogsOfWarHD-Setup.exe` from the [HD mod 1.0](https://github.com/nlylov/hogs-of-war-hd/releases/tag/v1.0) and run it. It downloads 2.6 GB of pictures. It does not find a GOG copy by itself: choose the folder, usually `C:\GOG Games\Hogs of War`.
3. Close the game. Get `Hogs-Coop-Patch.exe` from [Releases](../../releases) of this project and run it.
4. Check the folder. On the page *Network* enter the server's address and your name, or leave them empty.

Windows may warn that the file has no paid signature: *More info*, *Run anyway*. You can also [build it yourself](#build).

**Update from 1.0 or 1.1:** run the new `Hogs-Coop-Patch.exe` on the same folder. Saves and settings stay.

**Undo:** in the game folder delete `warhogs_.exe` and `ddraw.dll`, then take `.before-coop` off the names `warhogs_.exe.before-coop` and `ddraw.dll.before-coop`. Do this before you remove or reinstall the HD mod too.

## Install on a Mac

Apple silicon (M1 or later), 9 GB while installing, about 5 GB afterwards. Tested on an M3 with 8 GB of memory and macOS 26. Intel Macs do not work.

1. Install Apple's command line tools if you do not have them: `xcode-select --install`
2. Get the game's files. For GOG, download the Windows installer and unpack it with [Homebrew](https://brew.sh)'s innoextract; the game is then in `~/Downloads/hogs/app`:
   ```bash
   brew install innoextract
   ```
   ```bash
   cd ~/Downloads && innoextract -d hogs setup_hogs_of_war_*.exe
   ```
   For Steam, copy `steamapps\common\HogsofWar` from a Windows computer.
3. Download this project (**Code**, **Download ZIP**), unpack it, and in its folder run:
   ```bash
   python3 mac/install.py ~/Downloads/hogs/app --name Player
   ```
4. Open `Hogs of War HD.app` in `~/Games/Hogs of War HD`. The first start takes longer.

The installer downloads the HD mod and [Mach9](https://github.com/athei/mach9) from their own pages and checks their SHA-256. Your copy of the game is only read. Options: `--russian`, `--server ADDRESS` (join another computer), `--full` (grass and shadows as in the mod, slower), `--to FOLDER`.

**Remove:** move `~/Games/Hogs of War HD` to the Trash. Your saves are inside, in `game`.

## Network games

One computer is the host and runs a small server, the other connects to it.

- **At home** you need only the host's address, such as `192.168.1.5`.
- **Over the internet** the simplest way is the free [Tailscale](https://tailscale.com/download) on both computers: use the host's address that begins with `100.`. No router settings are needed.
- **Server on a Mac:** starts and ends with the game.
- **Server on Windows:** install [Python](https://www.python.org/downloads/) 3.8 or later, run `py server/hogs-server.py` in the folder of this project, and keep the window open. Allow it in private networks if the firewall asks.
- **Address:** `hogs.ini` in the game folder, `[Network]`, `Server=`. The host has `127.0.0.1`, the other player the host's address. The Windows patch can write it for you.

Then in the game: the same difficulty at the bottom of both main menus, multiplayer, network, INTERNET. The host makes a game, the other joins it from the list. When both lamps are green the host presses Tab.

### Two against the computer

**Both** computers need the patch. When one player takes **Tommy's Trotters** and the other **Garlic Grunts**, you are allies against two computer teams. Any other nations give the usual battle against each other. The lobby shows only the two of you; the computer teams appear in the battle. They shoot at their best, and you can hurt your ally.

**Installed on a Mac on 30 December 2026 or earlier?** Close the game, download this project again and in its folder run `python3 mac/update.py` (add your folder if it is not the usual one). It stops crashes in battle caused by a mistake in the sound mixer of Mach9 0.4.0, repairs the mortar sight and sets both Ctrl keys to fire. No reinstall, saves stay.

## Controls in battle

| Key | Action |
|---|---|
| W A S D, arrows | walk and turn |
| mouse | turn and aim |
| left button or Ctrl | fire, hold for a longer throw |
| right button | look through the sight |
| wheel | camera nearer and farther |
| Q or press the wheel | weapons |
| Space | jump |
| E | get in and out of vehicles |
| R and F | gun up and down |

Ctrl fires since 1.1. On a Mac do not press Ctrl with the arrow keys: macOS switches desktops with them. Walk with W A S D.

## Problems

| Problem | What to do |
|---|---|
| Slow | choose 1080p in the main menu; on a Mac try `Picture=900` or `Picture=720` in `hogs.ini` |
| "Not the game with the HD mod 1.0" | install version 1.0 of the mod first; the patch does not fit other versions |
| The game is not in the list | the host starts first; check the address, Tailscale and the firewall |
| Thrown out of a battle | do not minimize the game in your turn: the server drops a player after 15 silent seconds |
| The sight of a mortar or rocket launcher looks at the ground | update to 1.2, or bring the camera back to its usual distance with the wheel |
| Crash | open an Issue with `hogs.log` and `hogsdraw.log`; look through them first, they can hold names and addresses |

## Tested and not tested

**Tested:** two copies of the game on a Mac agreed in every turn of the first six against the computer; victory and a second battle in a row; a usual network battle between a Mac and a Windows laptop; the Windows patch in Wine (install, repeat, update from 1.0 and 1.1, foreign version, empty folder); the Mac installer with a GOG copy, up to the loading of the game.

The Mac sound fix: a separate sound test made 4044 writes past the end of the buffer in 10 seconds before it and none after it. In the game: two campaign sessions of about 50 minutes without a crash, where it used to crash after 11 and 23 minutes. The sight: the mod's camera code, run by itself at 50, 125 and 200 %, no longer changes the tilt, and in a battle on a Mac the mortar sight looks the right way.

**Not tested:** version 1.2 on real Windows; a whole battle against the computer between two real computers, one of them with Windows; a Steam copy; the server on Windows; Russian through the Mac installer.

**Known:** a second network battle in a row sometimes broke off; restarting the host's game helps. The pigs are silent in network battles, as in the original.

## Build

macOS or Linux with `mingw-w64`, `makensis` and Python 3. The input is `warhogs_.exe` from a game with the HD mod 1.0 (SHA-256 `867c8344…`):
```bash
bash coop/make.sh "/path/to/game/warhogs_.exe"
```
This makes `dist/Hogs-Coop-Patch.exe` and `mac/patch.json`. `coop/` is the mode against the computer, `server/` the network server, `mac/` the Mac installer.

The game can run computer teams in a network battle, but its lobby never adds any. A new section `.coop` adds two of them, makes the two people allies, and lets the computer think by the count of ticks instead of the clock, so that both copies stay the same.

## Credits and licences

[Hogs of War HD](https://github.com/nlylov/hogs-of-war-hd), [Hogs of War fix](https://github.com/accidev/hogs-of-war-fix) by accidev (MIT), [HogsFix](https://github.com/Torisutan/HogsFix) by torisutan (MIT), [Russian translation](https://github.com/accidev/hogs-of-war-ru), [Mach9](https://github.com/athei/mach9), [ogg-winmm](https://github.com/ayuanx/ogg-winmm) (GPL-2.0). None of their files are here. The code of this repository is under the [MIT licence](LICENSE) and was written with the help of an AI assistant.

This is an unofficial fan project, not connected with the owners of Hogs of War, and it earns nothing. The game, its names, characters and pictures belong to their owners.
