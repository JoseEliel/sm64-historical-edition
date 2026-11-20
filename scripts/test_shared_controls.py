#!/usr/bin/env python3
"""Check the real input merger with simulated gamepad and keyboard backends."""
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

static s8 split = 1;
s8 historical_split_controls_enabled(void) { return split; }
unsigned int configRumbleStrength;

// Compile the production merger, with only physical devices replaced below.
#include "src/pc/controller/controller_entry_point.c"

static OSContPad gamepad, keyboard;
static void no_input(OSContPad *pad) { (void)pad; }
static void gamepad_read(OSContPad *pad) { *pad = gamepad; }
static void keyboard_read(OSContPad *pad) {
    pad->button |= keyboard.button;
    if (keyboard.stick_x) pad->stick_x = keyboard.stick_x;
    if (keyboard.stick_y) pad->stick_y = keyboard.stick_y;
}
struct ControllerAPI controller_recorded_tas = { .read = no_input };
struct ControllerAPI controller_sdl = { .read = gamepad_read };
u16 controller_sdl_camera_buttons(void) { return 0; }
struct ControllerAPI controller_keyboard = { .read = keyboard_read };

int main(void) {
    OSContPad result;
    const u16 camera = U_CBUTTONS | D_CBUTTONS | L_CBUTTONS | R_CBUTTONS;
    const u16 leave = L_TRIG | R_TRIG | START_BUTTON;

    // Both operators act at once. Only the gamepad may move/jump, only the
    // keyboard may request a camera view; right-stick camera input is removed.
    gamepad = (OSContPad){ .button = A_BUTTON | R_CBUTTONS | R_TRIG,
                          .stick_x = 40, .stick_y = 60,
                          .ext_stick_x = 90, .ext_stick_y = -90 };
    keyboard = (OSContPad){ .button = B_BUTTON | L_CBUTTONS,
                           .stick_x = -128, .stick_y = -128 };
    osContGetReadData(&result);
    assert(result.button == (A_BUTTON | L_CBUTTONS));
    assert(result.stick_x == 40 && result.stick_y == 60);
    assert(result.ext_stick_x == 0 && result.ext_stick_y == 0);

    // Keyboard Mario keys alone must not move him or trigger actions.
    gamepad = (OSContPad){0};
    keyboard = (OSContPad){ .button = A_BUTTON | B_BUTTON | Z_TRIG | START_BUTTON,
                           .stick_x = 127, .stick_y = 127 };
    osContGetReadData(&result);
    assert(result.button == 0 && result.stick_x == 0 && result.stick_y == 0);

    // Rotate and distance requests remain available, but first-person look and
    // camera-mode switching must not hand view control back to Mario's stick.
    keyboard = (OSContPad){ .button = camera | R_TRIG };
    osContGetReadData(&result);
    assert(result.button == (L_CBUTTONS | R_CBUTTONS | D_CBUTTONS));

    // Either operator can return to the slides. Incomplete gamepad R is blocked.
    keyboard = (OSContPad){ .button = leave };
    osContGetReadData(&result); assert(result.button == leave);
    keyboard = (OSContPad){0}; gamepad = (OSContPad){ .button = leave };
    osContGetReadData(&result); assert(result.button == leave);
    gamepad.button = R_TRIG;
    osContGetReadData(&result); assert(result.button == 0);

    // Keyboard reset remains possible without enabling keyboard punching.
    gamepad = (OSContPad){0}; keyboard = (OSContPad){ .button = L_TRIG | B_BUTTON };
    osContGetReadData(&result); assert(result.button == (L_TRIG | B_BUTTON));
    keyboard.button = B_BUTTON;
    osContGetReadData(&result); assert(result.button == 0);

    // Lesson navigation / other scenes keep the original device precedence.
    split = 0;
    gamepad = (OSContPad){ .button = R_CBUTTONS, .stick_x = 50,
                          .ext_stick_x = 100 };
    keyboard = (OSContPad){ .button = A_BUTTON, .stick_x = -128 };
    osContGetReadData(&result);
    assert(result.button == (R_CBUTTONS | A_BUTTON));
    assert(result.stick_x == -128 && result.ext_stick_x == 100);
    puts("Passed: independent Mario/Lakitu input, camera ownership, lesson chords and normal input restoration.");
}
'''

with tempfile.TemporaryDirectory(prefix='sm64-shared-controls-') as folder:
    source = Path(folder)/'shared_controls.c'
    binary = Path(folder)/'shared_controls'
    source.write_text(SOURCE)
    subprocess.run([os.environ.get('CC', 'cc'), '-std=c99',
                    '-D_LANGUAGE_C', '-DVERSION_US', '-DNON_MATCHING', '-DAVOID_UB',
                    '-DCAPI_SDL2', '-Iinclude', '-Isrc', '-I.', '-Ibuild/us_pc',
                    str(source), '-o', str(binary)], cwd=ROOT, check=True)
    subprocess.run([str(binary)], check=True)
