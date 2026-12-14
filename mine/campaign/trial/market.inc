/* The public shelf is also the state of demand within the current shift. */
static uint8_t market_anchor(uint8_t ware)
{
    if (ware<RAW) return ware==R.industry ? 11u : 8u;
    if (ware<=TONIC) return 3;
    return ware==COIL ? 2 : 1;
}

static uint8_t market_shift(uint8_t ware)
{
    return ware<RAW ? 2 : 4;
}

static uint8_t market_bid(uint8_t base,uint8_t tier)
{
    if (tier==1u) return base-(base>>2);
    if (tier<2u) return base;
    uint8_t bid=base>>(tier==2u ? 1 : 2);
    return bid ? bid : 1u;
}

/* At most four runs. Compute a bid before multiplying by the units at
 * that bid. Division is needed only when the purse cuts through a run. */
static uint16_t market_depth(uint8_t ware,uint8_t base,uint8_t shelf,uint8_t count,
    uint16_t room,uint8_t *filled,uint8_t *last)
{
    uint8_t anchor=market_anchor(ware),shift=market_shift(ware);
    uint16_t total=0;
    *filled=*last=0;
    while (count && base) {
        uint8_t excess=shelf>anchor ? shelf-anchor : 0;
        uint8_t tier=excess>>shift,units=count,bid=market_bid(base,tier);
        if (tier<3u) {
            uint8_t span=anchor+((tier+1u)<<shift)-shelf;
            if (units>span) units=span;
        }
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

uint16_t trial_sale_total(uint8_t ware,uint8_t shelf,uint8_t count) MINE_BANKED
{
    uint8_t base=flat_offer(ware);
    if (!TRIAL_ON(T_MARKET)) return (uint16_t)base*count;
    uint8_t filled,last;
    return market_depth(ware,base,shelf,count,65535u,&filled,&last);
}
