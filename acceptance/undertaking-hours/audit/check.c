#include "type.h"
#include "trial.h"
#include "hours/fuel.h"
#include "hours/leaders.h"
#include "hours/loyalty.h"
#include "hours/risk.h"
#include "hours/security.h"
#include "hours/sheets.h"
#include "hours/talents.h"
#include "hours/workers.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

/* Only the pad and video are replaced. The dispatch, timers, PRNG, orders,
 * controller and journal are linked from the campaign. */
void ui_init(void) {}
void page_beep(uint8_t n) { (void)n; }
void page_motion(void) {}
void page_point(void) {}
void page_render(uint8_t n) { (void)n; }
void hal_vsync(void) {}
uint8_t hal_pad(void) { return 0; }

enum { DEED=0x51a7, PIT_ID=HOME_PIT };
static unsigned failures;
static void expect(int correct,const char *description);
static int visible(const char *fragment);

static uint8_t last_index(void)
{
    return (R.index+LOG_SIZE-1u)%LOG_SIZE;
}

static void setup(uint16_t seed)
{
    sim_init(seed);
    house_reset();
    campaign_start(seed);
    campaign_ready();
    R.cash=350;
    R.home=R.posts[PIT_ID];
    R.turn=10;
    house.condition=WORKING;
    house_enter();
    HRS.crew[PIT_ID].bunker=12;
    hours_fuel_fetch(PIT_ID);
    mine_sim.cash=50;
    campaign_accounts(0);
    campaign_report(PIT_ID,1);
}

static void recruit(uint8_t id)
{
    assert(hours_act(ACT_RECRUIT,id)==OKAY);
    assert(R.officer[R.act_value-1u].hired);
}

static void post(uint8_t site,uint8_t seat)
{
    assert(campaign_manage(ACT_ASSIGN,HOURS_ASSIGN(site,seat))==OKAY);
}

static void here(uint8_t place)
{
    R.where=place;
    R.home=R.posts[place];
}

static void view(uint8_t page,uint8_t ref,uint8_t tab,uint8_t leaf)
{
    memset(&U,0,sizeof U);
    U.page=page;
    U.ref=ref;
    U.tab=tab;
    U.leaf=leaf;
    U.anchor=NONE;
    page_build();
    assert(!U.invalid);
}

static void tap(uint8_t key)
{
    page_key(key);
    page_build();
    assert(!U.invalid);
}

static int choice_present(uint8_t op,uint8_t ref)
{
    for (uint8_t i=0;i<U.choices;++i)
        if (U.opcode[i]==op && U.param[i]==ref) return 1;
    return 0;
}

static void choose(uint8_t op,uint8_t ref)
{
    while (U.cursor+1u<U.choices && (U.opcode[U.cursor]!=op || U.param[U.cursor]!=ref)) tap(UI_DOWN);
    if (U.opcode[U.cursor]!=op || U.param[U.cursor]!=ref) {
        fprintf(stderr,"Page %u ref %u tab %u leaf %u: missing choice %u/%u\n",
            U.page,U.ref,U.tab,U.leaf,op,ref);
        for (uint8_t i=0;i<U.choices;++i)
            fprintf(stderr,"  %u/%u %s\n",U.opcode[i],U.param[i],U.line[U.row[i]]);
        assert(!"requested choice not found");
    }
    tap(UI_A);
}

/* Select an input state of the production PRNG, then rewind that state so
 * the real incident consumes the same timer, cause and severity draws. */
static uint16_t input_for(uint8_t ticket,uint8_t severity)
{
    uint16_t original=R.rng;
    for (unsigned seed=1;seed<=UINT16_MAX;++seed) {
        R.rng=(uint16_t)seed;
        (void)campaign_random(7);
        if (campaign_random(HOURS_CHANCES)!=ticket || campaign_random(6)!=severity) continue;
        R.rng=original;
        return (uint16_t)seed;
    }
    assert(!"campaign random could not produce requested draws");
    return 0;
}

static unsigned ticket_for(uint8_t id,uint8_t hazard)
{
    unsigned ticket=0;
    assert(hours_risk(id,hazard)>0);
    for (uint8_t h=0;h<hazard;++h) ticket+=hours_risk(id,h);
    return ticket;
}

