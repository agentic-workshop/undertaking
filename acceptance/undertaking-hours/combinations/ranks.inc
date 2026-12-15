/* Isolate each study from the rest of the book after testing real signed
 * prerequisite chains. Replay the consumer on the same fixture each rank. */
static void set_level(uint8_t tech, uint8_t rank)
{
    HRS.science[tech]=rank;
    hours_apply_tech();
}

static void wet_fees(uint8_t floor, uint8_t x, uint8_t y, const uint8_t fees[HOURS_LEVELS])
{
    /* Remove alternative seams while preserving the actual aquifer and
     * cavern geometry. Offer one hand for the replacement drill. */
    opening();
    set_level(HX_EXTRACTION,1);
    mine_sim.cash=300u;
    while (world_shaft_bottom()<floor)
        assert(sim_build(SHAFT_X,world_shaft_bottom(),B_SINK)==P_OK);
    HRS.crew[HOME_PIT].hands=1;
    uint8_t ore=world_ore_remaining(x,y);
    assert(ore);
    for (uint8_t row=WORLD_FIRST_LEVEL_Y;row<=WORLD_LAST_LEVEL_Y;++row)
        for (uint8_t col=WORLD_GALLERY_LEFT;col<=WORLD_GALLERY_RIGHT;++col)
            if (world_ore_remaining(col,row)) world_terrain_cells[row+1u][col]=0;
    world_terrain_cells[y+1u][x]=ore;
    HoursPlanQuote q;
    hours_plan_quote(HOME_PIT,HP_YIELD,100u,&q);
    assert(q.result==HPO_WATER);
    for (uint8_t rank=1;rank<=HOURS_LEVELS;++rank) {
        set_level(HX_DRAINAGE,rank);
        hours_plan_quote(HOME_PIT,HP_YIELD,100u,&q);
        assert(q.result==HPO_PROGRESS && q.target_x==x && q.target_y==y);
        assert(q.total==fees[rank-1u]);
    }
    printf("Drainage | deed %04X, wet face (%u,%u), rank 0 refused; I-V total $%u/$%u/$%u/$%u/$%u\n",
           R.seed,x,y,fees[0],fees[1],fees[2],fees[3],fees[4]);
}

static void rank_workings(void)
{
    opening();
    unsigned dark[HOURS_LEVELS+1u];
    for (uint8_t rank=0;rank<=HOURS_LEVELS;++rank) {
        set_level(HX_SURVEY,rank);
        assert(hours_plan_cap(HP_FUEL)==80u+2u*rank);
        set_level(HX_BOILERS,rank);
        HRS.crew[HOME_PIT].bunker=1u;
        HRS.crew[HOME_PIT].usage=0u;
        hours_fuel_fetch(HOME_PIT);
        assert(hours_fuel_ignite()==32u+8u*rank);
        assert(!hours_fuel_stock());
        mine_sim.machines[0].timer=0;
        uint8_t burn=32u+8u*rank;
        assert(hours_fuel_remote(HOME_PIT,&mine_sim)==(burn>FIELD_TICKS ? FIELD_TICKS : burn));
        assert(!HRS.crew[HOME_PIT].bunker && HRS.crew[HOME_PIT].usage==1u);
        assert(mine_sim.machines[0].timer==(burn>FIELD_TICKS ? burn-FIELD_TICKS : 0u));
        set_level(HX_VENTILATION,rank);
        dark[rank]=hours_risk(HOME_PIT,HZ_DARK);
    }
    assert(dark[0]==9u && dark[4]==1u && dark[5]==0u);
    opening();
    R.agitation=12u;
    for (uint8_t rank=0;rank<=HOURS_LEVELS;++rank) {
        set_level(HX_VENTILATION,rank);
        assert(hours_risk(HOME_PIT,HZ_DARK)==12u-2u*rank);
    }
    static const uint8_t shallow[]={50,47,44,43,43};
    static const uint8_t deep[]={84,81,78,75,72};
    wet_fees(28u,6u,23u,shallow);
    wet_fees(56u,5u,39u,deep);
}

