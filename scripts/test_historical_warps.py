#!/usr/bin/env python3
"""Run the production delayed-warp flow without a window, gamepad or ROM assets."""
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LEVEL_SOURCE = (ROOT/'src/game/level_update.c').read_text()


def function(signature):
    start = LEVEL_SOURCE.index(signature)
    opening = LEVEL_SOURCE.index('{', start)
    depth, end = 1, opening + 1
    while depth:
        if LEVEL_SOURCE[end] == '{': depth += 1
        elif LEVEL_SOURCE[end] == '}': depth -= 1
        end += 1
    return LEVEL_SOURCE[start:end]


# Reuse the source's private mode/warp constants as well as its function bodies.
constants = LEVEL_SOURCE[LEVEL_SOURCE.index('#define PLAY_MODE_NORMAL'):
                         LEVEL_SOURCE.index('#ifdef VERSION_JP')]
prefix = r'''
#include <assert.h>
#include <stdio.h>
#include "sm64.h"
#include "level_table.h"
#include "game/level_update.h"
#include "game/area.h"
#include "game/game_init.h"
#include "game/save_file.h"
#include "game/ingame_menu.h"
#include "audio/external.h"

static s8 split, shadow;
s8 historical_split_controls_enabled(void) { return split; }
s8 historical_shadow_experiment_enabled(void) { return shadow; }
static int retries;
s8 historical_reset_scene(void) { retries++; return TRUE; }
struct WarpTransition gWarpTransition;
struct MarioState gMarioStates[1];
struct MarioState *gMarioState = &gMarioStates[0];
struct WarpDest sWarpDest;
struct CreditsEntry sCreditsSequence[2];
struct CreditsEntry *gCurrCreditsEntry;
struct DemoInput *gCurrDemoInput;
s8 gDebugLevelSelect;
s16 gCurrLevelNum, gCurrActNum;
s16 sDelayedWarpOp, sDelayedWarpTimer, sSourceWarpNodeId, D_80339EE0, sCurrPlayMode;
s32 sDelayedWarpArg;
u16 D_80339ECA;
static int dialogsReset, savesReloaded, ordinaryWarps, checkpoints, transitions;
static s32 warpLevel, warpArea, warpNode, warpArg;
static struct ObjectWarpNode ordinaryNode;

void reset_dialog_render_state(void) { dialogsReset++; }
void save_file_reload(void) { savesReloaded++; }
void sound_banks_enable(u8 player, u16 mask) { (void)player; (void)mask; }
void sound_banks_disable(u8 player, u16 mask) { (void)player; (void)mask; }
struct ObjectWarpNode *area_get_warp_node(u8 id) {
    assert(id == sSourceWarpNodeId);
    return &ordinaryNode;
}
void initiate_warp(s32 level, s32 area, s32 node, s32 arg) {
    ordinaryWarps++;
    warpLevel = level; warpArea = area; warpNode = node; warpArg = arg;
    sWarpDest.type = 1;
}
void check_if_should_set_warp_checkpoint(struct WarpNode *node) {
    assert(node == &ordinaryNode.node);
    checkpoints++;
}
void level_set_transition(s16 length, void (*update)(s16 *)) {
    (void)length; (void)update; transitions++;
}
'''
checks = r'''
static void setup(s16 op, s8 experiment, s16 level) {
    split = experiment;
    shadow = FALSE;
    retries = 0;
    gWarpTransition = (struct WarpTransition){0};
    gCurrLevelNum = level;
    gCurrDemoInput = NULL;
    gDebugLevelSelect = FALSE;
    gMarioState->health = 0x100;
    gMarioState->numLives = 0;
    sDelayedWarpOp = op;
    sDelayedWarpTimer = 3;
    sSourceWarpNodeId = WARP_NODE_DEATH;
    sDelayedWarpArg = 17;
    sWarpDest = (struct WarpDest){ .type = WARP_TYPE_CHANGE_LEVEL };
    sCurrPlayMode = PLAY_MODE_NORMAL;
    D_80339EE0 = -999;
    D_80339ECA = 99;
    dialogsReset = savesReloaded = ordinaryWarps = checkpoints = transitions = 0;
    ordinaryNode = (struct ObjectWarpNode){
        .node = { .destLevel = LEVEL_CASTLE, .destArea = 1, .destNode = 0x23 }
    };
}

static void finish_delay(void) {
    initiate_delayed_warp();
    assert(sDelayedWarpTimer == 2 && dialogsReset == 0);
    assert(sCurrPlayMode == PLAY_MODE_NORMAL && gMarioState->health == 0x100);
    initiate_delayed_warp();
    assert(sDelayedWarpTimer == 1 && dialogsReset == 0);
    initiate_delayed_warp();
    assert(sDelayedWarpTimer == 0 && dialogsReset == 1);
}

int main(void) {
    s16 restartOps[] = {WARP_OP_DEATH, WARP_OP_WARP_FLOOR, WARP_OP_GAME_OVER, WARP_OP_STAR_EXIT};
    for (unsigned i = 0; i < sizeof(restartOps)/sizeof(restartOps[0]); i++) {
        setup(restartOps[i], TRUE, LEVEL_PSS);
        finish_delay();
        assert(sDelayedWarpOp == WARP_OP_NONE);
        assert(sWarpDest.type == WARP_TYPE_NOT_WARPING);
        assert(gMarioState->health == 0x880 && gMarioState->numLives == 4);
        assert(sCurrPlayMode == PLAY_MODE_CHANGE_LEVEL && D_80339EE0 == LEVEL_PSS);
        assert(D_80339ECA == 0);
        assert(ordinaryWarps == 0 && savesReloaded == 0 && checkpoints == 0);
        initiate_delayed_warp();
        assert(dialogsReset == 1 && sDelayedWarpTimer == 0);
    }

    // Bowser's shadow comparison also stays in the course after any normal
    // failure or star exit, rather than losing its prepared starting point.
    for (unsigned i = 0; i < sizeof(restartOps)/sizeof(restartOps[0]); i++) {
        setup(restartOps[i], FALSE, LEVEL_BITDW); shadow = TRUE;
        finish_delay();
        assert(sDelayedWarpOp == WARP_OP_NONE && sWarpDest.type == WARP_TYPE_NOT_WARPING);
        assert(gMarioState->health == 0x880 && gMarioState->numLives == 4);
        assert(sCurrPlayMode == PLAY_MODE_CHANGE_LEVEL && D_80339EE0 == LEVEL_BITDW);
        assert(ordinaryWarps == 0 && savesReloaded == 0 && checkpoints == 0);
    }

    // An ordinary missed jump retries promptly below the raised platform route.
    setup(WARP_OP_NONE, FALSE, LEVEL_BITDW); shadow = TRUE;
    gMarioState->pos[1] = 1843.0f;
    assert(!historical_retry_missed_jump() && retries == 0);
    gMarioState->pos[1] = 1700.0f;
    assert(!historical_retry_missed_jump() && retries == 0);
    gMarioState->pos[1] = 1699.0f;
    assert(historical_retry_missed_jump() && retries == 1);
    gWarpTransition.isActive = TRUE;
    assert(!historical_retry_missed_jump() && retries == 1);
    gWarpTransition.isActive = FALSE; sDelayedWarpOp = WARP_OP_DEATH;
    assert(!historical_retry_missed_jump() && retries == 1);
    sDelayedWarpOp = WARP_OP_NONE; shadow = FALSE;
    assert(!historical_retry_missed_jump() && retries == 1);
    shadow = TRUE; gCurrLevelNum = LEVEL_WF;
    assert(!historical_retry_missed_jump() && retries == 1);

    // Without the classroom mode, deaths/falls/star exits keep their normal
    // castle warp, and game over reloads the save and uses the original route.
    for (unsigned i = 0; i < sizeof(restartOps)/sizeof(restartOps[0]); i++) {
        setup(restartOps[i], FALSE, LEVEL_PSS);
        finish_delay();
        assert(gMarioState->health == 0x100 && gMarioState->numLives == 0);
        if (restartOps[i] == WARP_OP_GAME_OVER) {
            assert(savesReloaded == 1 && ordinaryWarps == 0);
            assert(sCurrPlayMode == PLAY_MODE_CHANGE_LEVEL && D_80339EE0 == -3);
        } else {
            assert(savesReloaded == 0 && ordinaryWarps == 1 && checkpoints == 1);
            assert(warpLevel == LEVEL_CASTLE && warpArea == 1 && warpNode == 0x23 && warpArg == 17);
        }
    }

    // The special restart is limited to this level and these outcomes.
    setup(WARP_OP_DEATH, TRUE, LEVEL_WF); finish_delay();
    assert(ordinaryWarps == 1 && gMarioState->health == 0x100);
    setup(WARP_OP_DEATH, FALSE, LEVEL_BITDW); finish_delay();
    assert(ordinaryWarps == 1 && gMarioState->health == 0x100);
    setup(WARP_OP_TELEPORT, TRUE, LEVEL_PSS); finish_delay();
    assert(ordinaryWarps == 1 && checkpoints == 1 && gMarioState->health == 0x100);
    setup(WARP_OP_NONE, TRUE, LEVEL_PSS); initiate_delayed_warp();
    assert(sDelayedWarpTimer == 3 && dialogsReset == 0 && ordinaryWarps == 0);

    puts("Passed: PSS/Bowser restarts, prompt missed-jump retry, transition guards and normal warp isolation.");
}
'''

with tempfile.TemporaryDirectory(prefix='sm64-warps-') as folder:
    source = Path(folder)/'warps.c'
    binary = Path(folder)/'warps'
    source.write_text(prefix + constants + function('void warp_special(')
                      + function('void initiate_delayed_warp(')
                      + function('static s8 historical_retry_missed_jump(') + checks)
    subprocess.run([os.environ.get('CC', 'cc'), '-std=c99',
                    '-D_LANGUAGE_C', '-DVERSION_US', '-DNON_MATCHING', '-DAVOID_UB',
                    '-Iinclude', '-Isrc', '-I.', '-Ibuild/us_pc',
                    str(source), '-o', str(binary)], cwd=ROOT, check=True)
    subprocess.run([str(binary)], check=True)
