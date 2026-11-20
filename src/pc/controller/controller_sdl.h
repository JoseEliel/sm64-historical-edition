#ifndef CONTROLLER_SDL_H
#define CONTROLLER_SDL_H

#include "controller_api.h"

#define VK_BASE_SDL_GAMEPAD 0x1000

extern struct ControllerAPI controller_sdl;

#ifdef CAPI_SDL2
// Camera-only input from the second gamepad in the shared historical activity.
u16 controller_sdl_camera_buttons(void);
#endif

#endif