static void rank_industry(void)
{
    opening();
    lease(DISTRICT);
    lease(DISTRICT+2u);
    at(CITY);
    R.inventory[CINDER]=R.inventory[SALT]=R.inventory[ICHOR]=R.inventory[TONIC]=12u;
    HRS.quarter=0;
    Realm common=R;
    HoursPortQuote base;
    hours_region_quote(0,0,&base);
    for (uint8_t rank=0;rank<=HOURS_LEVELS;++rank) {
        R=common;
        set_level(HX_LOGISTICS,rank);
        HoursPortQuote port;
        hours_region_quote(0,0,&port);
        assert(port.logistics==2u*rank && port.gross==base.gross+2u*rank);
        set_level(HX_METALLURGY,rank);
        sign_order(ACT_MAKE,0);
        assert(R.act_good==GLASS && R.act_value==rank && R.inventory[GLASS]==1u);
        HRS.quarter=0;
        if (rank) {
            sign_order(ACT_MAKE,2);
            assert(R.act_good==COIL && R.act_value==rank && R.inventory[COIL]==1u);
        } else refusal(ACT_MAKE,2,NEED_TECH);
        HRS.quarter=0;
        if (rank) {
            set_level(HX_BINDING,rank);
            sign_order(ACT_MAKE,3);
            assert(R.act_good==SEAL && R.inventory[SEAL]==1u);
        } else refusal(ACT_MAKE,3,NEED_TECH);
        HRS.quarter=0;
        set_level(HX_CHEMISTRY,rank);
        at(CHAPEL);
        R.crisis=1;
        R.clock=20u;
        uint8_t tonic=R.inventory[TONIC];
        sign_order(ACT_WARD,0);
        assert(R.clock==25u+rank && R.inventory[TONIC]+1u==tonic);
        at(PEAK);
        R.victory=1;
        uint8_t base_resolve=4u+campaign_count(N_KNOWN_VOTES);
        sign_order(ACT_RITE,1);
        assert(R.strength==base_resolve+rank);
    }
    puts("Industry ranks 0-V | receipt +$0–10; owned Glass/Coil premium $0–5; Tonic +5–10 shifts; Binding +0–5 resolve");
}

static void rank_capital(void)
{
    opening();
    lease(DISTRICT);
    at(CITY);
    uint8_t frontage=NONE;
    StreetQuote block;
    for (uint8_t cell=0;cell<STREET_CELLS;++cell) {
        street_quote(cell,&block);
        if (block.tile.ward==0u && block.cost>=6u && block.sides && !block.tile.held) {
            frontage=cell;
            break;
        }
    }
    assert(frontage!=NONE);
    uint8_t lot_price=block.cost;
    R.supply[CINDER]=10u;
    R.inventory[CINDER]=10u;
    R.site[DISTRICT].fault=RUIN;
    R.site[DISTRICT].strength=4u;
    Realm common=R;
    uint8_t ask=hours_market_ask(CINDER), bid=hours_market_bid(CINDER);
    uint8_t surety=campaign_surety_rate();
    for (uint8_t rank=0;rank<=HOURS_LEVELS;++rank) {
        R=common;
        set_level(HX_ACCOUNTING,rank);
        assert(campaign_bill(DISTRICT)==11u-rank);
        set_level(HX_BANKING,rank);
        assert(campaign_surety_rate()==surety-rank && campaign_surety()==surety-rank);
        set_level(HX_BROKERAGE,rank);
        assert(hours_market_ask(CINDER)==ask && hours_market_bid(CINDER)==bid+rank);
        HoursLot bought, resold;
        hours_market_depth(CINDER,1,5,65535u,&bought);
        R.supply[CINDER]-=5u;
        hours_market_depth(CINDER,0,5,65535u,&resold);
        assert(bought.filled==5u && resold.filled==5u);
        assert(bought.total-resold.total==5u*(7u-rank));
        R.supply[CINDER]=common.supply[CINDER];
        HRS.quarter=0;
        uint16_t cash=R.cash;
        sign_order(ACT_SELL_GOOD,CINDER);
        assert(R.act_value==bid+rank && R.cash==cash+bid+rank);
        set_level(HX_FRANCHISE,rank);
        R.site[DISTRICT].fault=0;
        street_quote(frontage,&block);
        assert(block.cost==lot_price-rank);
        sign_order(ACT_BLOCK,frontage);
        assert(R.act_cost==block.cost);
        street_quote(frontage,&block);
        assert(block.tile.held);
    }
    set_level(HX_ACCOUNTING,5u);
    R.site[DISTRICT].fault=RUIN;
    R.site[DISTRICT].strength=0u;
    assert(campaign_bill(DISTRICT)==1u);
    printf("Capital ranks 0-V | bill $11–6; surety/pit $%u–%u; Cinder bid $%u–%u, ask $%u; frontage $%u–%u\n",
           surety,surety-5u,bid,bid+5u,ask,lot_price,lot_price-5u);
}

