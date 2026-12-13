/* Host-only substitution for the sale side of the existing lot code. */
static uint8_t market_anchor(uint8_t ware)
{
    if (ware<RAW) return 8u+3u*(ware==R.industry);
    if (ware<=TONIC) return 3;
    return ware==COIL ? 2 : 1;
}

static uint8_t market_width_shift(uint8_t ware)
{
    return ware<RAW ? MARKET_SHIFT : MARKET_MADE_SHIFT;
}

/* Four runs of equal-priced units. No division unless the available
 * purse headroom actually cuts through one of the runs. */
static uint16_t market_depth(uint8_t base,uint8_t shelf,uint8_t anchor,uint8_t shift,
    uint8_t count,uint16_t room,uint8_t *filled,uint8_t *last)
{
    uint16_t total=0;
    uint8_t width=1u<<shift;
    *filled=*last=0;
    while (count && base) {
        uint8_t excess=shelf>anchor ? shelf-anchor : 0;
        uint8_t tier=excess>>shift, units=count, bid=base;
        if (tier<3u) {
            uint8_t span=width-(excess&(width-1u));
            if (shelf<anchor) span+=anchor-shelf;
            if (units>span) units=span;
        }
        if (tier==1u) bid-=base>>2;
        if (tier>=2u) bid=base>>(tier==2u ? 1 : 2);
        if (!bid) bid=1;
        uint16_t proceeds=(uint16_t)units*bid;
        if (proceeds>room) {
            units=room/bid;
            if (units) {
                *filled+=units;
                *last=bid;
                total+=(uint16_t)units*bid;
            }
            break;
        }
        room-=proceeds;
        total+=proceeds;
        *last=bid;
        *filled+=units;
        shelf+=units;
        count-=units;
    }
    return total;
}

uint16_t market_lot_value(uint8_t ware,uint8_t shelf,uint8_t count)
{
    uint8_t filled,last;
    return market_depth(campaign_offer(ware),shelf,market_anchor(ware),market_width_shift(ware),count,
        UINT16_MAX,&filled,&last);
}
