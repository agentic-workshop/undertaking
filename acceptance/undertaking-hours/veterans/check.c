#include <assert.h>
#include <stdio.h>
#include <string.h>
#define HOUSE_LETTERPRESS_MARKS
#include "type.h"
#include "hours/leaders.h"
#include "hours/sheets.h"
#include "face.h"

static struct {
    uint8_t line[320], invalid;
} v;
#include "letterpress.h"

/* Host stand-ins for the display and pad hardware. */
void ui_init(void) {}
void page_beep(uint8_t n) { (void)n; }
void page_motion(void) {}
void page_point(void) {}
void page_render(uint8_t n) { (void)n; }
void hal_vsync(void) {}
uint8_t hal_pad(void) { return 0; }

static void fresh(void)
{
    sim_init(0x51A7);
    house_reset();
    campaign_ready();
    campaign_open();
    R.cash=1000u;
    assert(hours_leader_order(ACT_RECRUIT,0)==OKAY);
}

static void appoint(uint8_t site,uint8_t seat)
{
    if (site<TITLES) R.site[site].owned=1;
    assert(campaign_manage(ACT_ASSIGN,HOURS_ASSIGN(site,seat))==OKAY);
}

static void collect(uint8_t site,uint8_t xp)
{
    appoint(site,1);
    for (uint8_t shift=0;shift<xp;++shift) {
        if (site<TITLES) R.site[site].gross=1;
        hours_leaders_shift();
    }
}

static void press(uint8_t key)
{
    page_key(key);
    page_build();
    assert(!U.invalid);
}

static void sheet(const char *name,const char *terms)
{
    Realm before=R;
    memset(&U,0,sizeof U);
    U.page=PG_SHEET;
    U.ref=SHEET_PERSON;
    U.anchor=NONE;
    page_build();
    press(UI_RIGHT);
    assert(U.tab==HST_WORK && U.leaf==0);
    assert(!strncmp(U.line[9],"[i] Veteran ",12u));
    assert(!strcmp(U.line[9]+12u,name));
    assert(!strcmp(U.line[10],terms));
    assert(!strncmp(U.line[14],"[i] Regency ",12u));
    assert(strstr(U.line[7],"Practical active"));
    assert(strstr(U.line[8],"Mine craft"));
    assert(U.choices<=12u);
    for (uint8_t y=0;y<18u;++y)
        assert(measure(U.line[y])<=(U.style[y]==4u ? 138u : 150u));
    while (U.cursor+1u<U.choices && U.row[U.cursor]!=9u) press(UI_DOWN);
    uint8_t selection=U.cursor;
    assert(U.row[selection]==9u && U.opcode[selection]==PG_MANUAL && U.param[selection]==HI_QUIRK);
    press(UI_A);
    assert(U.page==PG_MANUAL && U.ref==HI_QUIRK);
    press(UI_B);
    assert(U.page==PG_SHEET && U.ref==SHEET_PERSON && U.tab==HST_WORK && !U.leaf);
    assert(U.cursor==selection && U.row[selection]==9u && !memcmp(&before,&R,sizeof R));
}