static void rank_service(void)
{
    opening();
    const uint8_t hire=hours_candidate_fee(3);
    lease(RELAY);
    at(CITY);
    uint8_t slot=officer(3,1);
    post(slot,RELAY);
    R.heat=9u;
    Realm common=R;
    uint8_t guard=hours_ward_guard(0);
    uint8_t politics=hours_risk(DISTRICT,HZ_POLITICS);
    for (uint8_t rank=0;rank<=HOURS_LEVELS;++rank) {
        R=common;
        set_level(HX_RECRUITING,rank);
        assert(hours_candidate_fee(3)==hire-rank);
        set_level(HX_MENTORING,rank);
        HRS.leader[slot].xp=48u;
        R.site[RELAY].gross=6u;
        hours_leaders_shift();
        assert(HRS.leader[slot].xp==49u+rank);
        set_level(HX_DIPLOMACY,rank);
        assert(hours_ward_guard(0)==guard+rank/2u);
        assert(hours_risk(DISTRICT,HZ_POLITICS)==politics-2u*rank);

        set_level(HX_DISCIPLINE,rank);
        HRS.leader[slot].corruption=20u;
        R.site[RELAY].fault=RAID;
        R.site[RELAY].gross=0;
        R.crisis=1;
        R.debt=10u;
        R.deadline=0;
        hours_loyalty_shift();
        assert(HRS.leader[slot].corruption==26u-rank);
        R.site[RELAY].officer=0;
        HRS.leader[slot].corruption=20u;
        hours_loyalty_shift();
        assert(HRS.leader[slot].corruption==(rank>=3u ? 19u : 20u));
        R.site[RELAY].officer=slot+1u;
        HRS.leader[slot].corruption=20u;
        R.site[RELAY].fault=0;
        R.debt=0;
        hours_loyalty_shift();
        assert(HRS.leader[slot].corruption==(rank ? 21u : 22u));
    }
    printf("Service ranks 0-V | hire $%u–%u; XP gain 1–6; crisis+arrears+fault corruption +6–1; Politics %u–%u, ward guard +0/0/1/1/2/2\n",
           hire,hire-5u,politics,politics-10u);
}

static void archive_prices(void)
{
    opening();
    Realm common=R;
    unsigned changes[HOURS_LEVELS]={0};
    unsigned tagged=0, linked=0, discounts=0, stacked=0;
    uint8_t example=NONE;
    for (uint8_t id=0;id<HOURS_CASES;++id) {
        for (uint8_t step=0;step<CASE_STEPS;++step) {
            HoursCaseRule rule;
            hours_case_rule(id,step,&rule);
            R=common;
            uint8_t dossier=rule.link!=NONE || rule.aid!=NONE;
            if (rule.archives) ++tagged;
            else if (dossier) ++linked;
            set_level(HX_ARCHIVES,0);
            uint8_t before=hours_case_price(&rule),previous=before;
            for (uint8_t rank=1;rank<=HOURS_LEVELS;++rank) {
                set_level(HX_ARCHIVES,rank);
                uint8_t next=hours_case_price(&rule);
                uint8_t discount=rule.archives || (rank==HOURS_LEVELS && dossier) ? rank : 0u;
                assert(next==(rule.cash>discount ? rule.cash-discount : 1u));
                if (next<previous) ++changes[rank-1u];
                previous=next;
            }
            discounts+=before-previous;
            if (rule.aid!=NONE) {
                HRS.cases[rule.aid]=rule.verdict;
                uint8_t next=hours_case_price(&rule);
                assert(next==(previous>rule.discount ? previous-rule.discount : 1u));
                if (next<previous) ++stacked;
            }
            if (example==NONE && previous<before && !rule.archives &&
                step<CASE_FIRST_VERDICT && rule.link!=NONE && rule.world==CASE_FREE)
                example=HOURS_CASE_ARG(id,step);
        }
    }
    assert(tagged && linked && changes[0] && changes[3] && changes[4]);
    assert(stacked && example!=NONE);
    unsigned paid[2];
    HoursCaseRule rule;
    hours_case_rule(example&31u,example>>5,&rule);
    for (uint8_t n=0;n<2u;++n) {
        R=common;
        at(rule.at);
        set_level(HX_ARCHIVES,4u+n);
        memset(R.inventory,10,sizeof R.inventory);
        memset(HRS.standing,80,sizeof HRS.standing);
        HRS.cases[example&31u]=example>>5;
        refusal(ACT_CASE,example,NEED_BOOKS);
        HRS.cases[rule.link]=rule.minimum;
        uint16_t cash=R.cash;
        sign_order(ACT_CASE,example);
        paid[n]=R.act_cost;
        assert(R.cash+paid[n]==cash && HRS.cases[example&31u]==(example>>5)+1u);
    }
    assert(paid[1]<paid[0]);
    printf("Archives | %u tagged, %u additional linked, successive discounts %u/%u/%u/%u/%u, summed $%u before aid; case %u step %u from $%u to $%u\n",
           tagged,linked,changes[0],changes[1],changes[2],changes[3],changes[4],discounts,
           example&31u,example>>5,paid[0],paid[1]);
}

