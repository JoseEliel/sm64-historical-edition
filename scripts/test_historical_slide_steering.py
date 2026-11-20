#!/usr/bin/env python3
"""Check that Lakitu's view cannot steer or brake the other player's Mario.

Compile the production input, slide camera, sliding physics and angle tables.
Only lesson selection and irrelevant sound/sand/wind/collision effects are
fixtures. No window, controller, ROM assets or audio device is needed.
"""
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
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "sm64.h"
#include "game/area.h"
#include "game/camera.h"
#include "game/mario.h"
#include "engine/math_util.h"
#include "level_table.h"
#include "surface_terrains.h"
#include "trig_tables.inc.c"
static s32 split = TRUE;
s16 gCurrLevelNum = LEVEL_PSS;
struct MarioState gMarioStates[1];
static struct Controller pad;
static struct Controller *gPlayer1Controller = &pad;
static struct PlayerCameraState playerCamera;
static struct PlayerCameraState *sMarioCamState = &playerCamera;
static struct PlayerGeometry sMarioGeometry;
static struct TransitionInfo sModeTransition;
static s16 sStatusFlags;
static f32 sLakituDist;
static struct Surface floorSurface;
s8 historical_split_controls_enabled(void) { return split; }
s8 historical_tank_controls_enabled(void) { return FALSE; }
void play_camera_buzz_if_cbutton(void) {}
u32 mario_update_moving_sand(struct MarioState *m) { return 0; }
u32 mario_update_windy_ground(struct MarioState *m) { return 0; }
f32 find_floor(f32 x, f32 y, f32 z, struct Surface **floor) {
    *floor = &floorSurface;
    return -10000.f;
}
'''
camera_source = (ROOT / 'src/game/camera.c').read_text()
state = camera_source[camera_source.index('static s16 sHistoricalSlideYaw;'):
                      camera_source.index('static s32 historical_slide_camera_active(')]
production = state + '\n'.join([
    function('src/engine/math_util.c', 'static u16 atan2_lookup('),
    function('src/engine/math_util.c', 's16 atan2s('),
    function('src/engine/math_util.c', 'void *vec3f_copy('),
    function('src/engine/math_util.c', 'void vec3f_get_dist_and_angle('),
    function('src/engine/math_util.c', 'void vec3f_set_dist_and_angle('),
    function('src/engine/math_util.c', 'f32 approach_f32('),
    function('src/game/camera.c', 's32 camera_approach_s16_symmetric_bool('),
    function('src/game/camera.c', 's32 camera_approach_f32_symmetric_bool('),
    function('src/game/camera.c', 's16 calculate_yaw('),
    function('src/game/camera.c', 'static s32 historical_slide_camera_active('),
    function('src/game/camera.c', 'static void reset_historical_slide_camera('),
    function('src/game/camera.c', 's16 historical_slide_movement_yaw('),
    function('src/game/camera.c', 'static void update_historical_slide_movement_yaw('),
    function('src/game/camera.c', 'static void update_historical_slide_camera_input('),
    function('src/game/camera.c', 's16 update_slide_camera('),
    function('src/game/mario.c', 'void update_mario_joystick_inputs('),
    function('src/game/mario.c', 's32 mario_get_floor_class('),
    function('src/game/mario.c', 's32 mario_floor_is_slope('),
    function('src/game/mario.c', 'void mario_set_forward_vel('),
    function('src/game/mario_actions_moving.c', 'void update_sliding_angle('),
    function('src/game/mario_actions_moving.c', 's32 update_sliding('),
])
checks = r'''
static struct Camera camera;
static struct Area area;
static struct MarioState *m = &gMarioStates[0];

static void setup(s16 viewOffset) {
    memset(m, 0, sizeof(*m));
    memset(&pad, 0, sizeof(pad));
    memset(&camera, 0, sizeof(camera));
    memset(&playerCamera, 0, sizeof(playerCamera));
    memset(&floorSurface, 0, sizeof(floorSurface));
    area.camera = &camera;
    area.terrainType = TERRAIN_SLIDE;
    floorSurface.type = SURFACE_VERY_SLIPPERY;
    floorSurface.normal.x = .1f;
    floorSurface.normal.z = .35f;
    floorSurface.normal.y = sqrtf(1.f - .1f * .1f - .35f * .35f);
    m->controller = &pad;
    m->area = &area;
    m->floor = &floorSurface;
    m->action = ACT_BUTT_SLIDE;
    m->faceAngle[1] = m->slideYaw = 0x2000;
    mario_set_forward_vel(m, 40.f);
    playerCamera.faceAngle[1] = m->faceAngle[1];
    playerCamera.action = m->action;
    camera.yaw = m->faceAngle[1] + DEGREES(180) + viewOffset;
    vec3f_set_dist_and_angle(camera.focus, camera.pos, 800.f, 0x1555, camera.yaw);
    sMarioGeometry.currFloorType = SURFACE_VERY_SLIPPERY;
    sStatusFlags = 0;
    sLakituDist = 0;
    split = TRUE;
    reset_historical_slide_camera();
}

