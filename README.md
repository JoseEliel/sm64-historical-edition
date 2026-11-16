# Super Mario 64: Historical Edition

An integrated historical game session about movement, viewpoint and space in 3D games. Nine chapters combine brief explanations, shared play, controller passing and discussion across two 45-minute blocks.

The session has 18 pages covering earlier PC, Saturn and PlayStation approaches, tank controls, analog movement, Lakitu's camera, the recovered development map, spatial teaching, camera limits and later developments. Translucent panels sit inside the actual game scene, with colourful Mario headings and readable Atkinson Hyperlegible Next body text at Retina resolution. A reveals the playable scene underneath; returning to the lesson keeps Mario's position. Changing to a page that uses a different level loads that scene behind the text. Speaking notes, observation cues, transitions and source links are kept separately in [the presenter guide](session/Presenter%20Guide.html). The app only shows student-facing pages and the game.

Use left/right for pages, up/down for chapters, **A** to play. Start on a lesson page has no action; there is no shortcut out to the full game. During play, **L + R + Start** returns to the same page. Both the D-pad and C controls navigate. Default keyboard equivalents: arrows, **L** for A, **Space** for Start and both **Shift** keys for L/R.

The **Making the movement** chapter contains the recovered **Athletic test map**, adapted from the community preservation port. Hold L and press B in that scene to reset Mario and the camera. See [the map notes](levels/athletic/README.md) for provenance, adaptations and the distinction between recovered map data and the release-game engine used to play it. The **Tank controls** page (05/18) activates body-relative movement: left/right turn in place, up moves forward, down backs up. The next page restores standard controls while preserving Mario’s position. Hold L and press B to repeat either attempt from the same prepared starting point. This is a classroom modification, not a Nintendo prototype or an exact emulation of another game. The experiment covers walking and ordinary jumps; swimming and special actions retain their original controls.

The **Lakitu** and **You are Lakitu** pages both use the **Princess's Secret Slide** as a **classroom camera experiment**. Mario's steering and jumps belong to the controller; physical keyboard left/right arrows adjust the camera angle and down changes its distance, independent of saved bindings. Mario keeps the original steering reference when the operator moves the view. The original slide camera follows the course automatically and ignores these buttons during most of the descent. This modification adds bounded angle and distance adjustments while retaining that following. Keyboard movement, the up/first-person request, and controller camera inputs are disabled during the activity; ordinary controls return elsewhere. Falls automatically restart a fresh course at the top, including coins and timer. Hold L and press B to restart manually, then swap roles. During the experiment the fixed keyboard shortcuts are **left Shift + comma** to restart and **both Shift keys + Space** to return to the slides.

The **Make the landing** activity starts on the raised platforms in **Bowser in the Dark World**. Cross two gaps, then repeat the same jumps with Mario's shadow hidden and discuss what was harder about landing. **L + Z** switches the shadow and resets Mario and the camera to the same starting setup; **L + B** repeats the current condition. Falling below the raised route automatically returns to its start. Only Mario's shadow changes, and the play strip identifies the active condition. The **Up the mountain** page gives the group a shared goal: reach the summit of Bob-omb Battlefield. Its existing chapter time includes eight to ten uninterrupted minutes for exploring, retrying and handing over the controller voluntarily. The session remains 18 pages across two 45-minute blocks.

## Build the Mac app

Place a legally obtained US ROM named `baserom.us.z64` in this folder. It is intentionally ignored by Git and must never be uploaded.

```sh
./scripts/build_historical_edition.sh
```

The build needs Python 3 with Pillow in addition to the upstream Mac dependencies. On the first build, the script retrieves and verifies the pinned Athletic map assets. It extracts the ROM assets, renders the editable lesson, compiles and packages the app. Recovered assets and rendered slides containing ROM glyphs remain local and are not uploaded to GitHub. The Atkinson fonts are distributed under the included SIL Open Font License.

By default, the finished app appears at:

```text
dist/Super Mario 64 Historical Edition.app
```

For the course copy, the finished app is published one level above the source folder, directly inside the `Mario 64` folder for easy access.

