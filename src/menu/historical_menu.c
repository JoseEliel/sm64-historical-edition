#include <PR/ultratypes.h>

#include "audio/external.h"
#include "game/area.h"
#include "game/game_init.h"
#include "game/ingame_menu.h"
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
    s16 level;
};

static const struct HistoricalChapter sHistoricalChapters[] = {
    {
        "SESSION 01  1996",
        "SUPER MARIO 64",
        "THE INVENTION OF 3D MOVEMENT",
        "A PLAYABLE HISTORY OF BODY",
        "SPACE AND CAMERA",
        LEVEL_CASTLE_GROUNDS,
    },
    {
        "CHAPTER 01  BEFORE",
        "THE 3D PROBLEM",
        "A FLAT CONTROLLER MET A DEEP WORLD",
        "WHERE IS FORWARD WHEN THE VIEW MOVES",
        "DESIGNERS NEEDED A NEW GRAMMAR",
        LEVEL_CASTLE_GROUNDS,
    },
    {
        "CHAPTER 02  FIRST ANSWER",
        "TANK CONTROLS",
        "TURN THE BODY THEN MOVE FORWARD",
        "RELIABLE BUT DELIBERATELY INDIRECT",
        "THE PLAYER STEERS AN OBJECT",
        LEVEL_BITDW,
    },
    {
        "CHAPTER 03  THE BREAKTHROUGH",
        "AN ANALOG BODY",
        "THE STICK SETS DIRECTION AND SPEED",
        "MARIO TURNS WITH WEIGHT AND MOMENTUM",
        "MOVEMENT ITSELF BECOMES THE TOY",
        LEVEL_BOB,
    },
    {
        "CHAPTER 04  THE SECOND CHARACTER",
        "LAKITU CAMERA",
        "THE VIEW IS GIVEN A BODY AND A ROLE",
        "CAMERA RULES BECOME LEGIBLE",
        "SEEING THE WORLD BECOMES PLAY",
        LEVEL_CASTLE_GROUNDS,
    },
    {
        "CHAPTER 05  PROTOTYPING",
        "THE MOVEMENT GARDEN",
        "RUN JUMP CLIMB SWIM AND TURN",
        "SMALL TESTS REFINED MARIO FIRST",
        "LEVELS GREW AROUND HIS ABILITIES",
        LEVEL_BOB,
    },
    {
        "CHAPTER 06  TEACHING SPACE",
        "LANDMARKS AND SLOPES",
        "HEIGHT PATHS AND DISTANCE STAY VISIBLE",
        "THE WORLD QUIETLY TEACHES ORIENTATION",
        "TRY THE MOUNTAIN AS A CAMERA TEST",
        LEVEL_WF,
    },
    {
        "CHAPTER 07  CAMERA LIMITS",
        "WATER AND ENCLOSURE",
        "FREE MOVEMENT MEETS WALLS AND DEPTH",
        "THE CAMERA NEGOTIATES NOT OBEYS",
        "NOTICE EVERY CORRECTION IT MAKES",
        LEVEL_JRB,
    },
    {
        "CHAPTER 08  AFTER",
        "A NEW DEFAULT",
        "CHARACTER RELATIVE MOVEMENT SPREAD",
        "CAMERAS BECAME A DESIGN DISCIPLINE",
        "PLAY THIS AS EVIDENCE NOT NOSTALGIA",
        LEVEL_BOWSER_1,
    },
};

#define HISTORICAL_CHAPTER_COUNT \
    ((s32) (sizeof(sHistoricalChapters) / sizeof(sHistoricalChapters[0])))

s8 gHistoricalMode = FALSE;
static s8 sHistoricalChapter = 0;
static s16 sOverlayTimer = 0;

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

    if (gPlayer1Controller->buttonPressed & (L_JPAD | L_CBUTTONS)) {
        historical_change_chapter(-1);
    }
    if (gPlayer1Controller->buttonPressed & (R_JPAD | R_CBUTTONS)) {
        historical_change_chapter(1);
    }

    chapter = &sHistoricalChapters[sHistoricalChapter];

    shade_screen();
    print_text(22, 210, chapter->eyebrow);
    print_text(22, 180, chapter->title);
    print_text(22, 145, chapter->line1);
    print_text(22, 125, chapter->line2);
    print_text(22, 105, chapter->line3);
    print_text_fmt_int(22, 72, "CHAPTER %d OF 9", sHistoricalChapter + 1);
    print_text(22, 42, "LEFT RIGHT  EXPLORE");
    print_text(22, 24, "A  PLAY SCENE");
    print_text(174, 24, "START  ORIGINAL GAME");

    if (gPlayer1Controller->buttonPressed & A_BUTTON) {
        play_sound(SOUND_MENU_STAR_SOUND, gDefaultSoundArgs);
        gHistoricalMode = TRUE;
        gDebugLevelSelect = FALSE;
        gCurrSaveFileNum = 4;
        gCurrActNum = 1;
        sOverlayTimer = 240;
        return chapter->level;
    }

    if (gPlayer1Controller->buttonPressed & START_BUTTON) {
        play_sound(SOUND_MENU_STAR_SOUND, gDefaultSoundArgs);
        gHistoricalMode = FALSE;
        return 100;
    }

    return 0;
}

void historical_render_overlay(void) {
    const struct HistoricalChapter *chapter;

    if (!gHistoricalMode || gCurrLevelNum < LEVEL_MIN) {
        return;
    }

    chapter = &sHistoricalChapters[sHistoricalChapter];

    if (sOverlayTimer > 0) {
        print_text(18, 212, chapter->title);
        print_text(18, 194, chapter->line1);
        sOverlayTimer--;
    }

    print_text(18, 14, "L PLUS R PLUS START  RETURN TO CHAPTERS");
}
