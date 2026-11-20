#!/usr/bin/env python3
"""Exercise production lesson selection, experiment isolation and prepared starts."""
from pathlib import Path
import os
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = r'''
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "game/camera.h"
#include "src/menu/historical_menu.c"

f32 gDefaultSoundArgs[3];
s8 gDebugLevelSelect;
s16 gCurrSaveFileNum, gCurrActNum, gCurrLevelNum;
struct WarpTransition gWarpTransition;
static struct Controller controller;
struct Controller *gPlayer1Controller = &controller;
static int resets, cameraPolicyRefreshes;
static struct Camera lessonCamera;
static struct Area lessonArea;
struct Area *gCurrentArea;
void newcam_update_historical_mode(struct Camera *camera) {
    assert(camera == &lessonCamera);
    assert(!historical_modern_controls_enabled());
    cameraPolicyRefreshes++;
}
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
static s32 play(void) {
    controller.buttonDown = controller.buttonPressed = A_BUTTON;
    s32 result = historical_update_scene();
    assert(result == 0 || (result == LEVEL_BITDW && historical_shadow_experiment_enabled()));
    controller.buttonDown = controller.buttonPressed = 0;
    return result;
}

int main(void) {
    assert(HISTORICAL_SLIDE_COUNT == 18);
    lessonArea.camera = &lessonCamera;
    gCurrentArea = &lessonArea;
    int splitPage = -1, splitCount = 0, shadowPage = -1, tankPage = -1, modernPage = -1;
    for (int i = 0; i < HISTORICAL_SLIDE_COUNT; i++) {
        present(i);
        assert(!historical_split_controls_enabled());
        assert(!historical_shadow_experiment_enabled());
        assert(!historical_tank_controls_enabled());
        assert(!historical_modern_controls_enabled());
        assert(strcmp(historical_get_texture(), sHistoricalSlides[i].page) == 0);
        play();
        assert(historical_split_controls_enabled() ==
               (sHistoricalSlides[i].experiment == HISTORICAL_EXPERIMENT_SPLIT));
        assert(historical_shadow_experiment_enabled() ==
               (sHistoricalSlides[i].experiment == HISTORICAL_EXPERIMENT_SHADOW));
        assert(historical_tank_controls_enabled() == sHistoricalSlides[i].tankControls);
        assert(historical_modern_controls_enabled() ==
               (sHistoricalSlides[i].experiment == HISTORICAL_EXPERIMENT_MODERN));
        if (historical_modern_controls_enabled()) { assert(modernPage == -1); modernPage = i; }
        if (historical_split_controls_enabled()) { splitPage = i; splitCount++; }
        if (historical_shadow_experiment_enabled()) { assert(shadowPage == -1); shadowPage = i; }
        if (historical_tank_controls_enabled()) { assert(tankPage == -1); tankPage = i; }

        // Only the final modern activity intentionally survives the castle doorway.
        gCurrLevelNum = LEVEL_CASTLE;
        assert(!historical_split_controls_enabled());
        assert(!historical_shadow_experiment_enabled());
        assert(!historical_tank_controls_enabled());
        assert(!historical_get_checkpoint(preparedPos, preparedAngle));
        assert(historical_modern_controls_enabled() ==
               (sHistoricalSlides[i].experiment == HISTORICAL_EXPERIMENT_MODERN));
    }
    assert(splitPage >= 0 && shadowPage >= 0 && tankPage >= 0);
    assert(splitCount == 2 && modernPage == HISTORICAL_SLIDE_COUNT - 1);
    present(modernPage); play();
    assert(historical_modern_controls_enabled());
    assert(historical_get_checkpoint(preparedPos, preparedAngle));
    assert(preparedPos[0] == -1328 && preparedPos[1] == 260 && preparedPos[2] == 4664);
    int previousRefreshes = cameraPolicyRefreshes;
    historical_open_menu(); assert(!historical_modern_controls_enabled());
    assert(cameraPolicyRefreshes == previousRefreshes + 1);
    play(); assert(historical_modern_controls_enabled());
    present(modernPage - 1); play(); assert(!historical_modern_controls_enabled());
    // Both Lakitu pages activate the same role split and prepared slide.
    for (int i = 7; i <= 8; i++) {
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
    present(shadowPage); historical_level_ready();
    for (int i = 0; i < 20; i++) assert(historical_update_scene() == -1);
    assert(historical_update_scene() == 0);
    // The first play reloads objects after presentation warmup, using the same
    // platform phase as L+Z, L+B and automatic retries. Ordinary resume does not.
    assert(play() == LEVEL_BITDW);
    assert(!sShadowFreshCoursePending);
    assert(gCurrLevelNum == LEVEL_BITDW);
    assert(historical_get_checkpoint(preparedPos, preparedAngle));
    assert(preparedPos[0] == -6600 && preparedPos[1] == 974 && preparedPos[2] == -2150);
    assert(preparedAngle[1] == 0x4000);
    assert(!historical_mario_shadow_hidden());
    historical_toggle_shadow(); assert(historical_mario_shadow_hidden());
    historical_reset_scene(); assert(historical_mario_shadow_hidden());
    historical_level_ready(); assert(historical_mario_shadow_hidden());
    assert(strcmp(historical_get_texture(), sHistoricalSlides[shadowPage].playHidden) == 0);
    historical_open_menu(); assert(!historical_mario_shadow_hidden());
    assert(strcmp(historical_get_texture(), sHistoricalSlides[shadowPage].page) == 0);
    assert(play() == 0); assert(historical_mario_shadow_hidden());
    present(shadowPage + 1); play(); assert(!historical_mario_shadow_hidden());
    present(shadowPage); assert(play() == LEVEL_BITDW);
    assert(!historical_mario_shadow_hidden());
    // A fast launch before warmup also requests a fresh course exactly once.
    present(shadowPage + 1); present(shadowPage); historical_level_ready();
    assert(play() == LEVEL_BITDW && !sShadowFreshCoursePending);
    historical_level_ready(); historical_open_menu();
    assert(play() == 0);

    // Switching tank to standard controls preserves the same scene until the
    // presenter explicitly requests its shared starting point again.
    present(tankPage); play(); historical_open_menu(); resets = 0;
    assert(sHistoricalSlides[tankPage].checkpoint == sHistoricalSlides[tankPage + 1].checkpoint);
    historical_select_slide(tankPage + 1);
    assert(!sCheckpointPending);
    play(); assert(resets == 0 && !historical_tank_controls_enabled());

    gHistoricalMode = FALSE;
    assert(!historical_get_checkpoint(preparedPos, preparedAngle));
    assert(!historical_split_controls_enabled() && !historical_mario_shadow_hidden()
           && !historical_modern_controls_enabled());
    puts("Passed: experiment isolation, prepared starts, transition timing, fresh first trial, shadow labels and comparison continuity.");
}
'''

