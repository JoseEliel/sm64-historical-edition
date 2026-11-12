# Super Mario 64: Historical Edition

An integrated playable lecture about the invention of movement and camera design in 3D games. This fork turns Super Mario 64 into a chapter-based historical session: each chapter introduces an idea, then launches directly into a playable scene that demonstrates it.

The first prototype includes nine chapter cards covering the 3D problem, tank controls, analog movement, Lakitu's camera, the movement garden, spatial teaching, camera limits, and the design legacy that followed. Press left or right to move between chapters, A to play the selected scene, or Start to enter the original game. During a historical scene, press L + R + Start to return to the chapter interface.

The **Prototyping** chapter now contains the recovered **Athletic test map**, adapted from the community preservation port. Hold L and press B in that scene to reset Mario and the camera. See [the map notes](levels/athletic/README.md) for provenance, adaptations and the distinction between recovered map data and the release-game engine used to play it. Other planned control experiments are not yet implemented.

## Build the Mac app

Place a legally obtained US ROM named `baserom.us.z64` in this folder. It is intentionally ignored by Git and must never be uploaded.

```sh
./scripts/build_historical_edition.sh
```

On the first build, the script also retrieves and verifies the pinned Athletic map assets. They remain local and are not uploaded to GitHub.

By default, the finished app appears at:

```text
dist/Super Mario 64 Historical Edition.app
```

For the course copy, the finished app is published one level above the source folder, directly inside the `Mario 64` folder for easy access.

The app bundle contains its SDL and graphics libraries, so it can be launched directly from Finder on this Mac.

## Project layout

- `src/menu/historical_menu.c` contains the chapter sequence, captions, scene mappings, and facilitator controls.
- `scripts/build_historical_edition.sh` compiles and packages the complete Mac app.
- `scripts/build_app_bundle.sh` collects and signs the runtime libraries, including SDL3.
- `macos/Info.plist` defines the native Mac application bundle.

## Research and teaching roadmap

The current build is the playable vertical slice. The next stage adds the researched visual essay: primary-source quotations, historical images and video references, exact scene staging, and facilitator notes for the two-screen teaching setup.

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
