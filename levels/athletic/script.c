#include <ultra64.h>
#include "sm64.h"
#include "behavior_data.h"
#include "model_ids.h"
#include "seq_ids.h"
#include "segment_symbols.h"
#include "level_commands.h"
#include "game/level_update.h"
#include "levels/scripts.h"
#include "make_const_nonconst.h"
#include "levels/athletic/header.h"

// Recovered map, release-game movement and camera. See README.md for provenance.
// Keep the preservation port's spawn; add a local return for deaths/resets.
const LevelScript level_athletic_entry[] = {
    INIT_LEVEL(),
    LOAD_MIO0(0x07, _athletic_segment_7SegmentRomStart, _athletic_segment_7SegmentRomEnd),
    ALLOC_LEVEL_POOL(),
    MARIO(MODEL_MARIO, 0x00000001, bhvMario),
    AREA(1, RCP_Stage2Scene1),
        OBJECT(MODEL_NONE, 1000, 5000, 1000, 0, 0, 0, 0x000A0000, bhvAirborneWarp),
        WARP_NODE(0x0A, LEVEL_UNKNOWN_2, 1, 0x0A, WARP_NO_CHECKPOINT),
        WARP_NODE(0xF0, LEVEL_UNKNOWN_2, 1, 0x0A, WARP_NO_CHECKPOINT),
        WARP_NODE(0xF1, LEVEL_UNKNOWN_2, 1, 0x0A, WARP_NO_CHECKPOINT),
        TERRAIN(test_info),
        STOP_MUSIC(0),
        TERRAIN_TYPE(TERRAIN_GRASS),
    END_AREA(),
    FREE_LEVEL_POOL(),
    MARIO_POS(1, 0, 1000, 5000, 1000),
    CALL(0, lvl_init_or_update),
    CALL_LOOP(1, lvl_init_or_update),
    CLEAR_LEVEL(),
    SLEEP_BEFORE_EXIT(1),
    EXIT(),
};