static void workplaces(void)
{
    static const struct {
        uint8_t post,id,gain,loss;
        const char *name,*terms;
    } cases[]={
        {HOME_PIT,HDV_PITWISE,HOME_PIT,CITY_COUNCIL,"Pitwise","+1 Mine  -1 Regency"},
        {RED_PIT,HDV_SHAFT,HOME_PIT,DISTRICT,"Shaft hardened","+1 Mine  -1 Ward"},
        {DEEP_PIT,HDV_SHAFT,HOME_PIT,DISTRICT,"Shaft hardened","+1 Mine  -1 Ward"},
        {DEPOT_YARD,HDV_YARD,RELAY,HOME_PIT,"Yard marshal","+1 Rail  -1 Mine"},
        {RELAY,HDV_WIRE,RELAY,DISTRICT,"Wire keeper","+1 Rail  -1 Ward"},
        {DISTRICT,HDV_WARD,DISTRICT,RELAY,"Ward broker","+1 Ward  -1 Rail"},
        {DISTRICT+1u,HDV_WARD,DISTRICT,RELAY,"Ward broker","+1 Ward  -1 Rail"},
        {DISTRICT+2u,HDV_WARD,DISTRICT,RELAY,"Ward broker","+1 Ward  -1 Rail"},
        {DISTRICT+3u,HDV_WARD,DISTRICT,RELAY,"Ward broker","+1 Ward  -1 Rail"},
        {CITY_COUNCIL,HDV_CHAMBER,CITY_COUNCIL,HOME_PIT,"Chamber hand","+1 Regency  -1 Mine"}
    };
    static const uint8_t posts[]={HOME_PIT,RELAY,DISTRICT,CITY_COUNCIL};
    for (uint8_t i=0;i<sizeof cases/sizeof cases[0];++i) {
        fresh();
        collect(HOME_PIT,47u);
        HoursLeader *leader=&HRS.leader[0];
        assert(leader->xp==47u && leader->talent==4u);
        uint8_t ability[4],filed[4];
        for (uint8_t n=0;n<4u;++n) {
            ability[n]=campaign_ability(0,posts[n]);
            filed[n]=hours_leader_filed(0,posts[n]);
        }
        uint16_t rng=R.rng;
        collect(cases[i].post,1u);
        assert(R.rng==rng);
        uint8_t earned=(cases[i].id<<HOURS_DISPOSITION_SHIFT)|4u;
        assert(leader->xp==48u && leader->talent==earned && hours_level_earned(0)==3u);
        for (uint8_t n=0;n<4u;++n) {
            int adjustment=(posts[n]==cases[i].gain)-(posts[n]==cases[i].loss);
            assert(campaign_ability(0,posts[n])==ability[n]+adjustment);
            assert(hours_leader_filed(0,posts[n])==filed[n]+adjustment);
        }
        sheet(cases[i].name,cases[i].terms);
        collect(cases[i].loss,12u);
        assert(leader->xp==60u && leader->talent==earned);
        assert(hours_sane());
    }
    puts("All ten appointments produced their expected six veteran traits and live/filed effects.");
}

static void field_and_regency(void)
{
    fresh();
    collect(HOME_PIT,47u);
    campaign_detail(HOME_PIT);
    R.field_timer=FIELD_TICKS-1u;
    ++mine_sim.sold;
    mine_sim.revenue+=12u;
    campaign_tick();
    assert(HRS.leader[0].xp==48u && HRS.leader[0].talent==0x14u);
    assert(R.site[HOME_PIT].gross==12u && !R.field_timer);

    fresh();
    collect(HOME_PIT,47u);
    appoint(CITY_COUNCIL,1);
    assert(campaign_next()==OKAY);
    assert(R.regent==1u && HRS.leader[0].xp==48u && HRS.leader[0].talent==0x64u);
    puts("A field bell with credited freight and a city regency crossed the threshold.");
}

static void interrupted_and_inherited(void)
{
    fresh();
    collect(HOME_PIT,47u);
    R.site[HOME_PIT].fault=BELT;
    hours_leaders_shift();
    assert(HRS.leader[0].xp==47u && HRS.leader[0].talent==4u);
    R.site[HOME_PIT].fault=CLEAR;
    R.site[HOME_PIT].gross=0;
    hours_leaders_shift();
    assert(HRS.leader[0].xp==47u && HRS.leader[0].talent==4u);
    appoint(HOME_PIT,0);
    assert(campaign_manage(ACT_TRAVEL,R.posts[RELAY])==OKAY && R.where==RELAY);
    assert(HRS.leader[0].xp==47u && HRS.leader[0].talent==4u);
    collect(DISTRICT,1u);
    assert(HRS.leader[0].xp==48u && HRS.leader[0].talent==0x54u);

    fresh();
    R.officer[0].victories=9u;
    hours_init(1);
    assert(HRS.leader[0].xp==54u && !HRS.leader[0].talent && hours_sane());
    assert(campaign_ability(0,RELAY)==hours_leader_filed(0,RELAY));
    hours_leader_service(0,RELAY,0);
    hours_leader_service(0,NONE,1);
    hours_leaders_shift();
    assert(HRS.leader[0].xp==54u && !HRS.leader[0].talent);
    collect(RELAY,1u);
    assert(HRS.leader[0].xp==55u && HRS.leader[0].talent==0x45u);
    HRS.science[HX_MENTORING]=5u;
    hours_leader_service(0,RELAY,255u);
    assert(HRS.leader[0].xp==255u && HRS.leader[0].talent==0x45u);
    puts("Faults and idle travel deferred the threshold. A legacy veteran earned both traits on duty.");
}

