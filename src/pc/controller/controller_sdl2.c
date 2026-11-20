#ifdef CAPI_SDL2

#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#include <SDL2/SDL.h>

// Analog camera movement by Pathétique (github.com/vrmiguel), y0shin and Mors
// Contribute or communicate bugs at github.com/vrmiguel/sm64-analog-camera

#include <ultra64.h>

#include "controller_api.h"
#include "controller_sdl.h"
#include "../configfile.h"
#include "../platform.h"
#include "../fs/fs.h"

#include "game/level_update.h"
#include "menu/historical_menu.h"

// mouse buttons are also in the controller namespace (why), just offset 0x100
#define VK_OFS_SDL_MOUSE 0x0100
#define VK_BASE_SDL_MOUSE (VK_BASE_SDL_GAMEPAD + VK_OFS_SDL_MOUSE)
#define MAX_JOYBINDS 32
#define MAX_MOUSEBUTTONS 8 // arbitrary
#define MAX_JOYBUTTONS 32  // arbitrary; includes virtual keys for triggers
#define MAX_GAMEPADS 2
#define AXIS_THRESHOLD (30 * 256)

int mouse_x;
int mouse_y;

#ifdef BETTERCAMERA
extern u8 newcam_mouse;
#endif

static bool init_ok;
static bool haptics_enabled;
struct SDLGamepad {
    SDL_GameController *controller;
    SDL_Haptic *haptic;
    SDL_JoystickID instance;
    bool buttons[MAX_JOYBUTTONS];
};

static struct SDLGamepad gamepads[MAX_GAMEPADS];
static int active_gamepad;
static u16 camera_buttons;

static u32 num_joy_binds = 0;
static u32 num_mouse_binds = 0;
static u32 joy_binds[MAX_JOYBINDS][2];
static u32 mouse_binds[MAX_JOYBINDS][2];

static u32 mouse_buttons = 0;
static u32 last_mouse = VK_INVALID;
static u32 last_joybutton = VK_INVALID;

static inline void controller_add_binds(const u32 mask, const u32 *btns) {
    for (u32 i = 0; i < MAX_BINDS; ++i) {
        if (btns[i] > VK_BASE_SDL_MOUSE && btns[i] < VK_BASE_SDL_MOUSE + MAX_MOUSEBUTTONS) {
            if (num_mouse_binds < MAX_JOYBINDS) {
                mouse_binds[num_mouse_binds][0] = btns[i] - VK_BASE_SDL_MOUSE;
                mouse_binds[num_mouse_binds][1] = mask;
                ++num_mouse_binds;
            }
        } else if (btns[i] >= VK_BASE_SDL_GAMEPAD && btns[i] < VK_BASE_SDL_GAMEPAD + MAX_JOYBUTTONS) {
            if (num_joy_binds < MAX_JOYBINDS) {
                joy_binds[num_joy_binds][0] = btns[i] - VK_BASE_SDL_GAMEPAD;
                joy_binds[num_joy_binds][1] = mask;
                ++num_joy_binds;
            }
        }
    }
}

static void controller_sdl_bind(void) {
    bzero(joy_binds, sizeof(joy_binds));
    bzero(mouse_binds, sizeof(mouse_binds));
    num_joy_binds = 0;
    num_mouse_binds = 0;

    controller_add_binds(A_BUTTON,     configKeyA);
    controller_add_binds(B_BUTTON,     configKeyB);
    controller_add_binds(Z_TRIG,       configKeyZ);
    controller_add_binds(STICK_UP,     configKeyStickUp);
    controller_add_binds(STICK_LEFT,   configKeyStickLeft);
    controller_add_binds(STICK_DOWN,   configKeyStickDown);
    controller_add_binds(STICK_RIGHT,  configKeyStickRight);
    controller_add_binds(U_CBUTTONS,   configKeyCUp);
    controller_add_binds(L_CBUTTONS,   configKeyCLeft);
    controller_add_binds(D_CBUTTONS,   configKeyCDown);
    controller_add_binds(R_CBUTTONS,   configKeyCRight);
    controller_add_binds(L_TRIG,       configKeyL);
    controller_add_binds(R_TRIG,       configKeyR);
    controller_add_binds(START_BUTTON, configKeyStart);
}

