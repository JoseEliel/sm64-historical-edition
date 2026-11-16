#!/usr/bin/env python3
"""Exercise the production input/speed functions against a flat-floor fixture.

Compile the functions directly from their source with the game's real types.
Only the camera-angle lookup, lesson selector and floor response are stubs;
rendering, audio and ROM assets are not needed for these behavioral checks.
"""
from pathlib import Path
import json
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def function(path, signature):
    source = (ROOT/path).read_text()
    start = source.index(signature)
    opening = source.index('{', start)
    depth = 1
    end = opening + 1
    while depth:
        if source[end] == '{': depth += 1
        elif source[end] == '}': depth -= 1
        end += 1
    return source[start:end]

prefix = r'''
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include "sm64.h"
#include "game/area.h"
#include "game/camera.h"
#include "pc/cheats.h"
static int tank = 1;
struct CheatList Cheats;
s8 historical_tank_controls_enabled(void) { return tank; }
s8 historical_split_controls_enabled(void) { return FALSE; }
s16 historical_slide_movement_yaw(s16 marioYaw) { assert(0); return 0; }
s16 atan2s(f32 y, f32 x) { return 0x1234; }
void apply_slope_accel(struct MarioState *m) { /* flat floor */ }
'''
functions = '\n'.join([
    function('src/engine/math_util.c', 's32 approach_s32('),
    function('src/engine/math_util.c', 'f32 approach_f32('),
    function('src/game/mario.c', 'void update_mario_joystick_inputs('),
    function('src/game/mario_actions_moving.c', 'void update_walking_speed('),
])
checks = r'''
static struct Controller pad;
static struct Camera camera;
static struct Area area;
static struct Surface floorSurface;
static struct MarioState mario;
static void setup(float x, float y, u32 action) {
    pad = (struct Controller) {0};
    camera = (struct Camera) {0};
    area = (struct Area) {0};
    floorSurface = (struct Surface) {0};
    mario = (struct MarioState) {0};
    pad.stickX = x; pad.stickY = y; pad.stickMag = sqrtf(x*x+y*y);
    floorSurface.normal.y = 1;
    area.camera = &camera;
    mario.controller = &pad; mario.area = &area; mario.floor = &floorSurface;
    mario.faceAngle[1] = 0x3000; mario.action = action;
}
int main(void) {
    // Turn on the spot: steering changes heading, never forward speed.
    setup(64, 0, ACT_WALKING);
    update_mario_joystick_inputs(&mario);
    assert(mario.faceAngle[1] < 0x3000);
    assert(mario.intendedMag == 0);
    update_walking_speed(&mario);
    assert(mario.forwardVel == 0);
    setup(-64, 0, ACT_WALKING);
    update_mario_joystick_inputs(&mario);
    assert(mario.faceAngle[1] > 0x3000);

    // Facing and forward intent survive a camera change.
    for (int yaw = -30000; yaw <= 30000; yaw += 6000) {
        setup(0, 64, ACT_WALKING);
        camera.yaw = yaw;
        update_mario_joystick_inputs(&mario);
        assert(mario.faceAngle[1] == 0x3000 && mario.intendedYaw == 0x3000);
        assert(mario.intendedMag == 32);
        for (int i = 0; i < 80; i++) update_walking_speed(&mario);
        assert(mario.forwardVel == 32);
    }

    // Backing up must not trigger a 180-degree turn or initial forward thrust.
    setup(0, -64, ACT_WALKING);
    for (int i = 0; i < 80; i++) {
        update_mario_joystick_inputs(&mario);
        update_walking_speed(&mario);
        assert(mario.faceAngle[1] == 0x3000 && mario.intendedYaw == 0x3000);
        assert(mario.forwardVel < 0 && mario.forwardVel >= -16);
    }
    assert(mario.forwardVel == -16);

    // Jump steering requests backward thrust while leaving the body facing forward.
    setup(0, -64, ACT_JUMP);
    update_mario_joystick_inputs(&mario);
    assert(mario.faceAngle[1] == 0x3000);
    assert((s16)(mario.intendedYaw-mario.faceAngle[1]) == (s16)0x8000);

    // Small pushes remain analog; neutral input stays neutral.
    setup(0, 16, ACT_IDLE); update_mario_joystick_inputs(&mario);
    assert(mario.intendedMag > 0 && mario.intendedMag < 32);
    setup(0, 0, ACT_IDLE); update_mario_joystick_inputs(&mario);
    assert(mario.intendedMag == 0 && !(mario.input & INPUT_NONZERO_ANALOG));

    // Swimming, first-person look and knockback are not rotated by the experiment.
    u32 special[] = {ACT_WATER_IDLE, ACT_FIRST_PERSON, ACT_BACKWARD_AIR_KB};
    for (int i = 0; i < 3; i++) {
        setup(64, 0, special[i]); update_mario_joystick_inputs(&mario);
        assert(mario.faceAngle[1] == 0x3000);
    }

    // Leaving the example restores the original camera-relative input path.
    tank = 0;
    setup(0, -64, ACT_WALKING); camera.yaw = 0x2000;
    update_mario_joystick_inputs(&mario);
    assert(mario.intendedYaw == (s16)(0x1234 + 0x2000));
    update_walking_speed(&mario);
    assert(mario.forwardVel > 0);
    setup(64, 0, ACT_IDLE); update_mario_joystick_inputs(&mario);
    assert(mario.faceAngle[1] == 0x3000 && mario.intendedMag == 32);
    puts("Passed: turn in place, reverse, camera independence, analog range, jumps, special actions and standard controls.");
}
'''
lesson = json.loads((ROOT/'session/lesson.json').read_text())
assert [i for i,s in enumerate(lesson['slides']) if s.get('controls') == 'tank'] == [4]
with tempfile.TemporaryDirectory(prefix='sm64-controls-') as folder:
    source = Path(folder)/'controls.c'
    binary = Path(folder)/'controls'
    source.write_text(prefix+functions+checks)
    subprocess.run([os.environ.get('CC','cc'), '-std=c99',
                    '-D_LANGUAGE_C', '-DVERSION_US', '-DNON_MATCHING', '-DAVOID_UB',
                    '-Iinclude', '-Isrc', '-I.', '-Ibuild/us_pc',
                    str(source), '-lm', '-o', str(binary)], cwd=ROOT, check=True)
    subprocess.run([str(binary)], check=True)
