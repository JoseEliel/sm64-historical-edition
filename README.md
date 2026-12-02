# Super Mario 64: Historical Edition

**Historical Edition** is a classroom fork of [sm64ex](https://github.com/sm64pc/sm64ex) that turns *Super Mario 64* into a playable session about movement, cameras and the transition to 3D games.

The lesson takes place inside the game. Eighteen short pages appear over live scenes, then give way to shared play, controller passing and discussion. The full session is designed for two 45-minute blocks, with most of that time spent playing and observing rather than reading.

> This is a teaching modification built from the released game and community research. It is not a recovered Nintendo prototype, and its experimental controls are modern classroom additions.

## The session

The nine chapters move through several historical questions:

- What solutions existed before *Mario 64*?
- Why could tank controls make sense in an early 3D world?
- How did Mario's movement become expressive and readable?
- What changes when one person controls Mario and another controls Lakitu?
- What can a development test space teach us without a conventional objective?
- How do shadows, terrain and camera position help us judge a jump?
- What did later two-stick controls add, and what new coordination did they demand?

The playable activities include:

- the castle grounds with tank controls and then Mario's standard controls;
- a two-person camera challenge on the Princess's Secret Slide;
- the recovered Athletic test map, presented with careful provenance;
- a narrow Bowser-stage landing with Mario's shadow shown and hidden;
- an uninterrupted group attempt to climb Bob-omb Battlefield; and
- a final modern two-stick variation in the castle grounds and interior.

The [presenter guide](session/Presenter%20Guide.html) contains the timing, speaking prompts, observation cues and source links. The [Athletic map notes](levels/athletic/README.md) explain exactly what was recovered, what was adapted and what should not be claimed about it.

## Controls

| Action | Controller | Default keyboard |
| --- | --- | --- |
| Previous / next page | D-pad or C left/right | Left/right arrows |
| Previous / next chapter | D-pad or C up/down | Up/down arrows |
| Play the scene | A | L |
| Return to the same page | L + R + Start | Both Shift keys + Space |
| Restart a prepared activity | L + B | Left Shift + comma in the Lakitu activity |

Two controllers may remain connected. Outside the shared camera activity, either controller can play Mario or navigate the lesson. On the Lakitu pages, controller 1 plays Mario while controller 2—or the keyboard arrows—operates the camera.

## Build

### Game data

Provide your own US copy of the game as `baserom.us.z64` in the repository root. The ROM is not included, is ignored by Git and must not be committed or redistributed.

The first build extracts the required game data, downloads and verifies the pinned Athletic assets, and renders the lesson pages locally. Generated assets and finished builds also stay outside Git.

### macOS

Install the build tools with [Homebrew](https://brew.sh/):

```sh
brew install gcc make glew sdl2-compat sdl3 dylibbundler pkg-config
python3 -m pip install Pillow
```

Then run:

```sh
./scripts/build_historical_edition.sh
```

The packaged application appears at:

```text
dist/Super Mario 64 Historical Edition.app
```

The bundle includes its SDL and graphics libraries and is signed locally for direct launch in Finder.

### Linux

On Debian or Ubuntu, install the usual sm64ex dependencies plus Pillow:

```sh
sudo apt install build-essential bsdextrautils git python3 python3-pil libglew-dev libsdl2-dev
```

Build the lesson and game:

```sh
python3 scripts/import_athletic_assets.py
python3 extract_assets.py us
python3 scripts/render_historical_slides.py
make BETTERCAMERA=1 TEXTURE_FIX=1 EXT_OPTIONS_MENU=1 -j"$(nproc)"
```

Run `build/us_pc/sm64.us.f3dex2e` from the repository. Other distributions need equivalent Python, SDL2, GLEW and C/C++ build packages; see the [upstream Linux guide](https://github.com/sm64pc/sm64ex/wiki/Compiling-on-Linux).

### Windows

Use the **MSYS2 MinGW 64-bit** shell and keep the repository in a path without spaces. After updating MSYS2, install the build packages:

```sh
pacman -S --needed unzip make git python3 mingw-w64-x86_64-gcc mingw-w64-x86_64-glew mingw-w64-x86_64-SDL2
python3 -m pip install Pillow
```

Then build from the repository root:

```sh
python3 scripts/import_athletic_assets.py
python3 extract_assets.py us
python3 scripts/render_historical_slides.py
make BETTERCAMERA=1 TEXTURE_FIX=1 EXT_OPTIONS_MENU=1 -j4
```

The executable appears at `build/us_pc/sm64.us.f3dex2e.exe`. The macOS packaging script does not create a Windows installer. See the [upstream Windows guide](https://github.com/sm64pc/sm64ex/wiki/Compiling-on-Windows) for MSYS2 setup details.

## Development

The lesson text, scene choices and historical sources live in `session/lesson.json`. They are rendered into game pages and a separate presenter guide by `scripts/render_historical_slides.py`.

See [DEVELOPMENT.md](DEVELOPMENT.md) for the source map, manual build stages, silent launch setup and validation commands.

## AI disclosure

**[AI:W/X (WRITE/EXECUTE)](https://0rwx.com/)** under the 0RWX disclosure framework.

This was an iterative human–AI collaboration. Eliel set the teaching goals, selected and checked the historical material, shaped the lesson, made the design decisions, repeatedly play-tested the activities and directed revisions. OpenAI Codex contributed research support, drafts, code, documentation, builds, tests and troubleshooting. The session design and written content are best described as `W`: human-read, revised and approved. The implementation spans `W` and `X`: key source was inspected and revisions were directed, while some generated code was evaluated mainly through builds and extensive play-testing rather than complete source review. The mixed label records both kinds of involvement.

## Credits and provenance

This repository began as a fork of [sm64ex](https://github.com/sm64pc/sm64ex); its decompilation and PC-port work made this classroom edition possible. `sm64ex` is itself derived from [sm64-port](https://github.com/sm64-port/sm64-port). Historical Edition adds the lesson, prepared scenes, control experiments and classroom interface.

The Athletic scene uses locally imported assets from the pinned [showfloor preservation port](https://github.com/96flashbacks/showfloor/tree/036788323534737d27d2aa4b17f3c8ff08940013/levels/athletic). Those assets are verified during the build and are not stored in this repository. The interface uses Atkinson Hyperlegible Next under the included SIL Open Font License.

*Super Mario 64* and its original assets belong to Nintendo. This independent educational project is not affiliated with or endorsed by Nintendo.