static void controller_sdl_init(void) {
    // try loading an external gamecontroller mapping file
    uint64_t gcsize = 0;
    void *gcdata = fs_load_file("gamecontrollerdb.txt", &gcsize);
    if (gcdata && gcsize) {
        SDL_RWops *rw = SDL_RWFromConstMem(gcdata, gcsize);
        if (rw) {
            int nummaps = SDL_GameControllerAddMappingsFromRW(rw, SDL_TRUE);
            if (nummaps >= 0)
                printf("loaded %d controller mappings from 'gamecontrollerdb.txt'\n", nummaps);
        }
        free(gcdata);
    }

    if (SDL_Init(SDL_INIT_GAMECONTROLLER | SDL_INIT_EVENTS) != 0) {
        fprintf(stderr, "SDL init error: %s\n", SDL_GetError());
        return;
    }

    haptics_enabled = (SDL_InitSubSystem(SDL_INIT_HAPTIC) == 0);

#ifdef BETTERCAMERA
    if (newcam_mouse == 1)
        SDL_SetRelativeMouseMode(SDL_TRUE);
#endif

    SDL_GetRelativeMouseState(&mouse_x, &mouse_y);

    controller_sdl_bind();

    init_ok = true;
}

static SDL_Haptic *controller_sdl_init_haptics(SDL_GameController *controller) {
    if (!haptics_enabled) return NULL;

    SDL_Haptic *hap = SDL_HapticOpenFromJoystick(SDL_GameControllerGetJoystick(controller));
    if (!hap) return NULL;

    if (SDL_HapticRumbleSupported(hap) != SDL_TRUE) {
        SDL_HapticClose(hap);
        return NULL;
    }

    if (SDL_HapticRumbleInit(hap) != 0) {
        SDL_HapticClose(hap);
        return NULL;
    }

    printf("controller %s has haptics support, rumble enabled\n", SDL_GameControllerName(controller));
    return hap;
}

static void controller_sdl_stop_gamepad(struct SDLGamepad *gamepad) {
    if (!gamepad->controller || !SDL_GameControllerGetAttached(gamepad->controller)) return;
    if (gamepad->haptic) {
        SDL_HapticRumbleStop(gamepad->haptic);
    } else {
#if SDL_VERSION_ATLEAST(2,0,18)
        if (SDL_GameControllerHasRumble(gamepad->controller)) {
            SDL_GameControllerRumble(gamepad->controller, 0, 0, 0);
        }
#endif
    }
}

static void controller_sdl_close_gamepad(struct SDLGamepad *gamepad) {
    controller_sdl_stop_gamepad(gamepad);
    if (gamepad->haptic) SDL_HapticClose(gamepad->haptic);
    if (gamepad->controller) SDL_GameControllerClose(gamepad->controller);
    memset(gamepad, 0, sizeof(*gamepad));
}

static void controller_sdl_refresh_gamepads(void) {
    for (int slot = 0; slot < MAX_GAMEPADS; ++slot) {
        if (gamepads[slot].controller && !SDL_GameControllerGetAttached(gamepads[slot].controller)) {
            controller_sdl_close_gamepad(&gamepads[slot]);
        }
    }

    // Keep attached handles in their slots even when SDL device indices change.
    // Disconnecting Mario must never turn the camera operator into Mario.
    for (int device = 0; device < SDL_NumJoysticks(); ++device) {
        if (!SDL_IsGameController(device)) continue;
        SDL_JoystickID instance = SDL_JoystickGetDeviceInstanceID(device);
        if (instance < 0) continue;
        int empty = -1;
        bool opened = false;
        for (int slot = 0; slot < MAX_GAMEPADS; ++slot) {
            if (gamepads[slot].controller) {
                if (gamepads[slot].instance == instance) opened = true;
            } else if (empty < 0) {
                empty = slot;
            }
        }
        if (opened || empty < 0) continue;
        SDL_GameController *controller = SDL_GameControllerOpen(device);
        if (!controller) continue;
        gamepads[empty].controller = controller;
        gamepads[empty].instance = instance;
        gamepads[empty].haptic = controller_sdl_init_haptics(controller);
        printf("controller %d connected: %s\n", empty + 1, SDL_GameControllerName(controller));
    }
}

