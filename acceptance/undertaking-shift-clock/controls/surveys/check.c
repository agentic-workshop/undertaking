/* Public filings and private bargains. Inspecting the paper is free.
 * In particular, the Veil's reprieve applies BEFORE the signing bell. */
#include "album.h"
#include "country.h"
#include "face.h"
#include "hours/hours.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

Album album;
static unsigned papers,blocked,rescues,shortcuts;
static void inspect(uint8_t where,uint8_t clock,uint8_t arg)
{
    campaign_start(0);
    R.ready=1;
    R.home=R.focus=where;
    R.where=NONE;
    R.cash=100;
    R.agitation=20;
    R.creditor=3;
    R.debt=30;
    R.deadline=12;
    R.crisis=clock!=0;
    R.clock=clock;
    HRS.quarter=3;
    const Realm before=R;
    const House contract=house;
    const SimState shaft=mine_sim;
    memset(&U,0,sizeof U);
    U.arg=arg;
    country_review();
    assert(!memcmp(&R,&before,sizeof R));
    assert(!memcmp(&house,&contract,sizeof house));
    assert(!memcmp(&mine_sim,&shaft,sizeof mine_sim));
    assert(!U.invalid && U.choices==1);
    ++papers;
    for (uint8_t y=0;y<18u;++y) {
        unsigned width=5;
        for (const unsigned char *p=(const unsigned char *)U.line[y];*p;++p)
            width+=*p>=128u ? 8u : advance[*p-32u];
        if (width>=160u) fprintf(stderr,"Width %u on row %u: %s\n",width,y,U.line[y]);
        assert(width<160u);
    }
    if (U.opcode[0]==OP_BACK) {
        assert(arg);
        uint8_t result=campaign_act(ACT_SURVEY,arg);
        if (clock>30u) assert(result==FULL && strstr(U.line[14],"30 shifts"));
        else assert(clock && clock<=3u && result==RISK && strstr(U.line[14],"4 shifts"));
        assert(R.turn==before.turn && R.cash==before.cash && R.clock==clock);
        ++blocked;
        return;
    }
    assert(U.opcode[0]==OP_ACCEPT);
    assert(campaign_act(ACT_SURVEY,arg)==OKAY);
    assert(R.turn==before.turn+1u && HRS.quarter==3u);
    if (!clock) {
        assert(strstr(U.line[14],"Time") && strstr(U.line[14],"1 shift"));
        return;
    }
    if (R.act_cost==7u) {
        assert(arg && R.clock==clock+2u && !R.ending);
        assert(strstr(U.line[13],"3 shifts on clock"));
        if (clock==1u) ++rescues;
    }
    if (strstr(U.line[13],"Clock -2 more")) {
        assert(clock>3u && R.clock==clock-3u && !R.ending);
        assert(strstr(U.line[14],"3 shifts"));
        ++shortcuts;
    }
    if (R.ending) {
        assert(clock==1u && R.ending==DEVOURED && strstr(U.line[14],"Last shift."));
    } else {
        char display[36];
        snprintf(display,sizeof display," %u left after signing",(unsigned)R.clock);
        assert(strstr(U.line[14],display) && !strstr(U.line[14],"Last shift."));
    }
}
int main(void)
{
    static const uint8_t clocks[]={0,1,2,3,4,9,10,11,29,30,31,32};
    sim_init(0x51a7);
    house_reset();
    campaign_ready();
    house.condition=WORKING;
    house_enter();
    campaign_start(0);
    for (uint8_t h=0;h<HEXES;++h) {
        if (campaign_at(h)!=NONE) continue;
        for (uint8_t c=0;c<sizeof clocks;++c) {
            inspect(h,clocks[c],0);
            inspect(h,clocks[c],1);
        }
    }
    assert(papers==27u*2u*sizeof clocks && rescues && shortcuts && blocked);
    printf("PASS %u papers, %u blocked, %u last-shift rescues, %u three-shift costs\n",
           papers,blocked,rescues,shortcuts);
}
