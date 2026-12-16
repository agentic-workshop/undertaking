/* Bunker instructions. The ceiling belongs to the crew, not the mine's
 * present officer. The v7 tail holds three counts, three last prices and
 * the total paid by all automatic deliveries (little endian). */
static uint16_t bid_spent(void)
{
    return HRS.spare[6]|((uint16_t)HRS.spare[7]<<8);
}

static uint8_t bid_check(uint8_t arg)
{
    uint8_t pit=arg&3u,limit=arg>>2;
    if (pit>=PITS || !R.site[pit].owned || limit>HH_BID_MAX) return BAD_SITE;
    if (!R.ready || R.looking || R.travelling || R.route || R.ending) return CLOSED;
    if (HRS.crew[pit].rule==limit) return ALREADY;
    return OKAY;
}

uint8_t hours_bid_order(uint8_t arg) MINE_BANKED
{
    uint8_t result=bid_check(arg);
    if (result!=OKAY) return result;
    HRS.crew[arg&3u].rule=arg>>2;
    R.act_value=arg>>2;
    return OKAY;
}

/* Test actual equipment, rather than treating a post on a tower or an
 * exhausted drill as productive work. A remote check borrows only the
 * claim bank. Crew bits and the wage quote are copied before the switch. */
static uint8_t productive(uint8_t pit)
{
    const HoursCrew *crew=&HRS.crew[pit];
    uint8_t posts[3];
    memcpy(posts,crew->assigned,sizeof posts);
    uint8_t payroll=hours_crew_pay(pit);
    if (!payroll) return 0;
    uint8_t remote=R.active!=pit;
    uint8_t old=remote ? campaign_bank(PIT_BANK+pit,0) : BOOK_BANK;
    const SimState *sim=remote ? &PIT(pit).sim : &mine_sim;
    uint8_t (*terrain)[WORLD_W]=remote ? PIT(pit).terrain : world_terrain_cells;
    uint8_t boiler=0,crane=0,ready=0;
    if (sim->lift.hp && !sim->debt && sim->cash>=payroll) {
        for (uint8_t i=0;i<sim->machine_count;++i) {
            const SimMachine *m=&sim->machines[i];
            if (m->kind==B_CRANE && !m->hp) { crane=0; break; }
            if (!m->hp) continue;
            if (m->kind==B_BOILER) boiler=1;
            if (m->kind==B_CRANE) crane=1;
            if ((m->kind!=B_DRILL && m->kind!=B_HEAVY_DRILL) || !m->connected ||
                !(posts[i>>3]&(1u<<(i&7u))) || m->x>=WORLD_W || m->y>=WORLD_H-1u) continue;
            uint8_t stock=terrain[m->y+1u][m->x];
            if (stock && stock<WORLD_CELL_FLOOR) ready=1;
        }
    }
    if (remote) campaign_bank(old,0);
    return boiler && crane && ready;
}

void hours_buy_coal(void) MINE_BANKED
{
    if (!R.ready || R.looking || R.route || R.ending) return;
    for (uint8_t pit=0;pit<PITS;++pit) {
        const HoursCrew *crew=&HRS.crew[pit];
        if (!crew->rule || !R.site[pit].owned || R.site[pit].fault ||
            crew->bunker>HH_BID_TRIGGER) continue;
        uint8_t price=hours_fuel_price();
        if (!price || price>crew->rule || R.cash<HH_BID_RESERVE+price*HH_BID_LOT ||
            !productive(pit)) continue;
        uint8_t cost=R.act_cost,goods=R.act_good,value=R.act_value;
        if (hours_fuel_order(HH_FUEL_ARG(pit,HH_FUEL_SMALL))==OKAY) {
            if (HRS.spare[pit]<255u) ++HRS.spare[pit];
            HRS.spare[pit+3u]=price;
            uint16_t spent=bid_spent();
            spent=R.act_cost>65535u-spent ? 65535u : spent+R.act_cost;
            HRS.spare[6]=(uint8_t)spent;
            HRS.spare[7]=spent>>8;
        }
        R.act_cost=cost;
        R.act_value=value;
        R.act_good=goods;
    }
}

