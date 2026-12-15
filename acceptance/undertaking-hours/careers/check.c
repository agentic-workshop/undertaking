#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "hours/leaders.h"
#include "hours/standing.h"

static void promote(uint8_t slot,uint8_t expected)
{
    Realm before=R;
    uint8_t fee=hours_rank_cost(slot);
    assert(hours_leader_order(ACT_RANK,slot)==expected);
    if (expected==OKAY) {
        assert(R.cash==before.cash-fee && R.act_cost==fee);
        assert(HRS.leader[slot].rank==before.hours.leader[slot].rank+1u);
    } else assert(memcmp(&before,&R,sizeof R)==0);
}

void check_careers(void)
{
    campaign_start(0x51A7);
    R.ready=1;
    R.cash=1000;
    R.site[HOME_PIT].owned=R.site[RELAY].owned=1;
    assert(hours_leader_order(ACT_RECRUIT,0)==OKAY);
    assert(hours_leader_order(ACT_RECRUIT,1)==OKAY);
    assert(campaign_manage(ACT_ASSIGN,HOURS_ASSIGN(HOME_PIT,1))==OKAY);
    assert(campaign_manage(ACT_ASSIGN,HOURS_ASSIGN(RELAY,2))==OKAY);
    assert(hours_quirk(0)==HQ_PRACTICAL);
    uint8_t old_mine=campaign_ability(0,HOME_PIT),old_ward=campaign_ability(0,DISTRICT);
    promote(0,NOT_READY);
    hours_leaders_shift();
    assert(!HRS.leader[0].xp && !HRS.leader[1].xp);
    for (uint8_t i=0;i<24u;++i) {
        R.site[HOME_PIT].gross=R.site[RELAY].gross=1;
        hours_leaders_shift();
    }
    assert(HRS.leader[0].xp==24u && HRS.leader[1].xp==24u);
    assert(hours_level_earned(0)==2u && hours_level_earned(1)==2u);
    assert(HRS.leader[0].talent==4u && HRS.leader[1].talent==5u);
    assert(campaign_ability(0,HOME_PIT)==old_mine+3u);
    assert(campaign_ability(0,DISTRICT)==old_ward);
    uint8_t before_works=campaign_ability(0,HOME_PIT);
    uint8_t before_voice=hours_ward_guard(0);
    assert(hours_leader_order(ACT_OFFICE,(HO_WORKS<<4)|2u)==OKAY);
    assert(campaign_ability(0,HOME_PIT)==before_works+1u);
    assert(hours_office(HO_WORKS)==2u && hours_appointment(1)==RELAY);
    assert(hours_leader_order(ACT_OFFICE,(HO_VOICE<<4)|2u)==OKAY);
    assert(campaign_ability(0,HOME_PIT)==before_works);
    assert(!hours_office(HO_WORKS) && hours_office(HO_VOICE)==2u);
    assert(hours_ward_guard(0)==before_voice+1u);
    assert(hours_leader_order(ACT_OFFICE,HO_VOICE<<4)==OKAY);
    assert(hours_ward_guard(0)==before_voice);
    uint8_t before_purse=campaign_cost(HOME_PIT);
    assert(hours_leader_order(ACT_OFFICE,(HO_PURSE<<4)|2u)==OKAY);
    assert(campaign_cost(HOME_PIT)==before_purse-1u);
    R.agitation=52u;
    uint8_t before_lantern=hours_risk(HOME_PIT,HZ_DARK);
    assert(before_lantern>=2u);
    assert(hours_leader_order(ACT_OFFICE,(HO_LANTERN<<4)|2u)==OKAY);
    assert(campaign_cost(HOME_PIT)==before_purse);
    assert(hours_risk(HOME_PIT,HZ_DARK)==before_lantern-2u);
    assert(hours_leader_order(ACT_OFFICE,HO_LANTERN<<4)==OKAY);
    assert(hours_risk(HOME_PIT,HZ_DARK)==before_lantern);
    R.cash=0;
    promote(0,SHORT_CASH);
    R.cash=100;
    promote(0,OKAY);
    assert(HRS.leader[0].xp==24u && hours_level_earned(0)==2u);
    assert(campaign_ability(0,HOME_PIT)==before_works+1u);
    promote(0,NOT_READY);
    R.officer[0].dead=UNREPORTED;
    promote(0,NO_OFFICER);
    R.officer[0].dead=ALIVE;
    for (uint8_t rank=0;rank<=HOURS_LEVELS;++rank) {
        HRS.science[HX_MENTORING]=rank;
        uint8_t xp=HRS.leader[1].xp;
        hours_leader_service(1,RELAY,1);
        assert(HRS.leader[1].xp==xp+1u+rank);
        assert(HRS.leader[1].talent==5u);
    }
    HRS.leader[1].xp=252u;
    hours_leader_service(1,RELAY,6u);
    assert(HRS.leader[1].xp==255u && hours_level_earned(1)==5u);

    HRS.science[HX_RECRUITING]=0;
    uint8_t base=hours_candidate_fee(20);
    for (uint8_t rank=1;rank<=HOURS_LEVELS;++rank) {
        HRS.science[HX_RECRUITING]=rank;
        assert(hours_candidate_fee(20)==base-rank);
    }
    printf("Mine and rail service produced separate specialties. Promotion and the four offices changed live outcomes.\n");
}