static unsigned nudge(uint8_t id,uint8_t hazard,uint8_t severity)
{
    unsigned ticket=ticket_for(id,hazard);
    R.rng=input_for(ticket,severity);
    R.site[id].timer=1;
    return ticket;
}

static unsigned sweep(uint8_t id,const char *label)
{
    const Realm before=R;
    const SimState pit_before=mine_sim;
    HoursCover cover;
    uint8_t odds[HZ_COUNT], observations[HZ_COUNT+1]={0};
    hours_cover(id,1,&cover);
    hours_forecast(id,&cover,odds);
    view(PG_SHEET,SHEET_SITE+id,HST_RISK,0);
    choose(PG_RISK,id);
    assert(U.page==PG_RISK);
    for (uint8_t h=0;h<HZ_COUNT;++h) {
        char ratio[12];
        assert(snprintf(ratio,sizeof ratio,"%u in 64",odds[h])>0);
        const char *printed=U.line[5u+2u*h];
        while (*printed==' ') ++printed;
        assert(!strcmp(printed,ratio));
    }
    tap(UI_B);
    assert(U.page==PG_SHEET && U.tab==HST_RISK && U.ref==SHEET_SITE+id);
    assert(U.opcode[U.cursor]==PG_RISK && U.param[U.cursor]==id);
    assert(!memcmp(&R,&before,sizeof R));

    for (uint8_t ticket=0;ticket<HOURS_CHANCES;++ticket) {
        R=before;
        mine_sim=pit_before;
        R.rng=input_for(ticket,4);
        R.site[id].timer=1;
        campaign_incident(id);
        assert(R.site[id].timer>=7u);
        assert(R.site[id].patrol==before.site[id].patrol-(before.site[id].patrol!=0));
        uint8_t cause=hours_hazard(id,0);
        if (cause==NONE) {
            assert(!R.site[id].last);
            ++observations[HZ_COUNT];
        } else {
            assert(cause<HZ_COUNT);
            assert(R.site[id].last==EV_FIX || R.site[id].last==EV_ESCALATE || R.site[id].last==EV_GUARD);
            ++observations[cause];
        }
    }
    R=before;
    mine_sim=pit_before;
    assert(!memcmp(odds,observations,HZ_COUNT));
    printf("%-20s Darkness %2u   Wilds %2u   Politics %2u   Crime %2u   Quiet %2u\n",label,
        observations[0],observations[1],observations[2],observations[3],observations[4]);
    return HOURS_CHANCES-observations[HZ_COUNT];
}

static void forecasts(void)
{
    setup(DEED);
    unsigned vacant=sweep(PIT_ID,"Vacant");
    recruit(0);
    post(PIT_ID,1);
    assert(campaign_grade(PIT_ID)>=4);
    unsigned posted=sweep(PIT_ID,"Steward posted");
    assert(posted<vacant);
    assert(campaign_manage(ACT_GUARD,PIT_ID)==OKAY);
    assert(R.act_cost==12);
    unsigned patrolled=sweep(PIT_ID,"Steward and patrol");
    assert(patrolled<posted);

    Holding *h=&R.site[PIT_ID];
    uint16_t quiet=input_for(63,4);
    R.rng=quiet;
    h->timer=2;
    view(PG_RISK,PIT_ID,0,0);
    assert(visible("Next check in 2 office shifts"));
    campaign_incident(PIT_ID);
    assert(h->timer==1 && h->patrol==2 && R.rng==quiet);
    campaign_incident(PIT_ID);
    assert(h->patrol==1 && !h->last);
    h->timer=1;
    R.rng=quiet;
    campaign_incident(PIT_ID);
    assert(!h->patrol && !h->last);
    post(PIT_ID,0);
    assert(sweep(PIT_ID,"Steward recalled")==vacant);

    assert(hours_act(ACT_SECURE,HOURS_FIT_ARG(PIT_ID,HZ_DARK))==OKAY);
    assert(hours_act(ACT_BUREAU,HOURS_FIT_ARG(PIT_ID,HG_LOCKS))==OKAY);
    assert(sweep(PIT_ID,"Works and lock boxes")<vacant);
    view(PG_RISK,PIT_ID,0,0);
    choose(PG_MANUAL,HI_HAZARD);
    assert(U.page==PG_MANUAL && visible("service check"));
    tap(UI_B);
    assert(U.page==PG_RISK && U.ref==PIT_ID && U.param[U.cursor]==HI_HAZARD);
    view(PG_MANUAL,HI_EXPOSURE,0,0);
    expect(visible("service check"),"the Exposure article gives odds per service check");

    here(CITY);
    assert(campaign_manage(ACT_BUY,DISTRICT)==OKAY);
    sweep(DISTRICT,"Glassworks, leased");
}

