#include "portraits.h"
#include "portraits_reach.inc"
#include "portraits-render.inc"

typedef char ReachPortraitCount[sizeof bands/sizeof *bands==HOURS_PORTRAIT_SEAL-HOURS_PORTRAIT_REACH+1u ? 1 : -1];

void hours_portrait_reach(uint8_t local,uint8_t large) MINE_BANKED
{
    paint_card(local,large);
}
