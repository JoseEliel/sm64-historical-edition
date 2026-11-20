#include <PR/ultratypes.h>
#include "audio/external.h"
#include "game/area.h"
#include "game/game_init.h"
#include "game/main.h"
#include "game/level_update.h"
#ifdef BETTERCAMERA
#include "game/bettercamera.h"
#endif
#include "level_table.h"
#include "sm64.h"
#include "historical_menu.h"

struct HistoricalSlide {
    const char *title;
    const char *scene;
    s16 level;
    u8 chapter;
    u8 tankControls;
    u8 experiment;
    u8 checkpoint;
    const char *page;
    const char *play;
    const char *playHidden;
};
#include "historical_content.inc.h"

s8 gHistoricalMode = FALSE;
static s32 sHistoricalSlide = 0;
static s8 sHistoricalMenuVisible = FALSE;
static s16 sSceneWarmup = 0;
static u16 sMenuButtonsDown = 0;
static s8 sCheckpointPending = FALSE;
static s8 sShadowHidden = FALSE;
static s8 sShadowFreshCoursePending = FALSE;

static void historical_select_slide(s32 index) {
    if (index >= 0 && index < HISTORICAL_SLIDE_COUNT && index != sHistoricalSlide) {
        if (sHistoricalSlides[index].checkpoint != sHistoricalSlides[sHistoricalSlide].checkpoint) {
            sCheckpointPending = TRUE;
        }
        sHistoricalSlide = index;
        sShadowHidden = FALSE;
        sShadowFreshCoursePending =
            sHistoricalSlides[index].experiment == HISTORICAL_EXPERIMENT_SHADOW;
        play_sound(SOUND_GENERAL_LEVEL_SELECT_CHANGE, gDefaultSoundArgs);
    }
}

static void historical_change_chapter(s32 direction) {
    s32 target = sHistoricalSlides[sHistoricalSlide].chapter + direction;
    for (s32 i = 0; i < HISTORICAL_SLIDE_COUNT; i++) {
        if (sHistoricalSlides[i].chapter == target) {
            historical_select_slide(i);
            return;
        }
    }
}

static void historical_navigate(u16 pressed) {
    if (pressed & (L_JPAD | L_CBUTTONS)) {
        historical_select_slide(sHistoricalSlide - 1);
    } else if (pressed & (R_JPAD | R_CBUTTONS)) {
        historical_select_slide(sHistoricalSlide + 1);
    } else if (pressed & (U_JPAD | U_CBUTTONS)) {
        historical_change_chapter(-1);
    } else if (pressed & (D_JPAD | D_CBUTTONS)) {
        historical_change_chapter(1);
    }
}

s32 historical_intro_update(void) {
    // Enter the actual scene immediately; the lesson is an overlay within it.
    sHistoricalMenuVisible = TRUE;
    gHistoricalMode = TRUE;
    gDebugLevelSelect = FALSE;
    gCurrSaveFileNum = 4;
    gCurrActNum = 1;
    return sHistoricalSlides[sHistoricalSlide].level;
}

s32 historical_update_scene(void) {
    if (!gHistoricalMode || !sHistoricalMenuVisible) return -1;
    // Level initialization can report a held key as newly pressed again.
    u16 pressed = gPlayer1Controller->buttonPressed & ~sMenuButtonsDown;
    sMenuButtonsDown = gPlayer1Controller->buttonDown;
    historical_navigate(pressed);
    if (sHistoricalSlides[sHistoricalSlide].level != gCurrLevelNum) {
        return sHistoricalSlides[sHistoricalSlide].level;
    }
    if (sCheckpointPending && sSceneWarmup == 0 && !gWarpTransition.isActive) {
        historical_reset_scene();
        sCheckpointPending = FALSE;
    }
    if (pressed & A_BUTTON) {
        // A quick press during the transition must still use the prepared start.
        if (sCheckpointPending) {
            historical_reset_scene();
            sCheckpointPending = FALSE;
        }
        play_sound(SOUND_MENU_STAR_SOUND, gDefaultSoundArgs);
        sHistoricalMenuVisible = FALSE;
        if (sShadowFreshCoursePending) {
            // Presentation warmup already moved the yellow platform. Start the
            // first comparison from the same fresh course as a toggle/retry.
            sShadowFreshCoursePending = FALSE;
            return sHistoricalSlides[sHistoricalSlide].level;
        }
        return 0;
    }
    // Let a newly loaded scene settle while keeping navigation responsive.
    if (sSceneWarmup > 0 || gWarpTransition.isActive) {
        if (sSceneWarmup > 0) sSceneWarmup--;
        gPlayer1Controller->buttonPressed = 0;
        gPlayer1Controller->buttonDown = 0;
        gPlayer1Controller->stickX = gPlayer1Controller->stickY = gPlayer1Controller->stickMag = 0;
        return -1;
    }
    return 0;
}