static void expect(int correct,const char *description)
{
    if (correct) printf("PASS %s\n",description);
    else {
        printf("FAIL %s\n",description);
        ++failures;
    }
}

static int visible(const char *fragment)
{
    for (uint8_t row=0;row<18u;++row)
        if (strstr(U.line[row],fragment)) return 1;
    return 0;
}

static void next(void)
{
    assert(campaign_next()==OKAY);
}

static void conduct_and_merging(void)
{
    setup(DEED);
    Holding *pit=&R.site[PIT_ID];
    recruit(0);
    recruit(1);
    post(PIT_ID,1);
    assert(hours_act(ACT_TRAIN,HOURS_TRAIN_ARG(0,HCT_COMMAND))==OKAY);
    assert(campaign_grade(PIT_ID)==5);
    here(CITY);
    assert(campaign_delay(PIT_ID)>=2);
    campaign_report(PIT_ID,0); /* A quiet envelope has already left. */
    R.agitation=16;
    mine_sim.cash=19;
    const Realm opening=R;
    const SimState engine=mine_sim;
    const House accounts=house;
    unsigned ticket=nudge(PIT_ID,HZ_DARK,4);
    next();
    assert(pit->fault==CLEAR && pit->last==EV_FIX && pit->charge==13);
    assert(mine_sim.spent==engine.spent+13u && mine_sim.lift.hp);
    assert(HRS.leader[0].xp>=6u && R.officer[0].victories==1);
    assert(!HRS.leader[1].xp && !R.officer[1].victories);
    assert(pit->letter.tick==opening.turn);
    uint16_t service_turn=R.turn;
    post(PIT_ID,2);
    next();
    assert(pit->letter.officer==2 && pit->letter.incident==EV_FIX);
    assert(pit->letter.tick>=service_turn && pit->known.tick==opening.turn);
    uint16_t sealed=pit->letter.tick;
    for (uint8_t days=pit->due;days;--days) next();
    assert(pit->known.tick==sealed && pit->known.officer==2 && pit->known.incident==EV_FIX);
    assert(hours_hazard(PIT_ID,1)==HZ_DARK);
    assert(R.officer[0].victories==1 && !R.officer[1].victories);
    assert(HRS.leader[0].xp>=6u && HRS.leader[1].xp<6u);
    printf("Paid repair at shift %u, successor statement sealed %u and arrived %u. "
           "The original steward earned the only repair credit.\n",service_turn,sealed,R.turn);

    R=opening;
    mine_sim=engine;
    house=accounts;
    hours_fuel_fetch(PIT_ID);
    mine_sim.cash=18;
    assert(nudge(PIT_ID,HZ_DARK,4)==ticket);
    next();
    assert(pit->fault==BELT && pit->last==EV_ESCALATE && pit->charge==13);
    assert(!mine_sim.lift.hp && mine_sim.cash==18 && mine_sim.spent==engine.spent);
    assert(!R.officer[0].victories && !HRS.leader[0].xp);
    puts("Same ticket and severity at $18 caused a stoppage. At $19 the $13 fee left the $6 reserve.");

    R=opening;
    mine_sim=engine;
    house=accounts;
    hours_fuel_fetch(PIT_ID);
    HRS.leader[0].training=0; /* Matched case before the lesson. */
    assert(campaign_grade(PIT_ID)==4 && mine_sim.cash==19);
    assert(nudge(PIT_ID,HZ_DARK,4)==ticket);
    next();
    assert(pit->fault==BELT && !mine_sim.lift.hp && mine_sim.cash==19);
    assert(!R.officer[0].victories && !HRS.leader[0].xp);
    puts("The untrained steward could not repair the same severity-five fault with the full $19.");
}

static uint16_t long_mail_deed(void)
{
    for (uint16_t seed=1;seed<256u;++seed) {
        setup(seed);
        here(CITY);
        if (campaign_delay(PIT_ID)==3u && campaign_turns(R.home,R.posts[PIT_ID])==2u)
            return seed;
    }
    assert(!"no two-shift journey found");
    return 0;
}