The app bundle contains its SDL and graphics libraries, so it can be launched directly from Finder on this Mac.

## Project layout

- `session/lesson.json` contains the editable narrative, scene mappings, timings, sources and speaking notes.
- `scripts/render_historical_slides.py` generates the page images, separate presenter guide and navigation metadata.
- `src/menu/historical_menu.c` handles page/chapter navigation and scene launches.
- `src/pc/gfx/gfx_pc.c` draws the teaching pages above the game at window resolution.
- `scripts/build_historical_edition.sh` compiles and packages the complete Mac app.
- `scripts/build_app_bundle.sh` collects and signs the runtime libraries, including SDL3.
- `macos/Info.plist` defines the native Mac application bundle.

## Scope and validation

The sequence follows the informal historical-session proposal: before, development process, shared observation and what followed. Explanations are brief enough to leave most of the session for play and discussion. Historical screenshots/video remain future additions. The recovered map is not identified as the particular early room described in the interviews.

For silent development launches, set `SDL_AUDIODRIVER=dummy` and use a temporary `--savepath` so testing does not alter the course saves. Run `python3 scripts/test_historical_controls.py`, `python3 scripts/test_shared_controls.py`, `python3 scripts/test_historical_slide_camera.py`, `python3 scripts/test_historical_session.py` and `python3 scripts/test_historical_warps.py` for movement, input ownership, camera, session and restart checks. Historical mode keeps the original camera rules even if enhanced camera preferences were saved; the secret-slide variation is explicitly selected by its activity. The slide renderer checks text bounds; the Mac app is also checked visually for navigation, scene entry, gameplay rendering and return to the selected page.

## Upstream

Based on [sm64ex](https://github.com/sm64pc/sm64ex), itself a fork of [sm64-port/sm64-port](https://github.com/sm64-port/sm64-port).

The upstream project notes and features follow below.

---

# sm64ex
Fork of [sm64-port/sm64-port](https://github.com/sm64-port/sm64-port) with additional features.

Feel free to report bugs and contribute, but remember, there must be **no upload of any copyrighted asset**. 
Run `./extract_assets.py --clean && make clean` or `make distclean` to remove ROM-originated content.

Please contribute **first** to the [nightly branch](https://github.com/sm64pc/sm64ex/tree/nightly/). New functionality will be merged to master once they're considered to be well-tested.

*Read this in other languages: [Español](README_es_ES.md), [Português](README_pt_BR.md), [简体中文](README_zh_CN.md) or [Bahasa Melayu](README_ms_MY.md).*

## New features

 * Options menu with various settings, including button remapping.
 * Optional external data loading (so far only textures and assembled soundbanks), providing support for custom texture packs.
 * Optional analog camera and mouse look (using [Puppycam](https://github.com/FazanaJ/puppycam)).
 * Optional OpenGL1.3-based renderer for older machines, as well as the original GL2.1, D3D11 and D3D12 renderers from Emill's [n64-fast3d-engine](https://github.com/Emill/n64-fast3d-engine/).
 * Option to disable drawing distances.
 * Optional model and texture fixes (e.g. the smoke texture).
 * Skip introductory Peach & Lakitu cutscenes with the `--skip-intro` CLI option
 * Cheats menu in Options (activate with `--cheats` or by pressing L thrice in the pause menu).
 * Support for both little-endian and big-endian save files (meaning you can use save files from both sm64-port and most emulators), as well as an optional text-based save format.

Recent changes in Nightly have moved the save and configuration file path to `%HOMEPATH%\AppData\Roaming\sm64ex` on Windows and `$HOME/.local/share/sm64ex` on Linux. This behaviour can be changed with the `--savepath` CLI option.
For example `--savepath .` will read saves from the current directory (which not always matches the exe directory, but most of the time it does);
   `--savepath '!'` will read saves from the executable directory.

## Building
For building instructions, please refer to the [wiki](https://github.com/sm64pc/sm64ex/wiki).

**Make sure you have MXE first before attempting to compile for Windows on Linux and WSL. Follow the guide on the wiki.**
