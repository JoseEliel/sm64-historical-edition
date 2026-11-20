#ifndef HISTORICAL_MENU_H
#define HISTORICAL_MENU_H

#include <PR/ultratypes.h>

extern s8 gHistoricalMode;

enum HistoricalExperiment {
    HISTORICAL_EXPERIMENT_NONE,
    HISTORICAL_EXPERIMENT_SPLIT,
    HISTORICAL_EXPERIMENT_SHADOW,
    HISTORICAL_EXPERIMENT_MODERN,
};

enum HistoricalCheckpoint {
    HISTORICAL_CHECKPOINT_NONE,
    HISTORICAL_CHECKPOINT_CASTLE_START,
    HISTORICAL_CHECKPOINT_SECRET_SLIDE,
    HISTORICAL_CHECKPOINT_BOB_START,
    HISTORICAL_CHECKPOINT_BITDW_SHADOW,
};

s32 historical_intro_update(void);
void historical_render_overlay(void);
const char *historical_get_texture(void);
s32 historical_update_scene(void);
void historical_open_menu(void);
void historical_level_ready(void);
s8 historical_is_presenting(void);
s8 historical_tank_controls_enabled(void);
s8 historical_split_controls_enabled(void);
s8 historical_shadow_experiment_enabled(void);
s8 historical_modern_controls_enabled(void);
s8 historical_mario_shadow_hidden(void);
void historical_toggle_shadow(void);
s8 historical_get_checkpoint(s16 pos[3], s16 angle[3]);
s8 historical_reset_scene(void);

#endif
