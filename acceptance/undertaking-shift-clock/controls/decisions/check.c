#include "album.h"
#include "face.h"
#include "hours/hours.h"
#include "hours/risk.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

Album album;

static void quote(uint8_t want)
{
    Realm before=R;
    memset(&U,0,sizeof U);
    assert(hours_canvass_review(0)==want);
    assert(!memcmp(&R,&before,sizeof R));
    assert(!U.invalid);
    for (uint8_t y=0;y<18;++y) {
        unsigned width=5;
        for (const unsigned char *p=(const unsigned char *)U.line[y];*p;++p)
            width+=advance[*p-32u];
        assert(width<160u);
    }
}

int main(void)
{
    sim_init(0x51a7);
    house_reset();
    campaign_ready();
    house.condition=WORKING;
    house_enter();
    R.where=CITY;
    R.cash=65535u;
    R.agitation=94u;
    HRS.quarter=3u;
    R.site[DISTRICT].owned=1;
    R.site[DISTRICT+1u].owned=1;
    R.votes[0]=2u;
    R.votes[1]=3u;
    R.chartered=3u;
    quote(OKAY);
    assert(!U.line[13][0]);
    R.chartered=4u;
    quote(OKAY);
    assert(strstr(U.line[13],"may wake"));
    assert(strstr(U.line[9],"2/5 to 3/5"));
    assert(strstr(U.line[14],"1 shift"));
    assert(!hours_time(ACT_CANVASS,0));
    uint8_t cost=campaign_canvass_price(0);
    R.cash=cost-1u;
    quote(SHORT_CASH);
    assert(!U.line[14][0]);
    uint16_t turn=R.turn;
    assert(campaign_act(ACT_CANVASS,0)==SHORT_CASH);
    assert(R.turn==turn && HRS.quarter==3u && R.votes[0]==2u);
    R.cash=cost;
    R.site[DISTRICT].fault=RAID;
    quote(CLOSED);
    assert(campaign_act(ACT_CANVASS,0)==CLOSED);
    R.site[DISTRICT].fault=CLEAR;
    R.crisis=1;
    R.clock=2;
    quote(OKAY);
    assert(strstr(U.line[12],"1 shift left"));
    R.clock=1;
    quote(OKAY);
    assert(strstr(U.line[12],"last shift"));
    assert(campaign_act(ACT_CANVASS,0)==OKAY);
    assert(R.turn==turn+1u && HRS.quarter==3u && R.act_cost==cost && R.ending==DEVOURED);

    const uint8_t cato[]={4,7,0,1}, patrol[]={2,0,0,0}, full[]={25,11,15,13};
    assert(hours_quiet(cato)==52 && hours_quiet(patrol)==62 && hours_quiet(full)==0);
    puts("PASS Canvass quotes preserve the Realm, warn conditionally, handle short cash and closed wards, and keep the full-shift deadline");
    puts("PASS Quiet totals use the complement of all four normalized hazard intervals");
    return 0;
}
