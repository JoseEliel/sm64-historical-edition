#include <PR/ultratypes.h>

#include "audio/external.h"
#include "game/area.h"
#include "game/game_init.h"
#include "game/main.h"
#include "game/print.h"
#include "level_table.h"
#include "sm64.h"

#include "historical_menu.h"

struct HistoricalChapter {
    const char *eyebrow;
    const char *title;
    const char *line1;
    const char *line2;
    const char *line3;
    const char *page;
    s16 level;
};

static const struct HistoricalChapter sHistoricalChapters[] = {
    {
        "SESSION 01  1996",
        "SUPER MARIO 64",
        "THE INVENTION OF 3D MOVEMENT",
        "A PLAYABLE HISTORY OF BODY",
        "SPACE AND CAMERA",
        "01  OF 09",
        LEVEL_CASTLE_GROUNDS,
    },
    {
        "CHAPTER 01  BEFORE",
        "THE 3D PROBLEM",
        "A FLAT CONTROLLER MET A DEEP WORLD",
        "WHERE IS FORWARD WHEN THE VIEW MOVES",
        "DESIGNERS NEEDED A NEW GRAMMAR",
        "02  OF 09",
        LEVEL_CASTLE_GROUNDS,
    },
    {
        "CHAPTER 02  FIRST ANSWER",
        "TANK CONTROLS",
        "TURN THE BODY THEN MOVE FORWARD",
        "RELIABLE BUT DELIBERATELY INDIRECT",
        "THE PLAYER STEERS AN OBJECT",
        "03  OF 09",
        LEVEL_BITDW,
    },
    {
        "CHAPTER 03  THE BREAKTHROUGH",
        "AN ANALOG BODY",
        "THE STICK SETS DIRECTION AND SPEED",
        "MARIO TURNS WITH WEIGHT AND MOMENTUM",
        "MOVEMENT ITSELF BECOMES THE TOY",
        "04  OF 09",
        LEVEL_BOB,
    },
    {
        "CHAPTER 04  THE SECOND CHARACTER",
        "LAKITU CAMERA",
        "THE VIEW IS GIVEN A BODY AND A ROLE",
        "CAMERA RULES BECOME LEGIBLE",
        "SEEING THE WORLD BECOMES PLAY",
        "05  OF 09",
        LEVEL_CASTLE_GROUNDS,
    },
    {
        "CHAPTER 05  PROTOTYPING",
        "ATHLETIC TEST MAP",
        "RECOVERED DEVELOPMENT PLAYGROUND",
        "EXPLORE SLOPES AND SURFACE TYPES",
        "RUNNING IN THE RELEASE GAME ENGINE",
        "06  OF 09",
        LEVEL_UNKNOWN_2,
    },
    {
        "CHAPTER 06  TEACHING SPACE",
        "LANDMARKS AND SLOPES",
        "HEIGHT PATHS AND DISTANCE STAY VISIBLE",
        "THE WORLD QUIETLY TEACHES ORIENTATION",
        "TRY THE MOUNTAIN AS A CAMERA TEST",
        "07  OF 09",
        LEVEL_WF,
    },
    {
        "CHAPTER 07  CAMERA LIMITS",
        "WATER AND ENCLOSURE",
        "FREE MOVEMENT MEETS WALLS AND DEPTH",
        "THE CAMERA NEGOTIATES NOT OBEYS",
        "NOTICE EVERY CORRECTION IT MAKES",
        "08  OF 09",
        LEVEL_JRB,
    },
    {
        "CHAPTER 08  AFTER",
        "A NEW DEFAULT",
        "CHARACTER RELATIVE MOVEMENT SPREAD",
        "CAMERAS BECAME A DESIGN DISCIPLINE",
        "PLAY THIS AS EVIDENCE NOT NOSTALGIA",
        "09  OF 09",
        LEVEL_BOWSER_1,
    },
};

#define HISTORICAL_CHAPTER_COUNT \
    ((s32) (sizeof(sHistoricalChapters) / sizeof(sHistoricalChapters[0])))

s8 gHistoricalMode = FALSE;
static s8 sHistoricalChapter = 0;
static s16 sOverlayTimer = 0;
static s8 sHistoricalMenuVisible = FALSE;

static void historical_change_chapter(s32 direction) {
    sHistoricalChapter += direction;

    if (sHistoricalChapter < 0) {
        sHistoricalChapter = HISTORICAL_CHAPTER_COUNT - 1;
    } else if (sHistoricalChapter >= HISTORICAL_CHAPTER_COUNT) {
        sHistoricalChapter = 0;
    }

    play_sound(SOUND_GENERAL_LEVEL_SELECT_CHANGE, gDefaultSoundArgs);
}

s32 historical_intro_update(void) {
    const struct HistoricalChapter *chapter;

    sHistoricalMenuVisible = TRUE;

    if (gPlayer1Controller->buttonPressed & (L_JPAD | L_CBUTTONS)) {
        historical_change_chapter(-1);
    }
    if (gPlayer1Controller->buttonPressed & (R_JPAD | R_CBUTTONS)) {
        historical_change_chapter(1);
    }

    chapter = &sHistoricalChapters[sHistoricalChapter];

    print_plain_text_backdrop();
    print_plain_text(18, 216, chapter->eyebrow);
    print_plain_text(262, 216, chapter->page);
    print_plain_text(18, 184, chapter->title);
    print_plain_text(18, 146, chapter->line1);
    print_plain_text(18, 128, chapter->line2);
    print_plain_text(18, 110, chapter->line3);
    print_plain_text(18, 52, "LEFT RIGHT  CHAPTERS");
    print_plain_text(18, 26, "A  PLAY THIS SCENE");
    print_plain_text(184, 26, "START  ORIGINAL GAME");

    if (gPlayer1Controller->buttonPressed & A_BUTTON) {
        play_sound(SOUND_MENU_STAR_SOUND, gDefaultSoundArgs);
        sHistoricalMenuVisible = FALSE;
        gHistoricalMode = TRUE;
        gDebugLevelSelect = FALSE;
        gCurrSaveFileNum = 4;
        gCurrActNum = 1;
        sOverlayTimer = 240;
        return chapter->level;
    }

    if (gPlayer1Controller->buttonPressed & START_BUTTON) {
        play_sound(SOUND_MENU_STAR_SOUND, gDefaultSoundArgs);
        sHistoricalMenuVisible = FALSE;
        gHistoricalMode = FALSE;
        return 100;
    }

    return 0;
}

void historical_render_overlay(void) {
    const struct HistoricalChapter *chapter;

    if (sHistoricalMenuVisible) {
        return;
    }

    if (!gHistoricalMode || gCurrLevelNum < LEVEL_MIN) {
        return;
    }

    chapter = &sHistoricalChapters[sHistoricalChapter];

    if (sOverlayTimer > 0) {
        // Keep the chapter caption clear of Mario's life counter and the
        // star HUD while leaving the play space visually open.
        print_plain_text(12, 184, chapter->title);
        print_plain_text(12, 168, chapter->line1);
        sOverlayTimer--;
    }

    if (gCurrLevelNum == LEVEL_UNKNOWN_2) {
        print_plain_text(12, 30, "L B  RESET PLAYGROUND");
    }
    print_plain_text(12, 14, "L R START  RETURN TO CHAPTERS");
}
