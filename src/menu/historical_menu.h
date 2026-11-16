#ifndef HISTORICAL_MENU_H
#define HISTORICAL_MENU_H

#include <PR/ultratypes.h>

extern s8 gHistoricalMode;

s32 historical_intro_update(void);
void historical_render_overlay(void);
const char *historical_get_texture(void);
s32 historical_update_scene(void);
void historical_open_menu(void);
void historical_level_ready(void);
s8 historical_is_presenting(void);
s8 historical_tank_controls_enabled(void);

#endif