void historical_open_menu(void) {
    sHistoricalMenuVisible = TRUE;
    sMenuButtonsDown = gPlayer1Controller->buttonDown;
#ifdef BETTERCAMERA
    // Presentation freezes the scene, so restore its historical camera now.
    if (gCurrentArea && gCurrentArea->camera) {
        newcam_update_historical_mode(gCurrentArea->camera);
    }
#endif
}
void historical_level_ready(void) {
    sSceneWarmup = 20;
    sCheckpointPending = historical_is_presenting();
}
s8 historical_is_presenting(void) { return gHistoricalMode && sHistoricalMenuVisible; }

s8 historical_tank_controls_enabled(void) {
    return gHistoricalMode && !sHistoricalMenuVisible
        && gCurrLevelNum == sHistoricalSlides[sHistoricalSlide].level
        && sHistoricalSlides[sHistoricalSlide].tankControls;
}

s8 historical_split_controls_enabled(void) {
    return gHistoricalMode && !sHistoricalMenuVisible
        && gCurrLevelNum == sHistoricalSlides[sHistoricalSlide].level
        && sHistoricalSlides[sHistoricalSlide].experiment == HISTORICAL_EXPERIMENT_SPLIT;
}

s8 historical_shadow_experiment_enabled(void) {
    return gHistoricalMode && !sHistoricalMenuVisible
        && gCurrLevelNum == sHistoricalSlides[sHistoricalSlide].level
        && sHistoricalSlides[sHistoricalSlide].experiment == HISTORICAL_EXPERIMENT_SHADOW;
}

s8 historical_modern_controls_enabled(void) {
    return gHistoricalMode && !sHistoricalMenuVisible
        && gCurrLevelNum == sHistoricalSlides[sHistoricalSlide].level
        && sHistoricalSlides[sHistoricalSlide].experiment == HISTORICAL_EXPERIMENT_MODERN;
}

s8 historical_mario_shadow_hidden(void) {
    return historical_shadow_experiment_enabled() && sShadowHidden;
}

void historical_toggle_shadow(void) { sShadowHidden = !sShadowHidden; }

s8 historical_get_checkpoint(s16 pos[3], s16 angle[3]) {
    const struct HistoricalSlide *slide = &sHistoricalSlides[sHistoricalSlide];
    if (!gHistoricalMode || gCurrLevelNum != slide->level || slide->checkpoint == 0) return FALSE;
    // Positions use original level geometry; no extra platforms or objectives.
    static const s16 starts[][4] = {
        { 0, 0, 0, 0 },
        { -1328, 260, 4664, (s16)0x8000 },
        { 5632, 6144, -5631, (s16)0xC000 },
        { -6558, 0, 6464, 0x6000 },
        { -6600, 974, -2150, 0x4000 },
    };
    const s16 *start = starts[slide->checkpoint];
    for (s32 i = 0; i < 3; i++) {
        pos[i] = start[i];
        angle[i] = 0;
    }
    angle[1] = start[3];
    return TRUE;
}

const char *historical_get_texture(void) {
    const struct HistoricalSlide *slide = &sHistoricalSlides[sHistoricalSlide];
    if (sHistoricalMenuVisible) return slide->page;
    if (historical_mario_shadow_hidden() && slide->playHidden != NULL) return slide->playHidden;
    if (gHistoricalMode && gCurrLevelNum >= LEVEL_MIN) return slide->play;
    return NULL;
}

void historical_render_overlay(void) {
    // The PC renderer draws the overlay at the actual window resolution.
}
