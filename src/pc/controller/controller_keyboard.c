#include <stdbool.h>
#include <ultra64.h>

#include "controller_api.h"

#ifdef TARGET_WEB
#include "controller_emscripten_keyboard.h"
#endif

#include "../configfile.h"
#include "controller_keyboard.h"
#include "menu/historical_menu.h"

static int keyboard_buttons_down;
static int keyboard_shared_buttons_down;

// These are physical scancodes, independent of the player's saved bindings.
// In the shared slide, the keyboard belongs to Lakitu and the gamepad to Mario.
static int keyboard_shared_scancode(int scancode) {
    switch (scancode) {
        case 0x014B: return L_CBUTTONS; // Left arrow
        case 0x014D: return R_CBUTTONS; // Right arrow
        case 0x0150: return D_CBUTTONS; // Down arrow
        case 0x002A: return L_TRIG; // Left Shift: facilitator shortcuts only
        case 0x0036: return R_TRIG; // Right Shift
        case 0x0039: return START_BUTTON; // Space
        case 0x0033: return B_BUTTON; // Comma
        default: return 0;
    }
}

#define MAX_KEYBINDS 64
static int keyboard_mapping[MAX_KEYBINDS][2];
static int num_keybinds = 0;

static u32 keyboard_lastkey = VK_INVALID;

static int keyboard_map_scancode(int scancode) {
    int ret = 0;
    for (int i = 0; i < num_keybinds; i++) {
        if (keyboard_mapping[i][0] == scancode) {
            ret |= keyboard_mapping[i][1];
        }
    }
    return ret;
}

bool keyboard_on_key_down(int scancode) {
    int mapped = keyboard_map_scancode(scancode);
    keyboard_buttons_down |= mapped;
    keyboard_shared_buttons_down |= keyboard_shared_scancode(scancode);
    keyboard_lastkey = scancode;
    return mapped != 0 || (historical_split_controls_enabled() && keyboard_shared_scancode(scancode));
}

bool keyboard_on_key_up(int scancode) {
    int mapped = keyboard_map_scancode(scancode);
    keyboard_buttons_down &= ~mapped;
    keyboard_shared_buttons_down &= ~keyboard_shared_scancode(scancode);
    if (keyboard_lastkey == (u32) scancode)
        keyboard_lastkey = VK_INVALID;
    return mapped != 0 || (historical_split_controls_enabled() && keyboard_shared_scancode(scancode));
}

void keyboard_on_all_keys_up(void) {
    keyboard_buttons_down = 0;
    keyboard_shared_buttons_down = 0;
}

static void keyboard_add_binds(int mask, unsigned int *scancode) {
    for (int i = 0; i < MAX_BINDS && num_keybinds < MAX_KEYBINDS; ++i) {
        if (scancode[i] < VK_BASE_KEYBOARD + VK_SIZE) {
            keyboard_mapping[num_keybinds][0] = scancode[i];
            keyboard_mapping[num_keybinds][1] = mask;
            num_keybinds++;
        }
    }
}

static void keyboard_bindkeys(void) {
    bzero(keyboard_mapping, sizeof(keyboard_mapping));
    num_keybinds = 0;

    keyboard_add_binds(STICK_UP,     configKeyStickUp);
    keyboard_add_binds(STICK_LEFT,   configKeyStickLeft);
    keyboard_add_binds(STICK_DOWN,   configKeyStickDown);
    keyboard_add_binds(STICK_RIGHT,  configKeyStickRight);
    keyboard_add_binds(A_BUTTON,     configKeyA);
    keyboard_add_binds(B_BUTTON,     configKeyB);
    keyboard_add_binds(Z_TRIG,       configKeyZ);
    keyboard_add_binds(U_CBUTTONS,   configKeyCUp);
    keyboard_add_binds(L_CBUTTONS,   configKeyCLeft);
    keyboard_add_binds(D_CBUTTONS,   configKeyCDown);
    keyboard_add_binds(R_CBUTTONS,   configKeyCRight);
    keyboard_add_binds(L_TRIG,       configKeyL);
    keyboard_add_binds(R_TRIG,       configKeyR);
    keyboard_add_binds(START_BUTTON, configKeyStart);
}

static void keyboard_init(void) {
    keyboard_bindkeys();

#ifdef TARGET_WEB
    controller_emscripten_keyboard_init();
#endif
}

static void keyboard_read(OSContPad *pad) {
    if (historical_split_controls_enabled()) {
        const u16 leave = L_TRIG | R_TRIG | START_BUTTON;
        const u16 restart = L_TRIG | B_BUTTON;
        if ((keyboard_shared_buttons_down & leave) == leave) {
            pad->button |= leave;
        } else if ((keyboard_shared_buttons_down & restart) == restart) {
            pad->button |= restart;
        } else {
            pad->button |= keyboard_shared_buttons_down & (L_CBUTTONS | R_CBUTTONS | D_CBUTTONS);
        }
        return;
    }
    pad->button |= keyboard_buttons_down;
    const u32 xstick = keyboard_buttons_down & STICK_XMASK;
    const u32 ystick = keyboard_buttons_down & STICK_YMASK;
    if (xstick == STICK_LEFT)
        pad->stick_x = -128;
    else if (xstick == STICK_RIGHT)
        pad->stick_x = 127;
    if (ystick == STICK_DOWN)
        pad->stick_y = -128;
    else if (ystick == STICK_UP)
        pad->stick_y = 127;
}

static u32 keyboard_rawkey(void) {
    const u32 ret = keyboard_lastkey;
    keyboard_lastkey = VK_INVALID;
    return ret;
}

static void keyboard_shutdown(void) {
}

struct ControllerAPI controller_keyboard = {
    VK_BASE_KEYBOARD,
    keyboard_init,
    keyboard_read,
    keyboard_rawkey,
    NULL,
    NULL,
    keyboard_bindkeys,
    keyboard_shutdown
};