static void update_button(struct SDLGamepad *gamepad, const int i, const bool down) {
    if (!gamepad->buttons[i] && down) last_joybutton = i;
    gamepad->buttons[i] = down;
}

u16 controller_sdl_camera_buttons(void) {
    return historical_split_controls_enabled() ? camera_buttons : 0;
}

static void controller_sdl_read(OSContPad *pad) {
    camera_buttons = 0;
    if (!init_ok) return;
    const bool split = historical_split_controls_enabled();
    const bool modern = !split && historical_modern_controls_enabled();
    OSContPad modern_inputs[MAX_GAMEPADS] = { 0 };

#ifdef BETTERCAMERA
    if (newcam_mouse == 1 && sCurrPlayMode != 2)
        SDL_SetRelativeMouseMode(SDL_TRUE);
    else
        SDL_SetRelativeMouseMode(SDL_FALSE);
#endif

    u32 mouse = SDL_GetRelativeMouseState(&mouse_x, &mouse_y);
    if (!split) {
        for (u32 i = 0; i < num_mouse_binds; ++i)
            if (mouse & SDL_BUTTON(mouse_binds[i][0]))
                pad->button |= mouse_binds[i][1];
    }
    last_mouse = (mouse_buttons ^ mouse) & mouse;
    mouse_buttons = mouse;

    SDL_GameControllerUpdate();
    controller_sdl_refresh_gamepads();

    u32 strongest_left = 0;
    u32 strongest_right = 0;
    int next_active = split ? 0 : active_gamepad;
    bool button_activity = false;
    const u32 deadzone = configStickDeadzone * DEADZONE_STEP;
    const u32 deadzone_sq = deadzone * deadzone;

    for (int slot = 0; slot < MAX_GAMEPADS; ++slot) {
        struct SDLGamepad *gamepad = &gamepads[slot];
        SDL_GameController *controller = gamepad->controller;
        if (!controller) continue;

        int16_t leftx = SDL_GameControllerGetAxis(controller, SDL_CONTROLLER_AXIS_LEFTX);
        int16_t lefty = SDL_GameControllerGetAxis(controller, SDL_CONTROLLER_AXIS_LEFTY);
        int16_t rightx = SDL_GameControllerGetAxis(controller, SDL_CONTROLLER_AXIS_RIGHTX);
        int16_t righty = SDL_GameControllerGetAxis(controller, SDL_CONTROLLER_AXIS_RIGHTY);
#ifdef TARGET_WEB
        // Firefox can overflow its positive Y endpoint into -32768.
        if (lefty == -32768) lefty = 32767;
        if (righty == -32768) righty = 32767;
#endif
        for (u32 i = 0; i < SDL_CONTROLLER_BUTTON_MAX && i < MAX_JOYBUTTONS; ++i) {
            update_button(gamepad, i, SDL_GameControllerGetButton(controller, i));
        }
        update_button(gamepad, VK_LTRIGGER - VK_BASE_SDL_GAMEPAD,
                      SDL_GameControllerGetAxis(controller, SDL_CONTROLLER_AXIS_TRIGGERLEFT) > AXIS_THRESHOLD);
        update_button(gamepad, VK_RTRIGGER - VK_BASE_SDL_GAMEPAD,
                      SDL_GameControllerGetAxis(controller, SDL_CONTROLLER_AXIS_TRIGGERRIGHT) > AXIS_THRESHOLD);

        // The second physical pad is exclusively Lakitu during the shared slide.
        // Bypass saved bindings so jump, movement and lesson shortcuts cannot leak.
        if (split && slot == 1) {
            if (gamepad->buttons[SDL_CONTROLLER_BUTTON_DPAD_LEFT] || leftx < -0x4000 || rightx < -0x4000)
                camera_buttons |= L_CBUTTONS;
            if (gamepad->buttons[SDL_CONTROLLER_BUTTON_DPAD_RIGHT] || leftx > 0x4000 || rightx > 0x4000)
                camera_buttons |= R_CBUTTONS;
            if (gamepad->buttons[SDL_CONTROLLER_BUTTON_DPAD_DOWN] || lefty > 0x4000 || righty > 0x4000)
                camera_buttons |= D_CBUTTONS;
            continue;
        }

        u32 buttons_down = 0;
        for (u32 i = 0; i < num_joy_binds; ++i)
            if (gamepad->buttons[joy_binds[i][0]]) buttons_down |= joy_binds[i][1];
        OSContPad input = { 0 };
        input.button = buttons_down;
        if (gamepad->buttons[SDL_CONTROLLER_BUTTON_DPAD_LEFT]) input.button |= L_JPAD;
        if (gamepad->buttons[SDL_CONTROLLER_BUTTON_DPAD_RIGHT]) input.button |= R_JPAD;
        if (gamepad->buttons[SDL_CONTROLLER_BUTTON_DPAD_UP]) input.button |= U_JPAD;
        if (gamepad->buttons[SDL_CONTROLLER_BUTTON_DPAD_DOWN]) input.button |= D_JPAD;

        const u32 xstick = buttons_down & STICK_XMASK;
        const u32 ystick = buttons_down & STICK_YMASK;
        if (xstick == STICK_LEFT) input.stick_x = -128;
        else if (xstick == STICK_RIGHT) input.stick_x = 127;
        if (ystick == STICK_DOWN) input.stick_y = -128;
        else if (ystick == STICK_UP) input.stick_y = 127;

        if (!modern) {
            if (rightx < -0x4000) input.button |= L_CBUTTONS;
            if (rightx > 0x4000) input.button |= R_CBUTTONS;
            if (righty < -0x4000) input.button |= U_CBUTTONS;
            if (righty > 0x4000) input.button |= D_CBUTTONS;
        }

        u32 magnitude_sq = (u32)(leftx * leftx) + (u32)(lefty * lefty);
        if (magnitude_sq > deadzone_sq) {
            input.stick_x = leftx / 0x100;
            int stick_y = -lefty / 0x100;
            input.stick_y = stick_y == 128 ? 127 : stick_y;
        }
        magnitude_sq = (u32)(rightx * rightx) + (u32)(righty * righty);
        if (magnitude_sq > deadzone_sq) {
            input.ext_stick_x = rightx / 0x100;
            int stick_y = -righty / 0x100;
            input.ext_stick_y = stick_y == 128 ? 127 : stick_y;
        }

        if (modern) {
            modern_inputs[slot] = input;
            continue;
        }

        pad->button |= input.button;
        // Select a complete stick vector; an idle controller never cancels its partner.
        magnitude_sq = input.stick_x * input.stick_x + input.stick_y * input.stick_y;
        if (magnitude_sq > strongest_left) {
            strongest_left = magnitude_sq;
            pad->stick_x = input.stick_x;
            pad->stick_y = input.stick_y;
            next_active = slot;
        } else if (!strongest_left && input.button && !button_activity) {
            next_active = slot;
            button_activity = true;
        }
        magnitude_sq = input.ext_stick_x * input.ext_stick_x + input.ext_stick_y * input.ext_stick_y;
        if (magnitude_sq > strongest_right) {
            strongest_right = magnitude_sq;
            pad->ext_stick_x = input.ext_stick_x;
            pad->ext_stick_y = input.ext_stick_y;
        }
    }
    if (modern) {
        // Both sticks and buttons travel together when a student takes over.
        // Keep the current owner while active; a stronger competing stick must
        // never turn this single-player demonstration into split controls.
        OSContPad *owner = &modern_inputs[active_gamepad];
        if (!owner->button && !owner->stick_x && !owner->stick_y
            && !owner->ext_stick_x && !owner->ext_stick_y) {
            for (int slot = 0; slot < MAX_GAMEPADS; ++slot) {
                OSContPad *candidate = &modern_inputs[slot];
                if (candidate->button || candidate->stick_x || candidate->stick_y
                    || candidate->ext_stick_x || candidate->ext_stick_y) {
                    next_active = slot;
                    break;
                }
                if (!gamepads[next_active].controller && gamepads[slot].controller) next_active = slot;
            }
        }
        owner = &modern_inputs[next_active];
        pad->button |= owner->button;
        pad->stick_x = owner->stick_x;
        pad->stick_y = owner->stick_y;
        pad->ext_stick_x = owner->ext_stick_x;
        pad->ext_stick_y = owner->ext_stick_y;
    }
    if (next_active != active_gamepad) {
        controller_sdl_stop_gamepad(&gamepads[active_gamepad]);
        active_gamepad = next_active;
    }
}