static void survival(void)
{
    const uint16_t deed=long_mail_deed();
    setup(deed);
    Holding *pit=&R.site[PIT_ID];
    recruit(0);
    recruit(1);
    post(PIT_ID,1);
    here(CITY);
    R.agitation=16;
    mine_sim.cash=18;
    nudge(PIT_ID,HZ_DARK,4);
    next();
    uint16_t fault_turn=R.turn;
    assert(pit->fault==BELT && pit->letter.tick==fault_turn && pit->letter.officer==1);
    uint8_t recall=HOURS_ASSIGN(PIT_ID,0);
    view(PG_REPORT,PIT_ID,0,0);
    assert(!choice_present(OP_REVIEW+ACT_ASSIGN,recall));
    tap(UI_RIGHT);
    assert(!choice_present(OP_REVIEW+ACT_ASSIGN,recall));
    for (uint8_t days=pit->due;days;--days) next();
    assert(pit->known.tick==fault_turn && pit->known.fault==BELT && pit->since==3);
    assert(hours_hazard(PIT_ID,1)==HZ_DARK && R.officer[0].dead==ALIVE);
    view(PG_REPORT,PIT_ID,0,0);
    expect(visible("Recall") && choice_present(OP_REVIEW+ACT_ASSIGN,recall),
        "the dated Accounts tab offers an urgent recall after the warning arrives");
    tap(UI_RIGHT);
    expect(visible("Recall") && choice_present(OP_REVIEW+ACT_ASSIGN,recall),
        "the dated Steward tab offers the same urgent recall");
    const Realm warning=R;
    const SimState stopped=mine_sim;
    const House accounts=house;
    uint16_t warning_turn=R.turn;
    uint8_t travel=campaign_turns(R.home,R.posts[PIT_ID]);
    assert(campaign_manage(ACT_TRAVEL,R.posts[PIT_ID])==OKAY);
    assert(R.where==PIT_ID && R.turn==warning_turn+travel && R.officer[0].dead==DEAD);
    assert(!R.site[PIT_ID].officer);
    const Chronicle *death=&R.log[last_index()];
    assert(death->tick==R.turn && death->kind==EV_KILLED && death->value==1);
    printf("Deed %04x, fault sealed %u, warning received %u, two-shift ride arrived %u after the steward died.\n",
        deed,fault_turn,warning_turn,R.turn);

    R=warning;
    mine_sim=stopped;
    house=accounts;
    view(PG_REPORT,PIT_ID,1,0);
    if (!choice_present(OP_REVIEW+ACT_ASSIGN,recall)) choose(PG_POST,PIT_ID);
    choose(OP_REVIEW+ACT_ASSIGN,recall);
    assert(U.page==PG_CONFIRM && U.code==ACT_ASSIGN && U.arg==recall);
    assert(!memcmp(&R,&warning,sizeof R));
    choose(OP_ACCEPT,0);
    assert(!pit->officer);
    assert(campaign_manage(ACT_TRAVEL,R.posts[PIT_ID])==OKAY);
    assert(R.officer[0].dead==ALIVE && pit->fault==BELT);
    uint16_t price=campaign_bill(PIT_ID), house_cash=R.cash;
    assert(campaign_manage(ACT_REPAIR,PIT_ID)==OKAY);
    assert(mine_sim.lift.hp==mine_sim.lift.max_hp && !pit->fault && !pit->since);
    assert(R.act_cost==price && R.cash+price==house_cash && !pit->known.fault);
    post(PIT_ID,1);
    uint16_t sold=mine_sim.sold, wages=mine_sim.wages_paid;
    next();
    assert(!pit->fault && mine_sim.sold>sold && mine_sim.wages_paid>wages && R.officer[0].dead==ALIVE);
    printf("Signed recall before the same ride saved Shaw. The $%u repair restored lift, payroll and ore sales.\n",price);

    R=warning;
    mine_sim=stopped;
    house=accounts;
    next();
    assert(R.officer[0].dead==ALIVE && pit->since==4);
    next();
    assert(R.officer[0].dead==UNREPORTED && pit->last==EV_KILLED && pit->due);
    assert(!campaign_grade(PIT_ID) && hours_leader_filed(0,PIT_ID)>0);
    assert(pit->known.officer==1 && pit->known.incident==EV_ESCALATE);
    uint8_t pending=pit->due;
    assert(campaign_save()==OKAY);
    pit->due=pit->last=0;
    HRS.threat[PIT_ID]=0;
    R.officer[0].dead=ALIVE;
    assert(campaign_restore()==OKAY);
    assert(pit->due==pending && pit->last==EV_KILLED && pit->charge==1);
    assert(R.officer[0].dead==UNREPORTED && pit->known.tick==fault_turn);
    assert(hours_hazard(PIT_ID,1)==HZ_DARK);
    post(PIT_ID,2);
    next();
    assert(pit->letter.incident==EV_KILLED && pit->letter.charge==1);
    for (uint8_t days=pit->due;days;--days) next();
    assert(R.officer[0].dead==DEAD && R.officer[1].dead==ALIVE && pit->officer==2);
    assert(pit->known.incident==EV_KILLED && pit->known.charge==1);
    expect(pit->known.officer==2,"the dispatch names the steward killed and its statement lists the surviving successor");
}