static void reports_and_retirement(void)
{
    fresh();
    collect(HOME_PIT,44u);
    appoint(RELAY,1);
    Holding *relay=&R.site[RELAY];
    Realm before=R;
    /* Select a deed RNG state that produces a payable relay incident. */
    for (uint16_t seed=1;seed<=256u;++seed) {
        R=before;
        R.rng=seed;
        campaign_incident(RELAY);
        if (relay->last==EV_FIX) break;
    }
    assert(relay->last==EV_FIX && R.officer[0].victories==1u);
    assert(HRS.leader[0].xp==50u && HRS.leader[0].talent==0x44u);
    assert(hours_leader_order(ACT_RECRUIT,1)==OKAY && !HRS.leader[1].talent);
    appoint(RELAY,2);
    campaign_report(RELAY,0);
    assert(relay->due && relay->letter.incident==EV_FIX && relay->letter.officer==2u);
    campaign_deliver(RELAY);
    assert(HRS.leader[0].xp==50u && HRS.leader[0].talent==0x44u && !HRS.leader[1].xp);
    appoint(RELAY,0);
    assert(campaign_act(ACT_RETIRE_STAFF,1)==OKAY);
    assert(hours_candidate_signed(1) && hours_candidate_seat(1)==NONE);
    assert(hours_leader_order(ACT_RECRUIT,1)==ALREADY);
    assert(hours_leader_order(ACT_RECRUIT,2)==OKAY && !HRS.leader[1].talent);
    assert(HRS.leader[0].talent==0x44u);

    appoint(RELAY,1);
    campaign_files();
    assert(campaign_save()==OKAY && !campaign_volatile());
    campaign_start(0x18EF);
    assert(campaign_restore()==OKAY && R.seed==0x51A7);
    assert(HRS.leader[0].xp==50u && HRS.leader[0].talent==0x44u);
    assert(hours_appointment(0)==RELAY);
    uint8_t filed=hours_leader_filed(0,RELAY);
    relay->fault=BELT;
    relay->since=4;
    relay->strength=5;
    campaign_incident(RELAY);
    assert(R.officer[0].dead==UNREPORTED && !campaign_ability(0,RELAY));
    assert(hours_leader_filed(0,RELAY)==filed && hours_retirement_check(0)==NO_OFFICER);
    hours_leader_service(0,RELAY,1);
    assert(HRS.leader[0].xp==50u && HRS.leader[0].talent==0x44u);
    campaign_report(RELAY,0);
    assert(relay->due && relay->letter.incident==EV_KILLED);
    campaign_deliver(RELAY);
    assert(R.officer[0].dead==DEAD && !hours_leader_filed(0,RELAY) && !relay->officer);
    puts("The rescuer received credit before delivery, kept it after retirement and reload, and remained on file until notice of death.");
}

static void veteran_retires(void)
{
    fresh();
    collect(HOME_PIT,47u);
    collect(DEPOT_YARD,1u);
    assert(HRS.leader[0].talent==0x34u && hours_retirement_check(0)==NOT_READY);
    appoint(DEPOT_YARD,0);
    assert(campaign_act(ACT_RETIRE_STAFF,0)==OKAY);
    assert(hours_candidate_seat(0)==NONE && hours_candidate_signed(0));
    assert(!hours_leader_filed(0,DEPOT_YARD) && !HRS.leader[0].talent);
    assert(hours_leader_order(ACT_RECRUIT,0)==ALREADY);
    assert(hours_leader_order(ACT_RECRUIT,1)==OKAY && hours_candidate_seat(1)==0u);
    assert(!HRS.leader[0].xp && !HRS.leader[0].talent);
    collect(CITY_COUNCIL,48u);
    assert(HRS.leader[0].talent==0x67u);
    puts("Retirement cleared the seat and the succeeding regent earned their own traits.");
}

int main(void)
{
    workplaces();
    field_and_regency();
    interrupted_and_inherited();
    reports_and_retirement();
    veteran_retires();
    return 0;
}
