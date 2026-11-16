#ifndef INTRO_GEO_H
#define INTRO_GEO_H

#include <PR/ultratypes.h>
#include <PR/gbi.h>

#include "types.h"

#define HISTORICAL_LOGO_ARRIVE 28
#define HISTORICAL_LOGO_IMPACT 46
#define HISTORICAL_LOGO_SETTLE 64
#define HISTORICAL_LOGO_FADE 75
#define HISTORICAL_LOGO_END 91

void historical_logo_begin(void);
void historical_logo_end(void);
s16 historical_logo_frame(void);

Gfx *geo_title_screen(s32 sp50, struct GraphNode *sp54, UNUSED void *context);
Gfx *geo_fade_transition(s32 sp40, struct GraphNode *sp44, UNUSED void *context);
Gfx *intro_backdrop_one_image(s32 index, s8 *backgroundTable);
Gfx *geo_intro_backdrop(s32 sp48, struct GraphNode *sp4c, UNUSED void *context);
Gfx *geo_game_over_tile(s32 sp40, struct GraphNode *sp44, UNUSED void *context);

#endif // INTRO_GEO_H