with tempfile.TemporaryDirectory(prefix='sm64-session-') as folder:
    source = Path(folder)/'session.c'
    binary = Path(folder)/'session'
    source.write_text(SOURCE)
    subprocess.run([os.environ.get('CC', 'cc'), '-std=c99',
                    '-D_LANGUAGE_C', '-DVERSION_US', '-DNON_MATCHING', '-DAVOID_UB', '-DBETTERCAMERA',
                    '-Iinclude', '-Isrc', '-I.', '-Ibuild/us_pc',
                    str(source), '-o', str(binary)], cwd=ROOT, check=True)
    subprocess.run([str(binary)], check=True)


# Validate the prepared start against the original collision mesh, including
# the slope beside the blue crystal rather than assuming a flat y=1024 floor.
collision = (ROOT/'levels/bitdw/areas/1/collision.inc.c').read_text()
vertices = [tuple(map(int, v)) for v in re.findall(r'COL_VERTEX\((-?\d+), (-?\d+), (-?\d+)\)', collision)]
floors = []
for tri in re.findall(r'COL_TRI\((\d+), (\d+), (\d+)\)', collision):
    a, b, c = [vertices[int(i)] for i in tri]
    normal_y = (b[2]-a[2])*(c[0]-a[0]) - (b[0]-a[0])*(c[2]-a[2])
    if normal_y <= 0:
        continue
    x, z = -6600, -2150
    denominator = (b[2]-c[2])*(a[0]-c[0]) + (c[0]-b[0])*(a[2]-c[2])
    u = ((b[2]-c[2])*(x-c[0]) + (c[0]-b[0])*(z-c[2])) / denominator
    v = ((c[2]-a[2])*(x-c[0]) + (a[0]-c[0])*(z-c[2])) / denominator
    if u >= 0 and v >= 0 and u+v <= 1:
        floors.append(u*a[1] + v*b[1] + (1-u-v)*c[1])
assert 0 <= 974-max(floors) < 1
# The pictured destination is the gray block, 205 units above the yellow plank.
assert all(point in vertices for point in [(-5404,1229,-1792), (-4790,1229,-1792),
                                          (-4790,1229,-2509), (-5404,1229,-2509)])
print("Passed: Bowser checkpoint is supported by the pictured fenced approach's collision floor.")
