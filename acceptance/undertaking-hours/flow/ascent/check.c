/* The host fixture exercises the production control, model and compositor. */
#define main flow_layout_main
#include "../layout.c"
#undef main
#include "type.h"

static void ascent_card(uint8_t route,uint8_t leaf)
{
    open_card(PG_PATHS,0);
    U.tab=route-SEALED;
    U.leaf=leaf;
    page_build();
    assert(U.tabs==3u && U.leaves==3u && U.bar);
    inspect();
}

static void check_link(uint8_t y,uint8_t page,uint8_t ref)
{
    U.cursor=find_choice(page,ref);
    assert(U.row[U.cursor]==y);
    Realm before=R;
    uint8_t tab=U.tab,leaf=U.leaf,choice=U.cursor;
    press(UI_A);
    assert(U.page==page && U.ref==ref);
    assert(!memcmp(&before,&R,sizeof R));
    press(UI_B);
    assert(U.page==PG_PATHS && U.tab==tab && U.leaf==leaf && U.cursor==choice);
    assert(!memcmp(&before,&R,sizeof R));
}

static void holds(uint8_t y,uint8_t good,uint8_t need,uint8_t held,uint8_t round)
{
    char expected[40];
    if (round) snprintf(expected,sizeof expected,"[i] %u. %s Need %u  Held %u",round,wares[good],need,held);
    else snprintf(expected,sizeof expected,"[i] %s Need %u  Held %u",wares[good],need,held);
    if (strcmp(U.line[y],expected))
        fprintf(stderr,"Stock at tab %u, leaf %u, row %u (%s) differs from %s\n",U.tab,U.leaf,y,U.line[y],expected);
    assert(!strcmp(U.line[y],expected));
    check_link(y,PG_MANUAL,HI_GOOD_BASE+good);
}

static void check_provisions(void)
{
    opening(0x974eu);
    at(CITY);
    for (uint8_t good=0;good<GOODS;++good) R.inventory[good]=good+1u;
    R.inventory[TONIC]=1u;
    static char dormant[3][3][18][40];
    for (uint8_t sleeper=0;sleeper<SPIRITS;++sleeper) {
        R.sleeper=sleeper;
        for (uint8_t route=SEALED;route<=ASCENDED;++route) for (uint8_t leaf=0;leaf<3u;++leaf) {
            ascent_card(route,leaf);
            if (!sleeper) memcpy(dormant[route-SEALED][leaf],U.line,sizeof U.line);
            else for (uint8_t y=0;y<18u;++y)
                assert(!strcmp(dormant[route-SEALED][leaf][y],U.line[y]));
        }
    }
    ascent_card(USURPED,0);
    holds(5,TONIC,2,1,0);
    ascent_card(USURPED,1);
    holds(13,TONIC,2,1,0);
    assert(!strcmp(U.line[2],"[i] Clock dormant until waking"));
    check_link(4,PG_COUNCIL,0);

    R.crisis=1;
    R.clock=21;
    for (uint8_t sleeper=0;sleeper<SPIRITS;++sleeper) {
        R.sleeper=sleeper;
        R.patron=(sleeper+1u)%SPIRITS;
        R.pact=0;
        ascent_card(USURPED,0);
        holds(5,TONIC,2,1,0);
        for (uint8_t ore=0;ore<SPIRITS;++ore) {
            char expected[40];
            snprintf(expected,sizeof expected,"[i] %s  Held %u",wares[ore],R.inventory[ore]);
            if (ore==sleeper) assert(strcmp(U.line[8],expected) && strcmp(U.line[9],expected));
            else assert(!strcmp(U.line[ore<sleeper ? 8u+ore : 7u+ore],expected));
        }
        R.pact=1;
        ascent_card(USURPED,0);
        holds(5,TONIC,1,1,1);
        holds(8,R.patron,1,R.inventory[R.patron],2);
        holds(9,SEAL,1,7,3);
        ascent_card(SEALED,0);
        holds(5,sleeper&1u ? COIL : GLASS,1,sleeper&1u ? 6u : 4u,1u);
        holds(6,sleeper&1u ? GLASS : COIL,1,sleeper&1u ? 4u : 6u,2u);
        holds(7,SEAL,1,7,3);
        ascent_card(ASCENDED,0);
        if (sleeper==ICHOR) holds(5,ICHOR,2,3,0);
        else {
            holds(5,sleeper,1,R.inventory[sleeper],1);
            holds(6,ICHOR,1,3,2);
        }
        holds(7,SEAL,1,7,3);
    }
}