static void warding(void)
{
    opening();
    at(PEAK);
    R.victory=R.pact=R.crisis=1;
    R.agitation=95u;
    R.clock=28u;
    Realm common=R;
    unsigned change[HOURS_LEVELS][3]={{0}};
    unsigned zero[3]={0};
    for (uint8_t sleeper=0;sleeper<3u;++sleeper) {
        for (uint8_t route=1;route<=3u;++route) {
            for (uint8_t round=0;round<3u;++round) {
                for (uint8_t offer=0;offer<3u;++offer) {
                    uint8_t previous=255u;
                    for (uint8_t rank=0;rank<=HOURS_LEVELS;++rank) {
                        R=common;
                        R.sleeper=sleeper;
                        R.patron=(sleeper+1u)%3u;
                        set_level(HX_WARDING,rank);
                        sign_order(ACT_RITE,route);
                        R.round=round;
                        R.strength=15u;
                        R.leverage=1u;
                        uint8_t ware=campaign_toll(route,round);
                        R.inventory[ware]=1u;
                        uint8_t power=campaign_danger();
                        sign_order(ACT_ADVANCE,offer);
                        assert(R.round==round+1u && R.strength+R.act_value==15u);
                        assert(R.act_value==(offer==0u ? (power>2u ? power-2u : 0u) :
                                             offer==1u ? power-1u : power+2u));
                        assert(R.act_value<=previous);
                        if (rank && R.act_value<previous) ++change[rank-1u][offer];
                        if (rank==HOURS_LEVELS && !R.act_value) ++zero[offer];
                        previous=R.act_value;
                    }
                }
            }
        }
    }
    for (uint8_t offer=0;offer<3u;++offer) {
        assert(change[0][offer] && change[2][offer]);
        printf("Warding | offer %u, hurt decreases in %u/%u/%u/%u/%u of 27 matched rite states; rank V zero harm in %u\n",
               offer,change[0][offer],change[1][offer],change[2][offer],change[3][offer],change[4][offer],zero[offer]);
    }
}

static void rank_state(void)
{
    opening();
    at(CITY);
    R.heat=5u;
    uint8_t crime=hours_risk(DEPOT_YARD,HZ_CRIME);
    for (uint8_t rank=0;rank<=HOURS_LEVELS;++rank) {
        set_level(HX_WATCH,rank);
        assert(hours_risk(DEPOT_YARD,HZ_CRIME)==crime-2u*rank);
        set_level(HX_PATRONAGE,rank);
        HoursFavour q;
        hours_favour_quote(HF_UNION,&q);
        assert(q.result==OKAY && q.after==64u+rank);
    }
    archive_prices();
    warding();
}

static void rank_consumers(void)
{
    rank_workings();
    rank_industry();
    rank_capital();
    rank_service();
    rank_state();
}