static void second_boiler(void)
{
    setup(DEED);
    Holding *pit=&R.site[PIT_ID];
    assert(sim_build(5,WORLD_SURFACE_Y,B_BOILER)==P_OK);
    const uint8_t spare=mine_sim.machine_count-1u;
    assert(mine_sim.machines[0].kind==B_BOILER && mine_sim.machines[spare].kind==B_BOILER);
    here(CITY);
    nudge(PIT_ID,HZ_WILDS,4);
    next();
    assert(pit->fault==RAID && !mine_sim.machines[0].hp && mine_sim.machines[spare].hp);
    next();
    assert(!pit->fault && mine_sim.sold);

    nudge(PIT_ID,HZ_WILDS,4);
    next();
    assert(pit->fault==RAID);
    expect(!mine_sim.machines[spare].hp,"a second raid can disable the working spare boiler");
    uint16_t sold=mine_sim.sold;
    next();
    expect(pit->fault==RAID && mine_sim.sold==sold,"the pit stays shut once both boilers are disabled");
}

static void persistence(void)
{
    setup(DEED);
    recruit(0);
    post(PIT_ID,1);
    assert(hours_act(ACT_TRAIN,HOURS_TRAIN_ARG(0,HCT_COMMAND))==OKAY);
    assert(hours_act(ACT_SECURE,HOURS_FIT_ARG(PIT_ID,HZ_DARK))==OKAY);
    assert(hours_act(ACT_BUREAU,HOURS_FIT_ARG(PIT_ID,HG_LOCKS))==OKAY);
    here(CITY);
    assert(campaign_manage(ACT_BUY,DISTRICT)==OKAY);
    post(DISTRICT,1);
    assert(!R.site[PIT_ID].officer && R.site[DISTRICT].officer==1);
    assert(hours_loyalty_bonus(0)==1);
    uint8_t trained=campaign_grade(DISTRICT);
    uint8_t works=HRS.security[PIT_ID];
    uint8_t odds[HZ_COUNT];
    for (uint8_t h=0;h<HZ_COUNT;++h) odds[h]=hours_risk(PIT_ID,h);
    assert(campaign_save()==OKAY && campaign_slot());
    post(PIT_ID,1);
    assert(hours_act(ACT_BUREAU,HOURS_FIT_ARG(PIT_ID,HG_LAMPS))==OKAY);
    assert(HRS.gear[PIT_ID]==HG_LAMPS);
    assert(campaign_restore()==OKAY);
    assert(R.site[DISTRICT].officer==1 && !R.site[PIT_ID].officer);
    assert(hours_loyalty_bonus(0)==1 && campaign_grade(DISTRICT)==trained);
    assert(HRS.security[PIT_ID]==works && HRS.gear[PIT_ID]==HG_LOCKS);
    for (uint8_t h=0;h<HZ_COUNT;++h) assert(odds[h]==hours_risk(PIT_ID,h));
    puts("Transfer and journal round trip kept Crisis Command with Shaw and works/fitting on the pit deed.");
}

int main(void)
{
    setvbuf(stdout,NULL,_IOLBF,0);
    forecasts();
    conduct_and_merging();
    survival();
    second_boiler();
    persistence();
    return failures ? 1 : 0;
}