static void bid_label(uint8_t y,uint8_t ceiling)
{
    if (!ceiling) add(y,"Manual orders only");
    else { add(y,"Up to "); money(y,ceiling); add(y," per sack"); }
}

static void bid_trigger(uint8_t y)
{
    caption(y,"Buy ",HH_BID_LOT); add(y," at "); num(y,HH_BID_TRIGGER);
    add(y," sacks or less");
}

static void bid_funds(uint8_t y,uint8_t price)
{
    uint16_t need=HH_BID_RESERVE+price*HH_BID_LOT;
    row(y,"Lot + "); money(y,HH_BID_RESERVE); add(y," kept    "); money(y,need);
    row(y+1u,"House "); money(y+1u,R.cash);
    if (R.cash<need) { add(y+1u,"    Short "); money(y+1u,need-R.cash); }
}

static void bid_book(uint8_t pit)
{
    uint8_t price=hours_fuel_price(),rule=HRS.crew[pit].rule;
    option(3,PG_MANUAL,HI_DELIVERY,"[i] "); bid_label(3,rule);
    bid_trigger(4);
    option(5,PG_MANUAL,HI_COAL,"[i] Price now "); money(5,price);
    if (rule && price>rule) add(5,"  Too high");
    option(6,PG_MANUAL,HI_DELIVERY,"[i] Orders filled ");
    num(6,HRS.spare[pit]); if (HRS.spare[pit]==255u) add(6,"+");
    if (HRS.spare[pit+3u]) {
        add(6,"   Last "); money(6,HRS.spare[pit+3u]);
    }
    option(7,PG_MANUAL,HI_DELIVERY,"[i] All pits paid "); money(7,bid_spent());
    if (bid_spent()==65535u) add(7,"+");
    bid_funds(8,price);
    for (uint8_t price_cap=1;price_cap<=HH_BID_MAX;++price_cap) {
        uint8_t y=10u+price_cap;
        if (rule==price_cap) gold(y,"Set   ");
        else review(y,ACT_PLEDGE,HH_BID(pit,price_cap),"");
        bid_label(y,price_cap);
    }
    if (rule) review(16,ACT_PLEDGE,HH_BID(pit,0),"Withdraw standing bid");
}

uint8_t hours_bid_review(uint8_t arg) MINE_BANKED
{
    uint8_t result=bid_check(arg);
    if (result!=OKAY) { gold(5,"No change to this order."); return result; }
    uint8_t pit=arg&3u,ceiling=arg>>2;
    gold(4,site(pit));
    row(5,"Now   "); bid_label(5,HRS.crew[pit].rule);
    row(6,"Next  "); bid_label(6,ceiling);
    if (ceiling) {
        row(7,"Funding at your ceiling");
        bid_funds(8,ceiling);
        bid_trigger(10);
        row(11,"Before work at the shift bell.");
        row(12,"Needs wages and a working rig.");
        row(13,"No fee to post this bid.");
    } else {
        row(8,"No more automatic purchases.");
        row(9,"Coal already held stays here.");
    }
    return OKAY;
}

void hours_bid_receipt(uint8_t arg) MINE_BANKED
{
    uint8_t pit=arg&3u;
    gold(4,site(pit));
    row(6,""); bid_label(6,HRS.crew[pit].rule);
    if (HRS.crew[pit].rule) { row(7,"Sack now    "); money(7,hours_fuel_price()); }
    caption(8,"Coal in bunker    ",HRS.crew[pit].bunker);
    caption(9,"Orders filled    ",HRS.spare[pit]);
    if (HRS.spare[pit]==255u) add(9,"+");
    row(10,"All pits paid    "); money(10,bid_spent());
    if (bid_spent()==65535u) add(10,"+");
    if (HRS.crew[pit].rule) bid_funds(11,hours_fuel_price());
    option(13,PG_MANUAL,HI_DELIVERY,"[i] Delivery rules");
}
