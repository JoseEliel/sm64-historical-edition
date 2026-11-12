#include <PR/ultratypes.h>
#include "audio/external.h"
#include "game/area.h"
#include "game/game_init.h"
#include "game/main.h"
#include "game/level_update.h"
#include "level_table.h"
#include "sm64.h"
#include "historical_menu.h"

struct HistoricalSlide {
    const char *title;
    const char *scene;
    s16 level;
    u8 chapter;
    const char *page;
    const char *play;
};
#include "historical_content.inc.h"

s8 gHistoricalMode = FALSE;
static s32 sHistoricalSlide = 0;
static s8 sHistoricalMenuVisible = FALSE;
static s8 sEnterOriginalGame = FALSE;
static s16 sSceneWarmup = 0;
static u16 sMenuButtonsDown = 0;

static void historical_select_slide(s32 index) {
    if (index >= 0 && index < HISTORICAL_SLIDE_COUNT && index != sHistoricalSlide) {
        sHistoricalSlide = index;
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
    if (sEnterOriginalGame) {
        sEnterOriginalGame = FALSE;
        return 100;
    }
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
    if (pressed & A_BUTTON) {
        play_sound(SOUND_MENU_STAR_SOUND, gDefaultSoundArgs);
        sHistoricalMenuVisible = FALSE;
        return 0;
    }
    if (pressed & START_BUTTON) {
        play_sound(SOUND_MENU_STAR_SOUND, gDefaultSoundArgs);
        sHistoricalMenuVisible = FALSE;
        gHistoricalMode = FALSE;
        sEnterOriginalGame = TRUE;
        fade_into_special_warp(-2, 0);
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
}
void historical_level_ready(void) { sSceneWarmup = 20; }
s8 historical_is_presenting(void) { return gHistoricalMode && sHistoricalMenuVisible; }

const char *historical_get_texture(void) {
    const struct HistoricalSlide *slide = &sHistoricalSlides[sHistoricalSlide];
    if (sHistoricalMenuVisible) return slide->page;
    if (gHistoricalMode && gCurrLevelNum >= LEVEL_MIN) return slide->play;
    return NULL;
}

void historical_render_overlay(void) {
    // The PC renderer draws the overlay at the actual window resolution.
}
