#!/usr/bin/env python3
"""Exercise production SDL input and role routing using two real SDL virtual pads.

Only device enumeration is limited to the fixture's virtual joysticks: hardware
connected to the developer's Mac is neither controlled nor used by these tests.
No game window, ROM, audio output, or saved preferences are needed.
"""
from pathlib import Path
import os
import shlex
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = r'''
#define SDL_MAIN_HANDLED
#include <SDL2/SDL.h>
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include "sm64.h"
#include "pc/controller/controller_api.h"

// Keep physical hardware out of the fixture while exercising real SDL handles,
// mappings, axes, buttons, connection state, and the production input code.
static int virtual_index(int index) {
    for (int i = 0; i < SDL_NumJoysticks(); ++i) {
        if (SDL_JoystickIsVirtual(i) && index-- == 0) return i;
    }
    return -1;
}
static int fixture_count(void) {
    int count = 0;
    for (int i = 0; i < SDL_NumJoysticks(); ++i) count += SDL_JoystickIsVirtual(i);
    return count;
}
static SDL_bool fixture_is_controller(int i) { return SDL_IsGameController(virtual_index(i)); }
static SDL_GameController *fixture_open(int i) { return SDL_GameControllerOpen(virtual_index(i)); }
static SDL_JoystickID fixture_instance(int i) { return SDL_JoystickGetDeviceInstanceID(virtual_index(i)); }

static int split;
static int modern;
static OSContPad keyboard_input;
s8 historical_split_controls_enabled(void) { return split; }
s8 historical_modern_controls_enabled(void) { return modern; }
static void noop_init(void) { }
static void noop_read(OSContPad *pad) { (void)pad; }
static void fixture_keyboard_read(OSContPad *pad) {
    pad->button |= keyboard_input.button;
    if (keyboard_input.stick_x || keyboard_input.stick_y) {
        pad->stick_x = keyboard_input.stick_x;
        pad->stick_y = keyboard_input.stick_y;
    }
}
static u32 noop_key(void) { return VK_INVALID; }
struct ControllerAPI controller_recorded_tas = {0, noop_init, noop_read, noop_key};
struct ControllerAPI controller_keyboard = {0, noop_init, fixture_keyboard_read, noop_key};
void *fs_load_file(const char *path, uint64_t *size) { (void)path; *size = 0; return NULL; }
s16 sCurrPlayMode;
u8 newcam_mouse;

#define BIND(name, button) unsigned int name[3] = {0x1000 + (button), VK_INVALID, VK_INVALID}
#define UNBOUND(name) unsigned int name[3] = {VK_INVALID, VK_INVALID, VK_INVALID}
BIND(configKeyA, SDL_CONTROLLER_BUTTON_A);
BIND(configKeyB, SDL_CONTROLLER_BUTTON_X);
BIND(configKeyStart, SDL_CONTROLLER_BUTTON_START);
BIND(configKeyL, SDL_CONTROLLER_BUTTON_LEFTSHOULDER);
BIND(configKeyR, SDL_CONTROLLER_BUTTON_RIGHTSHOULDER);
BIND(configKeyZ, SDL_CONTROLLER_BUTTON_LEFTSTICK);
UNBOUND(configKeyCUp); UNBOUND(configKeyCDown);
UNBOUND(configKeyCLeft); UNBOUND(configKeyCRight);
UNBOUND(configKeyStickUp); UNBOUND(configKeyStickDown);
UNBOUND(configKeyStickLeft); UNBOUND(configKeyStickRight);
unsigned int configStickDeadzone = 16;
unsigned int configRumbleStrength = 50;

#define SDL_NumJoysticks fixture_count
#define SDL_IsGameController fixture_is_controller
#define SDL_GameControllerOpen fixture_open
#define SDL_JoystickGetDeviceInstanceID fixture_instance
#include "pc/controller/controller_sdl2.c"
#undef SDL_NumJoysticks
#undef SDL_IsGameController
#undef SDL_GameControllerOpen
#undef SDL_JoystickGetDeviceInstanceID
#include "pc/controller/controller_entry_point.c"

static SDL_Joystick *make_pad(const char *name) {
    static Uint16 product = 0x0064;
    SDL_VirtualJoystickDesc desc = {0};
    desc.version = SDL_VIRTUAL_JOYSTICK_DESC_VERSION;
    desc.type = SDL_JOYSTICK_TYPE_GAMECONTROLLER;
    desc.naxes = SDL_CONTROLLER_AXIS_MAX;
    desc.nbuttons = SDL_CONTROLLER_BUTTON_MAX;
    desc.axis_mask = (1u << SDL_CONTROLLER_AXIS_MAX) - 1;
    desc.button_mask = (1u << SDL_CONTROLLER_BUTTON_MAX) - 1;
    desc.vendor_id = 0x1209;
    desc.product_id = product++;
    desc.name = name;
    int index = SDL_JoystickAttachVirtualEx(&desc);
    assert(index >= 0 && SDL_IsGameController(index));
    SDL_Joystick *joy = SDL_JoystickOpen(index);
    assert(joy);
    return joy;
}
static void neutral(SDL_Joystick *joy) {
    for (int i = 0; i < SDL_CONTROLLER_AXIS_MAX; ++i) {
        Sint16 value = i >= SDL_CONTROLLER_AXIS_TRIGGERLEFT ? -32768 : 0;
        assert(SDL_JoystickSetVirtualAxis(joy, i, value) == 0);
    }
    for (int i = 0; i < SDL_CONTROLLER_BUTTON_MAX; ++i)
        assert(SDL_JoystickSetVirtualButton(joy, i, 0) == 0);
}
static void axis(SDL_Joystick *joy, int axis, Sint16 value) {
    assert(SDL_JoystickSetVirtualAxis(joy, axis, value) == 0);
}
static void button(SDL_Joystick *joy, int button, int down) {
    assert(SDL_JoystickSetVirtualButton(joy, button, down) == 0);
}
static OSContPad read_pad(void) {
    SDL_PumpEvents();
    OSContPad result = {0};
    osContGetReadData(&result);
    return result;
}
static void detach(SDL_Joystick *joy) {
    SDL_JoystickID id = SDL_JoystickInstanceID(joy);
    int found = 0;
    for (int i = 0; i < SDL_NumJoysticks(); ++i) {
        if (SDL_JoystickGetDeviceInstanceID(i) == id) {
            assert(SDL_JoystickDetachVirtual(i) == 0);
            found = 1;
            break;
        }
    }
    assert(found);
    SDL_JoystickClose(joy);
}

int main(void) {
    SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS, "1");
    assert(SDL_Init(SDL_INIT_GAMECONTROLLER | SDL_INIT_EVENTS) == 0);
    SDL_Joystick *one = make_pad("Historical test Mario");
    SDL_Joystick *two = make_pad("Historical test Lakitu");
    neutral(one); neutral(two);
    controller_sdl.init();
    OSContPad pad = read_pad();
    assert(pad.button == 0 && pad.stick_x == 0 && pad.stick_y == 0);

    // Both controllers work without reconnecting; an idle other pad cannot erase input.
    axis(one, SDL_CONTROLLER_AXIS_LEFTX, 24576);
    button(one, SDL_CONTROLLER_BUTTON_A, 1);
    pad = read_pad();
    assert(pad.stick_x == 96 && (pad.button & A_BUTTON));
    neutral(one);
    axis(two, SDL_CONTROLLER_AXIS_LEFTY, -24576);
    button(two, SDL_CONTROLLER_BUTTON_X, 1);
    pad = read_pad();
    assert(pad.stick_x == 0 && pad.stick_y == 96 && (pad.button & B_BUTTON));
    assert(controller_get_raw_key() == 0x1000 + SDL_CONTROLLER_BUTTON_X);

    // Simultaneous input chooses the stronger movement, not enumeration order.
    axis(one, SDL_CONTROLLER_AXIS_LEFTX, 30000);
    pad = read_pad();
    assert(pad.stick_x > 100 && pad.stick_y == 0);
    button(one, SDL_CONTROLLER_BUTTON_A, 1);
    pad = read_pad();
    assert((pad.button & (A_BUTTON | B_BUTTON)) == (A_BUTTON | B_BUTTON));

    // During the slide, pad 2 cannot move Mario or trigger his buttons/chords.
    split = 1;
    neutral(one); neutral(two);
    axis(one, SDL_CONTROLLER_AXIS_LEFTY, -24576);
    axis(one, SDL_CONTROLLER_AXIS_RIGHTX, 24576);
    button(one, SDL_CONTROLLER_BUTTON_A, 1);
    axis(two, SDL_CONTROLLER_AXIS_LEFTX, -24576);
    button(two, SDL_CONTROLLER_BUTTON_A, 1);
    button(two, SDL_CONTROLLER_BUTTON_X, 1);
    button(two, SDL_CONTROLLER_BUTTON_START, 1);
    button(two, SDL_CONTROLLER_BUTTON_LEFTSHOULDER, 1);
    button(two, SDL_CONTROLLER_BUTTON_RIGHTSHOULDER, 1);
    pad = read_pad();
    assert(pad.stick_x == 0 && pad.stick_y == 96);
    assert((pad.button & (A_BUTTON | L_CBUTTONS)) == (A_BUTTON | L_CBUTTONS));
    assert(!(pad.button & (B_BUTTON | START_BUTTON | L_TRIG | R_TRIG | R_CBUTTONS | U_CBUTTONS)));
    assert(pad.ext_stick_x == 0 && pad.ext_stick_y == 0);

    // Either stick or D-pad can operate Lakitu, without changing Mario's movement.
    neutral(two);
    axis(two, SDL_CONTROLLER_AXIS_RIGHTX, 24576);
    pad = read_pad();
    assert((pad.button & R_CBUTTONS) && !(pad.button & L_CBUTTONS));
    assert(pad.stick_y == 96);
    neutral(two);
    button(two, SDL_CONTROLLER_BUTTON_DPAD_LEFT, 1);
    button(two, SDL_CONTROLLER_BUTTON_DPAD_DOWN, 1);
    pad = read_pad();
    assert((pad.button & (L_CBUTTONS | D_CBUTTONS)) == (L_CBUTTONS | D_CBUTTONS));
    assert(!(pad.button & (L_JPAD | D_JPAD)));
    neutral(two);
    axis(two, SDL_CONTROLLER_AXIS_LEFTY, 24576);
    pad = read_pad();
    assert(pad.button & D_CBUTTONS);
    neutral(two);
    axis(two, SDL_CONTROLLER_AXIS_RIGHTY, -24576);
    button(two, SDL_CONTROLLER_BUTTON_DPAD_UP, 1);
    pad = read_pad();
    assert(!(pad.button & U_CBUTTONS));

    // The keyboard still works as Lakitu, and cannot overwrite Mario's stick.
    neutral(two);
    keyboard_input.button = R_CBUTTONS | B_BUTTON;
    keyboard_input.stick_x = -100;
    pad = read_pad();
    assert((pad.button & R_CBUTTONS) && !(pad.button & B_BUTTON));
    assert(pad.stick_x == 0 && pad.stick_y == 96);
    keyboard_input = (OSContPad){0};

    // Losing Mario's controller never silently makes the camera controller Mario.
    detach(one);
    axis(two, SDL_CONTROLLER_AXIS_LEFTX, -24576);
    button(two, SDL_CONTROLLER_BUTTON_A, 1);
    pad = read_pad();
    assert(pad.stick_x == 0 && pad.stick_y == 0 && !(pad.button & A_BUTTON));
    assert(pad.button & L_CBUTTONS);
    controller_rumble_play(0.5f, 0.01f);
    controller_rumble_stop();

    // A newly connected pad fills Mario's empty slot; both roles resume together.
    one = make_pad("Historical test Mario reconnected");
    neutral(one);
    axis(one, SDL_CONTROLLER_AXIS_LEFTY, -24576);
    button(one, SDL_CONTROLLER_BUTTON_A, 1);
    pad = read_pad();
    assert(pad.stick_y == 96 && (pad.button & A_BUTTON) && (pad.button & L_CBUTTONS));
    detach(two);
    pad = read_pad();
    assert(!(pad.button & (L_CBUTTONS | R_CBUTTONS | D_CBUTTONS)));
    assert(pad.stick_y == 96);
    two = make_pad("Historical test Lakitu reconnected");
    neutral(two);
    button(two, SDL_CONTROLLER_BUTTON_DPAD_RIGHT, 1);
    pad = read_pad();
    assert(pad.button & R_CBUTTONS);

    // Ordinary control returns immediately when leaving the shared activity.
    split = 0;
    neutral(one); neutral(two);
    axis(two, SDL_CONTROLLER_AXIS_LEFTX, 24576);
    button(two, SDL_CONTROLLER_BUTTON_A, 1);
    pad = read_pad();
    assert(pad.stick_x == 96 && (pad.button & A_BUTTON));
    assert(controller_sdl_camera_buttons() == 0);
    // The modern example gives BOTH sticks and buttons to one physical pad.
    modern = 1;
    neutral(one); neutral(two);
    axis(one, SDL_CONTROLLER_AXIS_LEFTX, 16384);
    axis(one, SDL_CONTROLLER_AXIS_RIGHTX, -24576);
    button(one, SDL_CONTROLLER_BUTTON_A, 1);
    pad = read_pad();
    assert(pad.stick_x == 64 && pad.stick_y == 0);
    assert(pad.ext_stick_x == -96 && pad.ext_stick_y == 0);
    assert((pad.button & A_BUTTON) && !(pad.button & (L_CBUTTONS | R_CBUTTONS)));

    // A second pad's stronger movement, camera, and buttons cannot mix with it.
    axis(two, SDL_CONTROLLER_AXIS_LEFTY, -30000);
    axis(two, SDL_CONTROLLER_AXIS_RIGHTY, 30000);
    button(two, SDL_CONTROLLER_BUTTON_X, 1);
    pad = read_pad();
    assert(pad.stick_x == 64 && pad.stick_y == 0);
    assert(pad.ext_stick_x == -96 && pad.ext_stick_y == 0);
    assert((pad.button & A_BUTTON) && !(pad.button & B_BUTTON));

    // Right-stick-only activity retains ownership just like movement or buttons.
    neutral(one);
    axis(one, SDL_CONTROLLER_AXIS_RIGHTY, -24576);
    pad = read_pad();
    assert(pad.stick_x == 0 && pad.stick_y == 0 && pad.button == 0);
    assert(pad.ext_stick_x == 0 && pad.ext_stick_y == 96);
    assert(!(pad.button & (U_CBUTTONS | D_CBUTTONS)));

    // Releasing the owner lets the next student take over the complete pair.
    neutral(one);
    pad = read_pad();
    assert(pad.stick_x == 0 && pad.stick_y > 100);
    assert(pad.ext_stick_x == 0 && pad.ext_stick_y < -100);
    assert((pad.button & B_BUTTON) && !(pad.button & (A_BUTTON | D_CBUTTONS)));
    neutral(two);
    button(two, SDL_CONTROLLER_BUTTON_LEFTSHOULDER, 1);
    button(two, SDL_CONTROLLER_BUTTON_RIGHTSHOULDER, 1);
    button(two, SDL_CONTROLLER_BUTTON_START, 1);
    pad = read_pad();
    assert((pad.button & (L_TRIG | R_TRIG | START_BUTTON)) == (L_TRIG | R_TRIG | START_BUTTON));
    neutral(two);
    button(two, SDL_CONTROLLER_BUTTON_LEFTSHOULDER, 1);
    button(two, SDL_CONTROLLER_BUTTON_X, 1);
    pad = read_pad();
    assert((pad.button & (L_TRIG | B_BUTTON)) == (L_TRIG | B_BUTTON));

    // A neutral owner hands off even to the other pad's camera-only input.
    neutral(two);
    axis(one, SDL_CONTROLLER_AXIS_RIGHTX, 24576);
    pad = read_pad();
    assert(pad.stick_x == 0 && pad.stick_y == 0 && pad.ext_stick_x == 96);
    assert(pad.button == 0);
    neutral(one); neutral(two);
    pad = read_pad();
    assert(pad.stick_x == 0 && pad.stick_y == 0 && pad.ext_stick_x == 0 && pad.ext_stick_y == 0);

    // Disconnecting the current owner transfers the complete controls together.
    axis(one, SDL_CONTROLLER_AXIS_LEFTX, 24576);
    axis(one, SDL_CONTROLLER_AXIS_RIGHTY, -24576);
    pad = read_pad();
    assert(pad.stick_x == 96 && pad.ext_stick_y == 96);
    detach(one);
    axis(two, SDL_CONTROLLER_AXIS_LEFTY, -16384);
    axis(two, SDL_CONTROLLER_AXIS_RIGHTX, -24576);
    button(two, SDL_CONTROLLER_BUTTON_A, 1);
    pad = read_pad();
    assert(pad.stick_x == 0 && pad.stick_y == 64 && pad.ext_stick_x == -96 && pad.ext_stick_y == 0);
    assert(pad.button & A_BUTTON);
    one = make_pad("Historical test modern reconnected");
    neutral(one);
    axis(one, SDL_CONTROLLER_AXIS_LEFTX, 30000);
    axis(one, SDL_CONTROLLER_AXIS_RIGHTY, 30000);
    button(one, SDL_CONTROLLER_BUTTON_X, 1);
    pad = read_pad();
    assert(pad.stick_x == 0 && pad.stick_y == 64 && pad.ext_stick_x == -96 && pad.ext_stick_y == 0);
    assert((pad.button & A_BUTTON) && !(pad.button & B_BUTTON));
    neutral(two);
    pad = read_pad();
    assert(pad.stick_x > 100 && pad.stick_y == 0 && pad.ext_stick_y < -100);
    assert((pad.button & B_BUTTON) && !(pad.button & (A_BUTTON | D_CBUTTONS)));

    // Leaving modern mode restores classic merging and right-stick C buttons.
    modern = 0;
    neutral(one); neutral(two);
    axis(one, SDL_CONTROLLER_AXIS_LEFTX, 24576);
    button(one, SDL_CONTROLLER_BUTTON_A, 1);
    axis(two, SDL_CONTROLLER_AXIS_RIGHTY, -24576);
    button(two, SDL_CONTROLLER_BUTTON_X, 1);
    pad = read_pad();
    assert(pad.stick_x == 96 && pad.ext_stick_y == 96);
    assert((pad.button & (A_BUTTON | B_BUTTON | U_CBUTTONS)) == (A_BUTTON | B_BUTTON | U_CBUTTONS));
    detach(one); detach(two);
    pad = read_pad();
    assert(pad.button == 0 && pad.stick_x == 0 && pad.stick_y == 0);
    controller_rumble_play(0.5f, 0.01f);
    controller_rumble_stop();
    controller_shutdown();
    SDL_Quit();
    puts("Passed: two simultaneous SDL gamepads, neutral/strongest-stick handling, Mario/Lakitu isolation, keyboard fallback, stable disconnect/reconnect roles, coherent modern-controller ownership/takeover and classic restoration.");
    return 0;
}
'''

with tempfile.TemporaryDirectory(prefix='sm64-gamepads-') as folder:
    source = Path(folder)/'gamepads.c'
    binary = Path(folder)/'gamepads'
    source.write_text(SOURCE)
    sdl_flags = shlex.split(subprocess.check_output(['sdl2-config', '--cflags', '--libs'], text=True))
    sdl_prefix = Path(subprocess.check_output(['sdl2-config', '--prefix'], text=True).strip())
    subprocess.run([os.environ.get('CC', 'cc'), '-std=c99',
                    '-D_LANGUAGE_C', '-DVERSION_US', '-DNON_MATCHING', '-DAVOID_UB',
                    '-DCAPI_SDL2', '-DBETTERCAMERA',
                    '-Iinclude', '-Isrc', '-I.', '-Ibuild/us_pc', '-I'+str(sdl_prefix/'include'),
                    str(source), '-lm', *sdl_flags, '-o', str(binary)], cwd=ROOT, check=True)
    subprocess.run([str(binary)], check=True, env={**os.environ, 'SDL_AUDIODRIVER': 'dummy'})