static void controller_sdl_rumble_play(f32 strength, f32 length) {
    struct SDLGamepad *gamepad = &gamepads[historical_split_controls_enabled() ? 0 : active_gamepad];
    if (!gamepad->controller || !SDL_GameControllerGetAttached(gamepad->controller)) return;
    if (strength < 0.f) strength = 0.f;
    if (strength > 1.f) strength = 1.f;
    if (length < 0.f) length = 0.f;
    if (gamepad->haptic) {
        SDL_HapticRumblePlay(gamepad->haptic, strength, (u32)(length * 1000.0f));
    } else {
#if SDL_VERSION_ATLEAST(2,0,18)
        uint16_t scaled_strength = strength * 65535.f;
        if (SDL_GameControllerHasRumble(gamepad->controller)) {
            SDL_GameControllerRumble(gamepad->controller, scaled_strength, scaled_strength, (u32)(length * 1000.0f));
        }
#endif
    }
}

static void controller_sdl_rumble_stop(void) {
    for (int slot = 0; slot < MAX_GAMEPADS; ++slot) controller_sdl_stop_gamepad(&gamepads[slot]);
}

static u32 controller_sdl_rawkey(void) {
    if (last_joybutton != VK_INVALID) {
        const u32 ret = last_joybutton;
        last_joybutton = VK_INVALID;
        return ret;
    }

    for (int i = 0; i < MAX_MOUSEBUTTONS; ++i) {
        if (last_mouse & SDL_BUTTON(i)) {
            const u32 ret = VK_OFS_SDL_MOUSE + i;
            last_mouse = 0;
            return ret;
        }
    }
    return VK_INVALID;
}

static void controller_sdl_shutdown(void) {
    for (int slot = 0; slot < MAX_GAMEPADS; ++slot) controller_sdl_close_gamepad(&gamepads[slot]);
    if (SDL_WasInit(SDL_INIT_GAMECONTROLLER)) SDL_QuitSubSystem(SDL_INIT_GAMECONTROLLER);
    if (SDL_WasInit(SDL_INIT_HAPTIC)) SDL_QuitSubSystem(SDL_INIT_HAPTIC);
    camera_buttons = 0;
    active_gamepad = 0;
    last_joybutton = VK_INVALID;
    haptics_enabled = false;
    init_ok = false;
}

struct ControllerAPI controller_sdl = {
    VK_BASE_SDL_GAMEPAD,
    controller_sdl_init,
    controller_sdl_read,
    controller_sdl_rawkey,
    controller_sdl_rumble_play,
    controller_sdl_rumble_stop,
    controller_sdl_bind,
    controller_sdl_shutdown
};

#endif // CAPI_SDL2