static void stick(f32 x, f32 y) {
    pad.stickX = x;
    pad.stickY = y;
    pad.stickMag = sqrtf(x * x + y * y);
}

static void assert_camera_orbit(s16 expectedYaw, f32 expectedDistance) {
    f32 distance;
    s16 pitch, yaw;
    vec3f_get_dist_and_angle(camera.focus, camera.pos, &distance, &pitch, &yaw);
    // Native sine/angle lookup tables quantize the geometric angle slightly.
    s16 delta = yaw - expectedYaw;
    if (delta < -0x10 || delta > 0x10) {
        fprintf(stderr, "Orbit mismatch: yaw=%d expected=%d pitch=%d distance=%f delta=%d\n",
                yaw, expectedYaw, pitch, distance, delta);
    }
    assert(delta >= -0x10 && delta <= 0x10);
    assert(fabsf(distance - expectedDistance) < .01f);
    assert(camera.focus[0] == playerCamera.pos[0]);
    assert(camera.focus[1] == playerCamera.pos[1] + 50.f);
    assert(camera.focus[2] == playerCamera.pos[2]);
    assert(!(sStatusFlags & (CAM_FLAG_SMOOTH_MOVEMENT | CAM_FLAG_START_TRANSITION
                            | CAM_FLAG_TRANSITION_OUT_OF_C_UP)));
    assert(sStatusFlags & CAM_FLAG_BLOCK_SMOOTH_MOVEMENT);
    assert(sModeTransition.framesLeft == 0);
}

static void check_manual_camera(void) {
    setup(0x4000);
    s16 initialYaw = m->faceAngle[1] + DEGREES(180);
    sStatusFlags = CAM_FLAG_SMOOTH_MOVEMENT | CAM_FLAG_START_TRANSITION
        | CAM_FLAG_TRANSITION_OUT_OF_C_UP | CAM_FLAG_CCM_SLIDE_SHORTCUT;
    sModeTransition.framesLeft = 20;
    sLakituDist = -600.f;
    // Mario translates, turns and descends, but no keys means no orbit or zoom.
    for (int i = 0; i < 120; i++) {
        update_slide_camera(&camera);
        assert_camera_orbit(initialYaw, 800.f);
        playerCamera.faceAngle[1] += 0x300;
        playerCamera.pos[0] += 38.f;
        playerCamera.pos[1] -= 35.f;
        playerCamera.pos[2] -= 23.f;
    }
    // Held keys turn in world space beyond the old +/-45-degree restriction.
    pad.buttonDown = R_CBUTTONS;
    for (int i = 0; i < 64; i++) update_slide_camera(&camera);
    s16 chosenYaw = initialYaw + 499 * 64;
    assert_camera_orbit(chosenYaw, 800.f);
    pad.buttonDown = 0;
    for (int i = 0; i < 60; i++) {
        playerCamera.faceAngle[1] -= 0x500;
        playerCamera.pos[0] -= 10.f;
        playerCamera.pos[2] += 20.f;
        update_slide_camera(&camera);
        assert_camera_orbit(chosenYaw, 800.f);
    }
    pad.buttonDown = L_CBUTTONS;
    for (int i = 0; i < 512; i++) update_slide_camera(&camera);
    chosenYaw = (s16)(chosenYaw - 499 * 512);
    assert_camera_orbit(chosenYaw, 800.f);
    pad.buttonDown = 0;
    pad.buttonPressed = D_CBUTTONS;
    update_slide_camera(&camera);
    pad.buttonPressed = 0;
    for (int i = 0; i < 60; i++) update_slide_camera(&camera);
    assert_camera_orbit(chosenYaw, 1100.f);

    // Falling still follows Mario vertically without choosing a new angle/zoom.
    sMarioGeometry.currFloorType = SURFACE_DEATH_PLANE;
    playerCamera.pos[1] -= 200.f;
    update_slide_camera(&camera);
    assert_camera_orbit(chosenYaw, 1100.f);

    // A restart starts behind the new heading, discarding the previous orbit.
    reset_historical_slide_camera();
    playerCamera.faceAngle[1] = -0x3000;
    update_slide_camera(&camera);
    assert_camera_orbit(playerCamera.faceAngle[1] + DEGREES(180), 800.f);
}

struct Sample { s16 intendedYaw, slideYaw, faceYaw; f32 vx, vz, speed, x, z; };
static struct Sample reference[180];

