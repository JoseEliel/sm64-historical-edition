#!/usr/bin/env python3
"""Exercise production modern camera lifecycle and analog response without assets.

The real camera profile, mode transitions and rotation functions run against the
real game types. Only lesson selection, sound and an unused fixed-camera angle
lookup are fixtures. This test does not open a game window or change preferences.
"""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CAMERA = ROOT / 'src/game/bettercamera.inc.h'


def function(path, signature):
    source = (ROOT / path).read_text()
    start = source.index(signature)
    opening = source.index('{', start)
    depth, end = 1, opening + 1
    while depth:
        if source[end] == '{': depth += 1
        elif source[end] == '}': depth -= 1
        end += 1
    return source[start:end]


prefix = r'''
#include <assert.h>
#include <math.h>
#include <stdbool.h>
#include <stdio.h>
#include "sm64.h"
#include "game/area.h"
#include "game/camera.h"
#include "game/bettercamera.h"
#include "game/game_init.h"
#include "pc/configfile.h"
#include "level_table.h"
#include "audio/external.h"

s8 gHistoricalMode = TRUE;
static s8 modern, sHistoricalMenuVisible;
static u16 sMenuButtonsDown;
static struct Area area;
struct Area *gCurrentArea = &area;
s8 historical_modern_controls_enabled(void) { return modern && !sHistoricalMenuVisible; }
s16 gCurrLevelNum = LEVEL_CASTLE_GROUNDS;
s16 gCurrAreaIndex = 1;
struct DemoInput *gCurrDemoInput;
struct LakituState gLakituState;
static struct MarioState mario;
struct MarioState *gMarioState = &mario;
static struct Controller pad;
struct Controller *gPlayer1Controller = &pad;
f32 gDefaultSoundArgs[3];
int mouse_x, mouse_y;
void play_sound(s32 sound, f32 *position) { (void)sound; (void)position; }
s16 atan2s(f32 y, f32 x) { (void)y; (void)x; return 0; }
unsigned int configCameraXSens = 99, configCameraYSens = 33;
unsigned int configCameraAggr = 40, configCameraPan = 75, configCameraDegrade = 9;
bool configCameraInvertX = false, configCameraInvertY = false;
bool configCameraMouse = true, configCameraAnalog = false, configEnableCamera = true;
'''
source = CAMERA.read_text()
globals_ = source[source.index('#define NEW_CAM_BOUNDING_BOX_RAYS'):source.index('///This is called at every level initialisation.')]
production = function('src/game/object_helpers.c', 's16 approach_s16_symmetric(') + '\n'
production += '\n'.join(function('src/game/bettercamera.inc.h', name) for name in [
    'void newcam_init(', 'static s16 newcam_clamp(', 'void newcam_toggle(',
    'void newcam_init_settings(', 'void newcam_update_historical_mode(',
    'void newcam_prepare_historical_reset(', 'static f32 newcam_modern_axis(',
    'static s16 newcam_adjust_value(', 'static int ivrt(',
    'static void newcam_rotate_button(', 'static void newcam_update_values(',
    'static void newcam_find_fixed(',
])
production += '\n' + function('src/menu/historical_menu.c', 'void historical_open_menu(')
checks = r'''
static void tick(s8 x, s8 y) {
    newcam_stick2[0] = x; newcam_stick2[1] = y;
    newcam_rotate_button();
    newcam_update_values();
}
static void verify_preferences_untouched(void) {
    assert(configCameraXSens == 99 && configCameraYSens == 33);
    assert(configCameraAggr == 40 && configCameraPan == 75 && configCameraDegrade == 9);
    assert(!configCameraInvertX && !configCameraInvertY);
    assert(configCameraMouse && !configCameraAnalog && configEnableCamera);
}
static void verify_modern(void) {
    assert(newcam_active && sHistoricalModernCameraActive);
    assert(gLakituState.mode == CAMERA_MODE_NEWCAM && gLakituState.defMode == CAMERA_MODE_NEWCAM);
    assert(newcam_analogue && !newcam_mouse && !newcam_aggression && !newcam_panlevel);
    assert(newcam_sensitivityX == 80 && newcam_sensitivityY == 50);
    assert(newcam_modeflags & NC_FLAG_COLLISION);
    verify_preferences_untouched();
}
int main(void) {
    struct Camera camera = { .mode = CAMERA_MODE_FREE_ROAM,
                             .defMode = CAMERA_MODE_FREE_ROAM, .yaw = 0x3000 };
    area.camera = &camera;
    gLakituState.mode = camera.mode; gLakituState.defMode = camera.defMode;
    newcam_init(&camera, 0);
    newcam_init_settings();
    newcam_update_historical_mode(&camera);
    // Saved enhanced-camera settings cannot affect ordinary historical pages.
    assert(!newcam_active && !newcam_mouse && !sHistoricalModernCameraActive);

    // Enter from the already-loaded castle, without a level reinitialization.
    modern = TRUE;
    newcam_yaw_acc = 90; newcam_tilt_acc = -90; newcam_centering = 1;
    newcam_update_historical_mode(&camera);
    verify_modern();
    assert(!newcam_yaw_acc && !newcam_tilt_acc && !newcam_centering);
    assert(newcam_tilt == 1500 && newcam_yaw == 0x1000);

    // Both axes are continuous, with modest full deflection and a soft deadzone.
    s16 initialYaw = newcam_yaw, initialTilt = newcam_tilt;
    tick(50, -50);
    assert((s16)(newcam_yaw - initialYaw) == -400);
    assert(newcam_tilt - initialTilt == 250);
    initialYaw = newcam_yaw; initialTilt = newcam_tilt;
    tick(80, 80);
    assert((s16)(newcam_yaw - initialYaw) == -800);
    assert(newcam_tilt - initialTilt == -500); // Up looks higher, not down.
    assert(newcam_modern_axis(20) == 0 && newcam_modern_axis(-20) == 0);
    assert(newcam_modern_axis(21) > 0 && newcam_modern_axis(21) < 2);

    // Releasing the stick stops orbit immediately, including while Mario moves
    // or swims. His left stick is still used by normal camera-relative movement.
    initialYaw = newcam_yaw; initialTilt = newcam_tilt;
    mario.intendedMag = 32; mario.forwardVel = 32; pad.rawStickX = 64;
    for (int i = 0; i < 60; ++i) tick(0, 0);
    assert(newcam_yaw == initialYaw && newcam_tilt == initialTilt);
    mario.action = ACT_WATER_IDLE;
    for (int i = 0; i < 60; ++i) tick(0, 0);
    assert(newcam_yaw == initialYaw && newcam_tilt == initialTilt);
    mario.action = ACT_IDLE;

    // Full orbit wraps freely; pitch remains safely away from the poles.
    for (int i = 0; i < 200; ++i) tick(80, 0);
    assert(newcam_yaw == (s16)(initialYaw - 800 * 200));
    for (int i = 0; i < 100; ++i) tick(0, 80);
    assert(newcam_tilt == -12000);
    for (int i = 0; i < 100; ++i) tick(0, -80);
    assert(newcam_tilt == 12000);

    // Castle fixed-camera zones do not take the right stick away from this task.
    newcam_pos_target[0] = 0; newcam_pos_target[1] = 1000; newcam_pos_target[2] = -2000;
    newcam_find_fixed();
    assert(newcam_mode == NC_MODE_NORMAL);

    // Returning to the slides restores native camera mode and runtime settings.
    camera.mode = gLakituState.mode; camera.defMode = gLakituState.defMode;
    historical_open_menu();
    assert(sHistoricalMenuVisible && !historical_modern_controls_enabled());
    assert(!newcam_active && !sHistoricalModernCameraActive);
    assert(gLakituState.mode == CAMERA_MODE_FREE_ROAM && gLakituState.defMode == CAMERA_MODE_FREE_ROAM);
    assert(camera.mode == CAMERA_MODE_FREE_ROAM && camera.defMode == CAMERA_MODE_FREE_ROAM);
    assert(newcam_sensitivityX == 495 && newcam_sensitivityY == 165);
    assert(newcam_aggression == 40 && newcam_panlevel == 75 && newcam_degrade == 9);
    assert(!newcam_analogue && !newcam_mouse);
    verify_preferences_untouched();

    // Re-enter and use the same-level L+B reset, including NEWCAM in defMode.
    sHistoricalMenuVisible = FALSE;
    modern = TRUE;
    camera.mode = gLakituState.mode; camera.defMode = gLakituState.defMode;
    newcam_update_historical_mode(&camera);
    camera.mode = gLakituState.mode; camera.defMode = gLakituState.defMode;
    tick(80, 80);
    newcam_prepare_historical_reset(&camera);
    assert(camera.mode == CAMERA_MODE_FREE_ROAM && camera.defMode == CAMERA_MODE_FREE_ROAM);
    assert(!newcam_active && !sHistoricalModernCameraActive);
    gLakituState.mode = camera.mode; gLakituState.defMode = camera.defMode;
    newcam_init(&camera, 0);
    newcam_init_settings();
    newcam_update_historical_mode(&camera);
    verify_modern();
    assert(newcam_tilt == 1500 && !newcam_yaw_acc && !newcam_tilt_acc);

    // An incoming level's native default must survive the old modern scene.
    modern = FALSE;
    camera.mode = CAMERA_MODE_8_DIRECTIONS; camera.defMode = CAMERA_MODE_8_DIRECTIONS;
    newcam_prepare_historical_reset(&camera);
    assert(camera.mode == CAMERA_MODE_8_DIRECTIONS && camera.defMode == CAMERA_MODE_8_DIRECTIONS);

    // Outside the historical session, the user's camera settings work normally.
    gHistoricalMode = FALSE;
    newcam_init_settings();
    assert(newcam_active && newcam_mouse && !newcam_analogue);
    assert(newcam_sensitivityX == 495 && newcam_sensitivityY == 165);
    verify_preferences_untouched();
    gCurrDemoInput = (struct DemoInput *)1;
    newcam_init_settings();
    assert(!newcam_active);
    puts("Passed: final-slide camera scope, same-level entry/exit and reset, unchanged preferences, proportional dual-axis orbit, release stop, pitch limits and native-camera restoration.");
}
'''
with tempfile.TemporaryDirectory(prefix='sm64-modern-camera-') as folder:
    source = Path(folder) / 'modern_camera.c'
    binary = Path(folder) / 'modern_camera'
    source.write_text(prefix + globals_ + production + checks)
    subprocess.run([os.environ.get('CC', 'cc'), '-std=c99', '-D_LANGUAGE_C',
                    '-DVERSION_US', '-DNON_MATCHING', '-DAVOID_UB', '-DBETTERCAMERA',
                    '-Iinclude', '-Isrc', '-I.', '-Ibuild/us_pc', str(source),
                    '-lm', '-o', str(binary)], cwd=ROOT, check=True)
    subprocess.run([str(binary)], check=True)
