#!/usr/bin/env python3
"""Exercise real keyboard scancodes and the real merger with remapped bindings."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = r'''
#include <assert.h>
#include <stdio.h>
#include "sm64.h"
#include "pc/controller/controller_api.h"
#include "pc/configfile.h"

static s8 split = TRUE;
s8 historical_split_controls_enabled(void) { return split; }
unsigned int configRumbleStrength;
#define BIND(name, key) unsigned int name[MAX_BINDS] = { key, VK_INVALID, VK_INVALID }
// Deliberately conflicting preferences: arrow keys move Mario and jump,
// WASD controls the camera, and Shift/Space aren't mapped to lesson shortcuts.
BIND(configKeyStickLeft, 0x014B);
BIND(configKeyStickRight, 0x014D);
BIND(configKeyStickDown, 0x0150);
BIND(configKeyStickUp, 0x0148);
BIND(configKeyA, 0x014B);
BIND(configKeyB, 0x014D);
BIND(configKeyZ, 0x0150);
BIND(configKeyCLeft, 0x001E);
BIND(configKeyCRight, 0x0020);
BIND(configKeyCDown, 0x001F);
BIND(configKeyCUp, 0x0011);
BIND(configKeyL, 0x000B);
BIND(configKeyR, 0x000C);
BIND(configKeyStart, 0x001C);

#include "src/pc/controller/controller_keyboard.c"
#include "src/pc/controller/controller_entry_point.c"
static OSContPad gamepad;
static void no_input(OSContPad *pad) { (void)pad; }
static void gamepad_read(OSContPad *pad) { *pad = gamepad; }
struct ControllerAPI controller_recorded_tas = { .read = no_input };
struct ControllerAPI controller_sdl = { .read = gamepad_read };
u16 controller_sdl_camera_buttons(void) { return 0; }

int main(void) {
    OSContPad result;
    controller_keyboard.init();
    int keys[] = {0x014B, 0x014D, 0x0150, 0x0148, 0x001E, 0x0020, 0x001F, 0x0011};
    u16 buttons[] = {L_CBUTTONS, R_CBUTTONS, D_CBUTTONS, 0, 0, 0, 0, 0};
    for (unsigned i = 0; i < sizeof(keys)/sizeof(keys[0]); i++) {
        gamepad = (OSContPad){ .button = A_BUTTON | R_CBUTTONS | R_TRIG,
                              .stick_x = 36, .stick_y = -54,
                              .ext_stick_x = 80, .ext_stick_y = -90 };
        keyboard_on_key_down(keys[i]);
        osContGetReadData(&result);
        assert(result.button == (A_BUTTON | buttons[i]));
        assert(result.stick_x == 36 && result.stick_y == -54);
        assert(result.ext_stick_x == 0 && result.ext_stick_y == 0);
        gamepad = (OSContPad){0};
        osContGetReadData(&result);
        assert(result.button == buttons[i] && result.stick_x == 0 && result.stick_y == 0);
        keyboard_on_key_up(keys[i]);
        osContGetReadData(&result);
        assert(result.button == 0 && result.stick_x == 0 && result.stick_y == 0);
    }

    // Facilitator chords work even with custom bindings, but single keys don't
    // punch, pause, move Mario, or enter a camera mode that uses his stick.
    int shortcutKeys[] = {0x002A, 0x0036, 0x0039, 0x0033};
    for (unsigned i = 0; i < sizeof(shortcutKeys)/sizeof(shortcutKeys[0]); i++) {
        keyboard_on_key_down(shortcutKeys[i]);
        osContGetReadData(&result); assert(result.button == 0);
        keyboard_on_all_keys_up();
    }
    keyboard_on_key_down(0x002A); keyboard_on_key_down(0x0033);
    osContGetReadData(&result); assert(result.button == (L_TRIG | B_BUTTON));
    keyboard_on_all_keys_up();
    keyboard_on_key_down(0x002A); keyboard_on_key_down(0x0036); keyboard_on_key_down(0x0039);
    osContGetReadData(&result); assert(result.button == (L_TRIG | R_TRIG | START_BUTTON));
    keyboard_on_all_keys_up();
    osContGetReadData(&result); assert(result.button == 0);

    // Leaving the experiment immediately restores the user's own key map.
    keyboard_on_key_down(0x014B);
    split = FALSE;
    osContGetReadData(&result);
    assert(result.stick_x == -128 && result.button == A_BUTTON);
    keyboard_on_key_up(0x014B);
    keyboard_on_key_down(0x001E);
    osContGetReadData(&result); assert(result.button == L_CBUTTONS && result.stick_x == 0);
    split = TRUE;
    osContGetReadData(&result); assert(result.button == 0);
    keyboard_on_all_keys_up();
    puts("Passed: physical arrows, conflicting saved bindings, independent simultaneous inputs, releases, shortcuts and normal restoration.");
}
'''

with tempfile.TemporaryDirectory(prefix='sm64-shared-keyboard-') as folder:
    source = Path(folder)/'shared_keyboard.c'
    binary = Path(folder)/'shared_keyboard'
    source.write_text(SOURCE)
    subprocess.run([os.environ.get('CC', 'cc'), '-std=c99',
                    '-D_LANGUAGE_C', '-DVERSION_US', '-DNON_MATCHING', '-DAVOID_UB',
                    '-DCAPI_SDL2', '-Iinclude', '-Isrc', '-I.', '-Ibuild/us_pc',
                    str(source), '-o', str(binary)], cwd=ROOT, check=True)
    subprocess.run([str(binary)], check=True)
