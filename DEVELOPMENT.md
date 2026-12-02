# Development notes

This document keeps implementation and validation details out of the public introduction in `README.md`.

## Generated and local-only material

The following stay outside Git:

- `baserom.us.z64` and other ROM formats;
- assets extracted from the ROM;
- the three imported Athletic model, collision and texture files;
- `session/rendered/`;
- `build/` and `dist/`; and
- save files and local configuration.

The normal build order is:

```sh
python3 scripts/import_athletic_assets.py
python3 extract_assets.py us
python3 scripts/render_historical_slides.py
make BETTERCAMERA=1 TEXTURE_FIX=1 EXT_OPTIONS_MENU=1
```

On macOS, `scripts/build_historical_edition.sh` performs these steps and calls `scripts/build_app_bundle.sh` to package the result.

## Source map

- `session/lesson.json` contains the narrative, chapters, scene mappings, timings, sources and facilitator notes.
- `scripts/render_historical_slides.py` creates the lesson images, presenter guide and generated C metadata.
- `src/menu/historical_menu.c` handles lesson navigation, scene launches, checkpoints and experiment selection.
- `src/pc/gfx/gfx_pc.c` draws the lesson at the window's native resolution above the game.
- `src/pc/controller/` owns keyboard and multi-controller input.
- `src/game/camera.c` and `src/game/bettercamera.inc.h` contain the historical and modern camera variations.
- `levels/athletic/` contains the tracked scene adaptation and detailed provenance.
- `macos/Info.plist` and `scripts/build_app_bundle.sh` define the macOS application bundle.

## Development launches

Keep automated or repeated launches silent and separate from the classroom save data:

```sh
mkdir -p /tmp/sm64-historical-check
SDL_AUDIODRIVER=dummy \
  "dist/Super Mario 64 Historical Edition.app/Contents/MacOS/sm64-historical" \
  --savepath /tmp/sm64-historical-check
```

This does not change the sound settings of the final application.

## Validation

The focused checks are:

```sh
python3 scripts/test_historical_controls.py
python3 scripts/test_shared_controls.py
python3 scripts/test_shared_keyboard.py
python3 scripts/test_historical_gamepads.py
python3 scripts/test_historical_modern_camera.py
python3 scripts/test_historical_slide_camera.py
python3 scripts/test_historical_slide_steering.py
python3 scripts/test_historical_session.py
python3 scripts/test_historical_warps.py
```

Together they cover input ownership, tank controls, the two-person Lakitu activity, the modern two-stick variation, prepared starts, shadow state, scene changes and return-to-lesson behaviour. The renderer also checks that text stays within its panels.

The final app should still be checked visually for page navigation, scene entry, both controllers, gameplay rendering and returning to the selected page.

## macOS packaging

`scripts/build_app_bundle.sh` copies the executable, lesson images and runtime libraries into the `.app`, then applies a local ad-hoc signature. Set `SM64_APP_OUTPUT_DIR` to place the bundle somewhere other than `dist`:

```sh
SM64_APP_OUTPUT_DIR=/path/to/output ./scripts/build_app_bundle.sh
```
