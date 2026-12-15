# The Lost Hero

*An action game for the Amiga CD32 and the Amiga 1200 with CD-ROM drive.*

**[⬇ Download the game (CD32, about 680 MB)](https://github.com/soleil0815/cd32losthero/releases/latest/download/TheLostHero-1.0-CD32.zip)** · [all downloads](#downloads)

[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/soleil0815)

<p align="center"><img src="docs/box/TheLostHero-Box-front.png" width="420" alt="The Lost Hero box art"></p>

<p align="center">
  <img src="docs/screenshots/title.png" width="48%"> <img src="docs/screenshots/gameplay.png" width="48%">
  <img src="docs/screenshots/boss-scorpion.png" width="48%"> <img src="docs/screenshots/boss-colossus.png" width="48%">
  <img src="docs/screenshots/boss-leviathan.png" width="48%"> <img src="docs/screenshots/boss-heart.png" width="48%">
  <img src="docs/screenshots/boss-robot.png" width="48%">
</p>

## A small dream come true

Thirty years ago, a game like this was what we dreamed of when we sat in front of
our Amigas: a fast run-and-gun adventure with huge bosses, big explosions and
music that comes straight off the CD. **The Lost Hero** is that dream, made real at
last.

It is also a feasibility study. Can you still write a complete, polished game for
an exotic system like the Amiga today, in 68k assembler, with hardware sprites,
blitter objects and copper tricks, and do it together with an AI? It turns out you
can. It took a lot of patience, around 150 play-throughs and plenty of "that boss
is still leaving bits of himself on the screen". The result is not a quick tech demo
but a full game: twelve sections, seven bosses, a story, a soundtrack and a few
trashy dialogues in the credits, just like in the good old days.

Fans of the classics will recognise where the inspiration comes from. That is on
purpose: The Lost Hero is not a clone but a game of its own, a love letter to a
great era. Every game borrows ideas from the ones before it. That is how new
games are made.

## How it was made

To be completely open about it: I can't code. I made this game with AI, simply
because I felt like it and wanted to see what would come out of it. And I had a
lot of fun along the way, even on the days when something broke again.

The ideas, the game design, the testing and well over a hundred play-throughs are
mine. The code was written by Claude (Anthropic). The artwork and the music were
made with Google Gemini, from prompts we wrote for every single sprite, tile and
track. No ready-made asset packs were used. The outtakes after the credits show how
rough it all looked at the start.

It is not a perfect game, and it never claims to be. It is a proof of concept, made
for fun, and a reason to switch your Amiga on again. Download it, burn it, play it
through. It's free. Have fun!

If you enjoyed it and feel like it, you can [buy me a coffee](https://buymeacoffee.com/soleil0815).
The game stays free either way.

## The story

One night NEXUS awakes, and with it THE CONTROLLER. It fuses steel and flesh into
an army of machines, and the colony falls before the sun rises. One hero is left.

## Downloads

| File | What it is |
| --- | --- |
| [TheLostHero-1.0-CD32.zip](https://github.com/soleil0815/cd32losthero/releases/latest/download/TheLostHero-1.0-CD32.zip) | **The full game** (about 680 MB): CD image (ISO, CUE and audio tracks) to burn or to use in an emulator, with a short burning guide (`BURNING.txt`). |
| [TheLostHero-1.0-HD.zip](https://github.com/soleil0815/cd32losthero/releases/latest/download/TheLostHero-1.0-HD.zip) | Ready-installed hard disk version for the A1200: copy the folder to your hard disk and double-click the icon. **No music**, only sound effects and ambient sounds. |
| [TheLostHero-1.0-Soundtrack.zip](https://github.com/soleil0815/cd32losthero/releases/latest/download/TheLostHero-1.0-Soundtrack.zip) | The original soundtrack: 26 tracks as MP3 with cover art. |

Click a file name to download it. All files are also on the [release page](https://github.com/soleil0815/cd32losthero/releases/latest).

**Box art:** [front](docs/box/TheLostHero-Box-front.png), [back](docs/box/TheLostHero-Box-back.png), [complete box, flat](docs/box/TheLostHero-Box-flat.png) – print it and build your own box.

**Game manual:** [docs/TheLostHero-Manual.pdf](docs/TheLostHero-Manual.pdf) (English, 11 pages).

## Requirements

- **Amiga CD32**, or an **Amiga 1200 with CD-ROM drive** (68020 or better, 2 MB Chip RAM).
- Or an emulator such as FS-UAE or WinUAE in CD32 mode. You need your own Kickstart ROMs.
- **PAL (50 Hz).** The game is made for PAL. Set your emulator to PAL and, if you can,
  let it sync to a 50 Hz display; on a 60 Hz screen without that, scrolling can judder.
  An NTSC Amiga 1200 is switched to PAL by the game, so its display must show 50 Hz.
  An NTSC CD32 is not supported (not enough Chip RAM).
- **The music plays from the CD.** Without a CD you only get sound effects and ambient sounds.
- A1200 with CD-ROM drive: the CD audio comes out of the drive itself (front headphone
  socket or rear audio output), not out of the Amiga. Connect it to your speakers or
  a small mixer together with the Amiga's sound.

## Building from source

The game is built on Linux with `sh build.sh`. You need:

- Python 3 with NumPy and Pillow
- the vasm assembler (`vasmm68k_mot`, Motorola syntax), copied to `tools/vasmm68k_mot`
- amitools (`xdftool`) and espeak-ng

The finished game ends up in `build/`. To build the CD image, the script
`tools/cd32/mkcd.sh` needs the soundtrack files and, for a CD that boots on a real CD32,
the CD32 trademark file, which is not included here.

## Licence

- Source code: **GNU GPL v3.0** (`LICENSE`).
- Graphics, music, sound, story, texts, manual and cover art: **CC BY-NC-SA 4.0**
  (`LICENSE-ASSETS.md`).
- Kickstart ROMs and the CD32 trademark file are **not** part of this repository.

(C) 2026 soleil0815
