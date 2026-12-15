#ifndef CAMPAIGN_PIT_STOCK_H
#define CAMPAIGN_PIT_STOCK_H
#include "type.h"

/* Keep this compositor local to the two banks that draw it. Ore is
 * the pit's signed reading. Held excludes samples still in the post. */
LOCAL void pit_stock(uint8_t y,const Holding *pit)
{
#ifdef MINE_HOURS
    caption(y,pit->known.stock>=1000u ? "Rig ore " : "Ore at drills ",pit->known.stock);
#else
    caption(y,"Ore at drills ",pit->known.stock);
#endif
    add(y,"  "); add(y,wares[pit->product]);
    add(y," held "); num(y,R.inventory[pit->product]);
}

/* Actual sales can differ from the reserve change. Stored goods also
 * reflect any workshop inputs, mail or overflow during the order. */
LOCAL void pit_receipt(uint8_t y,const Holding *pit,uint8_t compact)
{
    uint8_t held=R.inventory[pit->product];
    add(y,"  Sold "); num(y,(uint8_t)(mine_sim.sold-U.code));
    if (!compact) add(y," ore");
    add(y,"  "); add(y,wares[pit->product]);
    add(y,held>=U.arg ? " +" : " -");
    num(y,held>=U.arg ? held-U.arg : U.arg-held);
}
#endif
