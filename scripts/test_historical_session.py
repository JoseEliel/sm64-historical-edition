#!/usr/bin/env python3
"""Exercise production lesson selection, experiment isolation and prepared starts."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = r'''
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "src/menu/historical_menu.c"

f32 gDefaultSoundArgs[3];
s8 gDebugLevelSelect;
s16 gCurrSaveFileNum, gCurrActNum, gCurrLevelNum;
struct WarpTransition gWarpTransition;
static struct Controller controller;
struct Controller *gPlayer1Controller = &controller;
static int resets;
static Vec3s preparedPos, preparedAngle;

void play_sound(s32 soundBits, f32 *pos) { (void)soundBits; (void)pos; }
s8 historical_reset_scene(void) {
    if (!historical_get_checkpoint(preparedPos, preparedAngle)) return FALSE;
    resets++;
    return TRUE;
}

static void present(int page) {
    controller = (struct Controller){0};
    gWarpTransition = (struct WarpTransition){0};
    gHistoricalMode = TRUE;
    sHistoricalMenuVisible = TRUE;
    sMenuButtonsDown = 0;
    sSceneWarmup = 0;
    sCheckpointPending = FALSE;
    historical_select_slide(page);
    gCurrLevelNum = sHistoricalSlides[page].level;
}
static void play(void) {
    controller.buttonDown = controller.buttonPressed = A_BUTTON;
    assert(historical_update_scene() == 0);
    controller.buttonDown = controller.buttonPressed = 0;
}

int main(void) {
    assert(HISTORICAL_SLIDE_COUNT == 18);
    int splitPage = -1, splitCount = 0, shadowPage = -1, tankPage = -1;
    for (int i = 0; i < HISTORICAL_SLIDE_COUNT; i++) {
        present(i);
        assert(!historical_split_controls_enabled());
        assert(!historical_shadow_experiment_enabled());
        assert(!historical_tank_controls_enabled());
        assert(strcmp(historical_get_texture(), sHistoricalSlides[i].page) == 0);
        play();
        assert(historical_split_controls_enabled() ==
               (sHistoricalSlides[i].experiment == HISTORICAL_EXPERIMENT_SPLIT));
        assert(historical_shadow_experiment_enabled() ==
               (sHistoricalSlides[i].experiment == HISTORICAL_EXPERIMENT_SHADOW));
        assert(historical_tank_controls_enabled() == sHistoricalSlides[i].tankControls);
        if (historical_split_controls_enabled()) { splitPage = i; splitCount++; }
        if (historical_shadow_experiment_enabled()) { assert(shadowPage == -1); shadowPage = i; }
        if (historical_tank_controls_enabled()) { assert(tankPage == -1); tankPage = i; }

        // A normal game warp must not carry an experiment into a different level.
        gCurrLevelNum = LEVEL_CASTLE;
        assert(!historical_split_controls_enabled());
        assert(!historical_shadow_experiment_enabled());
        assert(!historical_tank_controls_enabled());
        assert(!historical_get_checkpoint(preparedPos, preparedAngle));
    }
    assert(splitPage >= 0 && shadowPage >= 0 && tankPage >= 0);
    assert(splitCount == 2);
    // Both Lakitu pages activate the same role split and prepared slide.
    for (int i = 8; i <= 9; i++) {
        present(i); play();
        assert(gCurrLevelNum == LEVEL_PSS && historical_split_controls_enabled());
        assert(historical_get_checkpoint(preparedPos, preparedAngle));
        assert(preparedPos[0] == 5632 && preparedPos[1] == 6144 && preparedPos[2] == -5631);
    }

    // Initializing a scene prepares its checkpoint after warmup, exactly once.
    present(splitPage); historical_level_ready(); resets = 0;
    for (int i = 0; i < 20; i++) assert(historical_update_scene() == -1);
    assert(resets == 0);
    assert(historical_update_scene() == 0 && resets == 1);
    assert(historical_update_scene() == 0 && resets == 1);
    assert(preparedPos[0] == 5632 && preparedPos[1] == 6144 && preparedPos[2] == -5631);
    assert(preparedAngle[1] == (s16)0xC000);

    // Playing before warmup completes still starts from the prepared location.
    present(splitPage); historical_level_ready(); resets = 0;
    play(); assert(resets == 1 && historical_split_controls_enabled());
    historical_open_menu();
    assert(!historical_split_controls_enabled());
    sSceneWarmup = 0;
    assert(historical_update_scene() == 0 && resets == 1);

    // Shadow state is visible in the play strip, hidden while presenting, and
    // cleared when leaving the experiment. Re-entering starts with a shadow.
    present(shadowPage); play();
    assert(gCurrLevelNum == LEVEL_BITDW);
    assert(historical_get_checkpoint(preparedPos, preparedAngle));
    assert(preparedPos[0] == -1150 && preparedPos[1] == 1843 && preparedPos[2] == -100);
    assert(preparedAngle[1] == 0x4000);
    assert(!historical_mario_shadow_hidden());
    historical_toggle_shadow(); assert(historical_mario_shadow_hidden());
    historical_reset_scene(); assert(historical_mario_shadow_hidden());
    historical_level_ready(); assert(historical_mario_shadow_hidden());
    assert(strcmp(historical_get_texture(), sHistoricalSlides[shadowPage].playHidden) == 0);
    historical_open_menu(); assert(!historical_mario_shadow_hidden());
    assert(strcmp(historical_get_texture(), sHistoricalSlides[shadowPage].page) == 0);
    play(); assert(historical_mario_shadow_hidden());
    present(shadowPage + 1); play(); assert(!historical_mario_shadow_hidden());
    present(shadowPage); play(); assert(!historical_mario_shadow_hidden());

    // Switching tank to standard controls preserves the same scene until the
    // presenter explicitly requests its shared starting point again.
    present(tankPage); play(); historical_open_menu(); resets = 0;
    assert(sHistoricalSlides[tankPage].checkpoint == sHistoricalSlides[tankPage + 1].checkpoint);
    historical_select_slide(tankPage + 1);
    assert(!sCheckpointPending);
    play(); assert(resets == 0 && !historical_tank_controls_enabled());

    gHistoricalMode = FALSE;
    assert(!historical_get_checkpoint(preparedPos, preparedAngle));
    assert(!historical_split_controls_enabled() && !historical_mario_shadow_hidden());
    puts("Passed: experiment isolation, prepared starts, transition timing, shadow labels and comparison continuity.");
}
'''

with tempfile.TemporaryDirectory(prefix='sm64-session-') as folder:
    source = Path(folder)/'session.c'
    binary = Path(folder)/'session'
    source.write_text(SOURCE)
    subprocess.run([os.environ.get('CC', 'cc'), '-std=c99',
                    '-D_LANGUAGE_C', '-DVERSION_US', '-DNON_MATCHING', '-DAVOID_UB',
                    '-Iinclude', '-Isrc', '-I.', '-Ibuild/us_pc',
                    str(source), '-o', str(binary)], cwd=ROOT, check=True)
    subprocess.run([str(binary)], check=True)