static void check_resolve(void)
{
    static const uint8_t witnesses[]={HR_NAME_CLAPPER,HR_PASSING_RING,HR_PEARL_LOCKET};
    static const char *const cases[]={"The Last Name","The Road as Witness","Ada's Winter Face"};
    opening(0x13ebu);
    at(PEAK);
    R.crisis=R.victory=1;
    R.clock=33;
    R.leverage=99;
    R.regent=1;
    R.officer[0].dead=ALIVE;
    R.officer[0].hired=1;
    R.trial_chapel=2;
    HRS.science[HX_BINDING]=HRS.science[HX_WARDING]=HRS.science[HX_CHEMISTRY]=5;
    HRS.cases[HR_STILL_CLOCK]=CASE_CLOSED;
    assert(hours_award(HR_STILL_CLOCK,0));
    for (uint8_t route=SEALED;route<=ASCENDED;++route) {
        uint8_t id=witnesses[route-SEALED];
        uint8_t verdict=route==USURPED;
        HRS.cases[id]=CASE_CLOSED+verdict;
        assert(hours_award(id,verdict));
        ascent_card(route,2);
        assert(!strcmp(U.line[2],verdict ? "[i] Starting resolve now 12" : "[i] Starting resolve now 13"));
        assert(!strcmp(U.line[12],cases[route-SEALED]));
        check_link(12,PG_CASE,id);
        assert(!strcmp(U.line[14],"Strix's Spare Hour"));
        check_link(14,PG_CASE,HR_STILL_CLOCK);
        assert(!strcmp(U.line[13],"[i] Still Clock +6 shifts"));
        visit_options();
    }
    open_card(PG_MOUNT,0);
    page_build();
    inspect();
    for (uint8_t route=SEALED;route<=ASCENDED;++route) assert(U.row[find_choice(OP_ACTION+ACT_RITE,route)]==11u+route);
    U.cursor=find_choice(PG_PATHS,0);
    press(UI_A);
    assert(U.page==PG_PATHS);
    press(UI_B);
    assert(U.page==PG_MOUNT && U.cursor==find_choice(PG_PATHS,0));
    read_with_dpad(PG_PATHS,0);
}

static void route_ready(uint8_t from,uint8_t quarter)
{
    opening(0x13ebu);
    at(from);
    R.cash=65535;
    R.crisis=1;
    R.agitation=96;
    R.sleeper=ICHOR;
    R.site[HOME_PIT].owned=R.site[RED_PIT].owned=1;
    for (uint8_t ward=0;ward<WARDS;++ward) {
        R.site[DISTRICT+ward].owned=1;
        R.site[DISTRICT+ward].timer=100;
        R.votes[ward]=5;
    }
    R.site[HOME_PIT].timer=R.site[RED_PIT].timer=100;
    memset(R.inventory,9,sizeof R.inventory);
    R.inventory[TONIC]=2;
    HRS.quarter=quarter;
    HRS.science[HX_WARDING]=5;
}

static void cost_is(uint8_t bells)
{
    char expected[40];
    snprintf(expected,sizeof expected,"[i] Bells before last trial %u",bells);
    assert(!strcmp(U.line[12],expected));
}

static void check_journey(void)
{
    for (uint8_t quarter=0;quarter<4u;++quarter) {
        route_ready(RELAY,quarter);
        uint8_t first=campaign_turns(R.home,R.posts[CITY]);
        uint8_t second=campaign_turns(R.posts[CITY],R.posts[CHAPEL]);
        uint8_t third=campaign_turns(R.posts[CHAPEL],R.posts[PEAK]);
        uint8_t cost=first+second+third+2u+(quarter>=2u);
        R.clock=cost;
        ascent_card(USURPED,1);
        cost_is(cost);
        assert(!strcmp(U.line[14],"The clock is too short."));
        assert(!strcmp(U.line[15],"Assumes election on arrival."));
        check_link(4,PG_RIDE,R.posts[CITY]);
        R.clock=cost+1u;
        ascent_card(USURPED,1);
        assert(!strcmp(U.line[14],"The clock fits this route."));
        assert(campaign_act(ACT_TRAVEL,R.posts[CITY])==OKAY);
        assert(R.clock==cost+1u-first && HRS.quarter==quarter);
        assert(campaign_act(ACT_STAND,0)==OKAY && R.victory && R.inventory[SEAL]==9u);
        ascent_card(USURPED,1);
        check_link(6,PG_RIDE,R.posts[CHAPEL]);
        assert(campaign_act(ACT_TRAVEL,R.posts[CHAPEL])==OKAY);
        ascent_card(USURPED,1);
        check_link(6,PG_CHAPEL,0);
        assert(campaign_act(ACT_PACT,CINDER)==OKAY && R.inventory[TONIC]==1u);
        assert(HRS.quarter==(quarter+2u)%4u && R.clock==third+3u);
        ascent_card(USURPED,1);
        check_link(8,PG_RIDE,R.posts[PEAK]);
        holds(13,TONIC,1,1,0);
        assert(campaign_act(ACT_TRAVEL,R.posts[PEAK])==OKAY && R.clock==3u);
        assert(campaign_act(ACT_RITE,USURPED)==OKAY && R.clock==3u);
        assert(campaign_act(ACT_ADVANCE,0)==OKAY && R.clock==2u && R.inventory[TONIC]==0u);
        assert(campaign_act(ACT_ADVANCE,0)==OKAY && R.clock==1u);
        assert(campaign_act(ACT_ADVANCE,0)==OKAY && R.clock==1u && R.ending==USURPED);
    }
    route_ready(PEAK,3);
    R.victory=1;
    R.clock=2;
    ascent_card(SEALED,1);
    cost_is(2);
    assert(!strcmp(U.line[14],"The clock is too short."));
    check_link(8,PG_MOUNT,0);
    assert(campaign_act(ACT_RITE,SEALED)==OKAY);
    assert(campaign_act(ACT_ADVANCE,0)==OKAY && R.clock==1u);
    assert(campaign_act(ACT_ADVANCE,0)==OKAY && R.ending==DEVOURED);
}

int main(void)
{
    check_provisions();
    check_resolve();
    check_journey();
    printf("%u planner cards, %u rows, %u px max, %u dropped marks, %u failures\n",
        cards,rows,widest[PG_PATHS],dropped[PG_PATHS],failures);
    printf("%u help returns, %u tab moves, %u chunk moves\n",help_returns,tab_moves,chunk_moves);
    printf("Widest row %u: %s\n",wide_at[PG_PATHS][3],plain(wide_line[PG_PATHS]));
    assert(!dropped[PG_PATHS]);
    return failures!=0;
}
