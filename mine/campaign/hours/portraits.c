#include "portraits.h"
#include "portraits_local.inc"
#include "portraits-render.inc"

typedef char LocalPortraitCount[sizeof bands/sizeof *bands==HOURS_PORTRAIT_REACH ? 1 : -1];

void hours_portrait(uint8_t candidate) MINE_BANKED
{
    if (candidate<HOURS_PORTRAIT_REACH) paint_card(candidate);
    else if (candidate<=HOURS_PORTRAIT_SEAL) hours_portrait_reach(candidate-HOURS_PORTRAIT_REACH);
}
