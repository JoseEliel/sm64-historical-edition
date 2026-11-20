#!/usr/bin/env python3
"""Exercise the classroom slide-camera input and native mode routing."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def function(path, signature):
    source = (ROOT / path).read_text()
    start = source.index(signature)
    opening = source.index('{', start)
    depth, end = 1, opening + 1
    while depth:
        if source[end] == '{':
            depth += 1
        elif source[end] == '}':
            depth -= 1
        end += 1
    return source[start:end]


prefix = r'''
#include <assert.h>
#include <stdio.h>
#include "sm64.h"
#include "game/camera.h"
#include "level_table.h"
#include "surface_terrains.h"
static s16 sHistoricalSlideYaw;
static u8 sHistoricalSlideYawValid;
static f32 sHistoricalSlideDistance = 800.f;
static u8 sHistoricalSlideZoomedOut;
static s16 sHistoricalSlideMovementYaw;
static u8 sHistoricalSlideMovementYawValid;
static s32 split;
s16 gCurrLevelNum;
static struct Controller pad;
static struct Controller *gPlayer1Controller = &pad;
static struct { s16 currFloorType; } sMarioGeometry;
s16 gCameraMovementFlags;
static int slideCalls, normalCalls;
s8 historical_split_controls_enabled(void) { return split; }
s16 update_slide_camera(struct Camera *c) { slideCalls++; return 0x1234; }
void mode_lakitu_camera(struct Camera *c) { normalCalls++; }
'''
production = '\n'.join([
    function('src/engine/math_util.c', 'f32 approach_f32('),
    function('src/game/camera.c', 'static s32 historical_slide_camera_active('),
    function('src/game/camera.c', 'static void reset_historical_slide_camera('),
    function('src/game/camera.c', 'static void update_historical_slide_camera_input('),
    function('src/game/camera.c', 'void mode_slide_camera('),
])
checks = r'''
int main(void) {
    struct Camera camera = {0};
    split = 1; gCurrLevelNum = LEVEL_PSS;
    assert(historical_slide_camera_active());
    gCurrLevelNum = LEVEL_CASTLE_GROUNDS;
    assert(!historical_slide_camera_active());
    gCurrLevelNum = LEVEL_PSS; split = 0;
    assert(!historical_slide_camera_active());
    split = 1;

    // 499 angle units per frame is approximately 30% faster than 384.
    // Several full turns still wrap naturally instead of hitting an angle limit.
    reset_historical_slide_camera();
    update_historical_slide_camera_input(L_CBUTTONS, L_CBUTTONS);
    assert(sHistoricalSlideYaw == -499);
    for (int i = 0; i < 511; i++)
        update_historical_slide_camera_input(L_CBUTTONS, 0);
    assert(sHistoricalSlideYaw == (s16)(-499 * 512));
    reset_historical_slide_camera();
    for (int i = 0; i < 64; i++)
        update_historical_slide_camera_input(R_CBUTTONS, 0);
    assert(sHistoricalSlideYaw == 499 * 64);
    update_historical_slide_camera_input(L_CBUTTONS | R_CBUTTONS, 0);
    assert(sHistoricalSlideYaw == 499 * 64);
    update_historical_slide_camera_input(0, 0);
    assert(sHistoricalSlideYaw == 499 * 64);

    // Down toggles only on a new press, and distance changes without a hard cut.
    update_historical_slide_camera_input(D_CBUTTONS, D_CBUTTONS);
    assert(sHistoricalSlideDistance > 800.f && sHistoricalSlideDistance < 1100.f);
    for (int i = 0; i < 100; i++)
        update_historical_slide_camera_input(D_CBUTTONS, 0);
    assert(sHistoricalSlideZoomedOut && sHistoricalSlideDistance == 1100.f);
    update_historical_slide_camera_input(D_CBUTTONS, D_CBUTTONS);
    for (int i = 0; i < 100; i++) update_historical_slide_camera_input(0, 0);
    assert(!sHistoricalSlideZoomedOut && sHistoricalSlideDistance == 800.f);
    reset_historical_slide_camera();
    assert(sHistoricalSlideYaw == 0 && sHistoricalSlideDistance == 800.f
        && !sHistoricalSlideZoomedOut && !sHistoricalSlideYawValid);

    // The two players retain the same camera controls on the start platform
    // and special slippery surfaces; ordinary play keeps native mode routing.
    s16 floors[] = {SURFACE_DEFAULT, SURFACE_CLOSE_CAMERA, SURFACE_NO_CAM_COL_SLIPPERY};
    for (int i = 0; i < 3; i++) {
        slideCalls = normalCalls = 0;
        sMarioGeometry.currFloorType = floors[i];
        mode_slide_camera(&camera);
        assert(slideCalls == 1 && normalCalls == 0 && camera.nextYaw == 0x1234);
    }
    split = 0;
    slideCalls = normalCalls = 0;
    mode_slide_camera(&camera);
    assert(slideCalls == 0 && normalCalls == 1);
    puts("Passed: slide-camera scope, full-circle manual orbit, release stop, smooth zoom, reset and surface routing.");
}
'''
with tempfile.TemporaryDirectory(prefix='sm64-slide-camera-') as folder:
    source = Path(folder) / 'camera.c'
    binary = Path(folder) / 'camera'
    source.write_text(prefix + production + checks)
    subprocess.run([os.environ.get('CC', 'cc'), '-std=c99',
                    '-D_LANGUAGE_C', '-DVERSION_US', '-DNON_MATCHING', '-DAVOID_UB',
                    '-Iinclude', '-Isrc', '-I.', '-Ibuild/us_pc',
                    str(source), '-lm', '-o', str(binary)], cwd=ROOT, check=True)
    subprocess.run([str(binary)], check=True)