static s16 trajectory(s16 viewOffset, u16 cameraButtons, s32 record) {
    setup(viewOffset);
    for (int frame = 0; frame < 180; frame++) {
        // Accelerate, steer both ways, brake, then release the Mario controller.
        const f32 inputs[][2] = {{0, 64}, {32, 48}, {-32, 48}, {0, -64}, {0, 0}};
        int phase = frame / 36;
        stick(inputs[phase][0], inputs[phase][1]);
        pad.buttonDown = cameraButtons;
        pad.buttonPressed = frame == 10 ? D_CBUTTONS : 0;
        m->input = 0;
        update_mario_joystick_inputs(m);
        update_sliding(m, 4.f);
        m->pos[0] += m->vel[0];
        m->pos[2] += m->vel[2];
        struct Sample sample = {m->intendedYaw, m->slideYaw, m->faceAngle[1],
            m->slideVelX, m->slideVelZ, m->forwardVel, m->pos[0], m->pos[2]};
        if (record) reference[frame] = sample;
        else {
            struct Sample expected = reference[frame];
            assert(sample.intendedYaw == expected.intendedYaw);
            assert(sample.slideYaw == expected.slideYaw && sample.faceYaw == expected.faceYaw);
            assert(sample.vx == expected.vx && sample.vz == expected.vz);
            assert(sample.speed == expected.speed && sample.x == expected.x && sample.z == expected.z);
        }
        vec3f_copy(playerCamera.pos, m->pos);
        playerCamera.faceAngle[1] = m->faceAngle[1];
        camera.yaw = update_slide_camera(&camera);
    }
    return camera.yaw;
}

int main(void) {
    check_manual_camera();
    // Even the first input frame must ignore the rendered camera's old angle.
    s16 views[] = {0, 0x2000, -0x2000, 0x7000, -0x7000};
    for (int i = 0; i < 5; i++) {
        setup(views[i]);
        stick(0, 64);
        update_mario_joystick_inputs(m);
        assert(m->intendedYaw == m->faceAngle[1]);
    }

    // Preserve the normal slow follow rate rather than making input body-relative.
    s16 before = historical_slide_movement_yaw(m->faceAngle[1]);
    m->faceAngle[1] += 0x1000;
    playerCamera.faceAngle[1] = m->faceAngle[1];
    update_slide_camera(&camera);
    assert((s16)(historical_slide_movement_yaw(m->faceAngle[1]) - before) == 0x80);
    before = historical_slide_movement_yaw(m->faceAngle[1]);
    for (int i = 0; i < 20; i++)
        assert(historical_slide_movement_yaw(m->faceAngle[1]) == before);

    // A paused/presenting lesson never advances the virtual follow direction.
    split = FALSE;
    for (int i = 0; i < 20; i++) update_slide_camera(&camera);
    assert(historical_slide_movement_yaw(m->faceAngle[1]) == before);
    split = TRUE;
    assert(historical_slide_movement_yaw(m->faceAngle[1]) == before);

    // Restarts discard the old reference before the next input frame.
    reset_historical_slide_camera();
    m->faceAngle[1] = -0x3400;
    camera.yaw = 0x1000;
    stick(0, 64);
    update_mario_joystick_inputs(m);
    assert(m->intendedYaw == m->faceAngle[1]);

    // Identical controller input produces identical actual sliding trajectories
    // despite different initial views and continuously held keyboard camera keys.
    s16 normalView = trajectory(0, 0, TRUE);
    s16 leftView = trajectory(-0x2000, L_CBUTTONS, FALSE);
    s16 rightView = trajectory(0x2000, R_CBUTTONS, FALSE);
    trajectory(0x7000, L_CBUTTONS | R_CBUTTONS, FALSE);
    assert(leftView != normalView && rightView != normalView && leftView != rightView);

    // Outside the experiment, ordinary camera-relative steering is unchanged.
    setup(0x2000);
    split = FALSE;
    stick(32, 48);
    update_mario_joystick_inputs(m);
    assert(m->intendedYaw == (s16)(atan2s(-48, 32) + camera.yaw));
    puts("Passed: fully manual world-space camera orbit/zoom, stationary angle during Mario "
         "motion/turning/descent, release stop, full rotations, reset, independent steering "
         "reference and identical 180-frame slide steering/braking/trajectories.");
}
'''
with tempfile.TemporaryDirectory(prefix='sm64-slide-steering-') as folder:
    source = Path(folder) / 'steering.c'
    binary = Path(folder) / 'steering'
    source.write_text(prefix + production + checks)
    subprocess.run([os.environ.get('CC', 'cc'), '-std=c99', '-Wno-return-stack-address',
                    '-D_LANGUAGE_C', '-DVERSION_US', '-DNON_MATCHING', '-DAVOID_UB',
                    '-Iinclude', '-Isrc', '-I.', '-Ibuild/us_pc',
                    str(source), '-lm', '-o', str(binary)], cwd=ROOT, check=True)
    subprocess.run([str(binary)], check=True)
