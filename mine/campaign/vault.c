/* The game only renders one 20 by 64 pit. The other works live in the
 * internal WRAM banks 3 to 5. Regenerating immutable geology from each
 * lease seed saves the type table in every record. */
#include <string.h>
#include "campaign.h"
#include "ui.h"
#ifdef MINE_HOURS
#include "hours/fuel.h"
#include "hours/research.h"
#include "hours/engineering.h"
#endif
#ifdef MINE_BANKED_ROM
#include "tutorial.h"
#ifdef MINE_HOURS
#include "hours/shift_dial.h"
#endif
#include <gb/gb.h>

__at (0xd000) Realm realm;
#ifdef MINE_HOURS
__at (0xd540) Claim dormant;
#else
__at (0xd400) Claim dormant;
#endif
#else
Realm realm;
Claim claims[PITS];
#endif
#ifdef MINE_HOURS
typedef char RealmFits[sizeof(Realm)<=0x540u ? 1 : -1];
#else
typedef char RealmFits[sizeof(Realm)<=1024 ? 1 : -1];
#endif
#ifdef MINE_BANKED_ROM
typedef char ClaimFits[sizeof(Claim)<=1728 ? 1 : -1];
#else
typedef char ClaimsFit[sizeof(claims)<=5376 ? 1 : -1];
#endif
extern uint8_t world_shaft_depth;
extern BuildingKind world_surface_buildings[WORLD_W];
extern uint8_t fuel_owed, wages_owed, repairs_owed, payroll_timer, crew_work;
extern uint8_t drill_order[SIM_MACHINE_CAPACITY], lift_cursor, lift_cart;
extern uint16_t wave_rng;
extern uint8_t wave_countdown, wave_gap, wave_member, wave_order;

#ifdef MINE_TRIAL
#include "trial/seams.inc"
#endif

void campaign_archive(void) MINE_BANKED
{
    uint8_t pit=R.active;
#ifdef MINE_HOURS
    hours_crew_archive(pit);
    hours_fuel_archive(pit);
#endif
    uint8_t old=campaign_bank(PIT_BANK+pit,0);
    Claim *p=&PIT(pit);
    memcpy(&p->sim, &mine_sim, sizeof mine_sim);
    memcpy(p->terrain,world_terrain_cells,sizeof p->terrain);
    memcpy(p->surface,world_surface_buildings,WORLD_W);
    p->depth=world_shaft_depth;
    p->fuel=fuel_owed;
    p->wages=wages_owed;
    p->repairs=repairs_owed;
    p->payroll=payroll_timer;
    p->crew=crew_work;
    memcpy(p->dispatch,drill_order,sizeof p->dispatch);
    p->cursor=lift_cursor;
    p->cart=lift_cart;
    p->wave=wave_rng;
    p->countdown=wave_countdown;
    p->gap=wave_gap;
    p->member=wave_member;
    p->order=wave_order;
    campaign_bank(old,0);
}

void campaign_fetch(uint8_t pit) MINE_BANKED
{
    const Claim *p=&PIT(pit);
    R.active=pit;
    uint8_t old=campaign_bank(PIT_BANK+pit,0);
    sim_init(p->sim.seed);
    memcpy(&mine_sim,&p->sim,sizeof mine_sim);
    memcpy(world_terrain_cells,p->terrain,sizeof p->terrain);
    memcpy(world_surface_buildings,p->surface,WORLD_W);
    world_shaft_depth=p->depth;
    fuel_owed=p->fuel;
    wages_owed=p->wages;
    repairs_owed=p->repairs;
    payroll_timer=p->payroll;
    crew_work=p->crew;
    memcpy(drill_order,p->dispatch,sizeof p->dispatch);
    lift_cursor=p->cursor;
    lift_cart=p->cart;
    wave_rng=p->wave;
    wave_countdown=p->countdown;
    wave_gap=p->gap;
    wave_member=p->member;
    wave_order=p->order;
    campaign_bank(old,0);
#ifdef MINE_HOURS
    mine_sim.tech=hours_tech_flags();
    hours_crew_fetch(pit);
    hours_fuel_fetch(pit);
#endif
#ifdef MINE_TRIAL
    trial_set_pace();
#endif
    world_revise_rows(0,WORLD_H-1u);
    world_revise_render();
}

/* A second pit opens on a different seed and a different working face.
 * Its survey is paid for by the lease. Crew do not get a free development
 * order on the original pit. */
void campaign_new_pit(uint8_t pit) MINE_BANKED
{
    campaign_archive();
    R.active=pit;
    sim_init(R.seed ^ (pit==RED_PIT ? 0x759bu : 0xbd37u));
#ifdef MINE_HOURS
    mine_sim.tech=hours_tech_flags();
    hours_crew_init(pit,0);
    hours_fuel_init(pit);
    hours_fuel_fetch(pit);
#endif
    mine_sim.cash=SHIFT_RESERVE;
    world_terrain_cells[WORLD_FIRST_LEVEL_Y+1u][WORLD_START_DRILL_X]=
        52u+(mine_sim.seed&15u)+pit*3u;
    if (pit==DEEP_PIT || (mine_sim.seed&0x80u)) {
        mine_sim.cash+=sim_build_price(SHAFT_X,WORLD_FIRST_LEVEL_Y,B_SINK);
        sim_build(SHAFT_X,WORLD_FIRST_LEVEL_Y,B_SINK);
    }
    if (pit==RED_PIT || (mine_sim.seed&0x20u)) {
        mine_sim.cash+=sim_build_price(SHAFT_X+1u,WORLD_FIRST_LEVEL_Y,B_TUNNEL);
        sim_build(SHAFT_X+1u,WORLD_FIRST_LEVEL_Y,B_TUNNEL);
    }
#ifdef MINE_TRIAL
    if (TRIAL_ON(T_SEAMS)) extend_recovery();
    trial_set_pace();
#endif
    campaign_archive();
}

void campaign_reset(void) MINE_BANKED
{
#ifdef MINE_BANKED_ROM
    uint8_t old=campaign_bank(BOOK_BANK,0);
    if (ui.session==1u) campaign_files();
    uint8_t mute=ui.session==1u ? 0u : R.muted;
    /* New deed from the mine pause menu skips the title's tutorial
     * switch. Keep that choice alone so Quill introduces the new pit. */
    uint8_t guided=ui.session==1u ? 0u : R.tutor[0];
#if defined(MINE_TRIAL) && !defined(MINE_HOURS)
    /* The field pause menu can restart a seed during the opening
     * repair. Carry the agreed settings through that path as well. */
    uint8_t terms=ui.session==1u ? 0u : R.trial_rules;
#endif
#endif
    campaign_start(mine_sim.seed);
#ifdef MINE_HOURS
    campaign_new_deed();
#ifdef MINE_BANKED_ROM
    shift_dial_dirty=0u;
#endif
#endif
#ifdef MINE_TRIAL
#if defined(MINE_BANKED_ROM) && !defined(MINE_HOURS)
    R.trial_rules=terms;
#endif
    trial_set_pace();
#endif
#ifdef MINE_BANKED_ROM
    R.muted=mute;
    guide_open=R.tutor[0]=guided;
    if (ui.session==1u) house.page=H_CAMPAIGN;
    campaign_bank(old,0);
#endif
}

void campaign_ready(void) MINE_BANKED
{
    uint8_t old=campaign_bank(BOOK_BANK,0);
    /* The Station Quarter animation is over. Do not let a decorative
     * idle frame change the first signed record on different LCD cores. */
    house.street_frame=0;
#ifdef MINE_TRIAL
    if (!R.ready && TRIAL_ON(T_SEAMS)) extend_recovery();
#endif
    R.ready=1;
#ifdef MINE_HOURS
    hours_crew_archive(HOME_PIT);
    hours_fuel_archive(HOME_PIT);
    hours_field_sync();
#endif
    R.looking=1;
    R.where=R.active=0;
#ifdef MINE_TRIAL
    trial_set_pace();
#endif
    R.site[0].owned=1;
    R.site[0].timer=7;
    campaign_accounts(0);
    R.site[0].product=R.mineral[0];
    R.site[0].strength=1;
    R.home=R.posts[HOME_PIT];
    R.focus=R.home;
    R.old_note=house.inspected;
    campaign_report(HOME_PIT,1);
    campaign_bank(old,0);
}

uint16_t campaign_seed(void) MINE_BANKED
{
    uint8_t old=campaign_bank(BOOK_BANK,0);
    uint16_t seed=R.seed;
    campaign_bank(old,0);
    return seed;
}

void campaign_open(void) MINE_BANKED
{
    uint8_t old=campaign_bank(BOOK_BANK,0);
#ifdef MINE_HOURS
    if (R.looking) {
        hours_crew_archive(R.active);
        hours_fuel_archive(R.active);
    }
#endif
    if (R.looking) campaign_accounts(1);
    R.looking=0;
    R.focus=R.posts[R.where];
    if (R.where<PITS) {
        campaign_credit(R.where);
        campaign_report(R.where,1);
    }
    campaign_bank(old,0);
}

void campaign_detail(uint8_t pit) MINE_BANKED
{
    if (pit!=R.active) {
        campaign_archive();
        campaign_fetch(pit);
    }
    R.where=pit;
    R.looking=1;
    R.focus=R.posts[pit];
    house.away=0;
    house.page=H_FIELD;
#ifdef MINE_HOURS
    hours_crew_fetch(pit);
    hours_fuel_fetch(pit);
    hours_field_sync();
#endif
#ifdef MINE_TRIAL
    /* The crew may have posted the first sale while we were at the desk. */
    trial_set_pace();
#endif
    campaign_accounts(0);
    campaign_report(pit,1);
}

/* WRAM 1 belongs to the zoom lens. WRAM 2 holds the open books. Each
 * remote lease has a separate bank with a copy of the current accounts
 * at the same address. No simulation pointer survives a change of lease.
 *
 * The SM83 stack itself lives in the banked 4 KiB window. Mirror its LIVE
 * portion and the small House record before switching. This leaf makes no
 * stack accesses during the transfer. Interrupts use fixed RAM and push
 * below the current SP in whichever bank is mapped. A and E are the two
 * byte arguments under SDCC call mode 1. */
#ifdef MINE_BANKED_ROM
typedef char VideoFits[sizeof(HouseVideo)<=0x1d0 ? 1 : -1];
static void move_frame(uint8_t to,uint8_t accounts) __naked
{
    to; accounts;
    __asm
        ld b, a
        ldh a, (_SVBK_REG)
        and #7
        ld c, a
        ld a, e
        or a, a
        jr z, 07102$
        ld hl, #0xd000
07101$:
        ld a, c
        ldh (_SVBK_REG), a
        ld d, (hl)
        ld a, b
        ldh (_SVBK_REG), a
        ld a, d
        ld (hl+), a
        ld a, h
#ifdef MINE_HOURS
        cp #0xd5
        jr nz, 07101$
        ld a, l
        cp #0x40
#else
        cp #0xd4
#endif
        jr nz, 07101$
07102$:
        ld hl, #_house
07103$:
        ld a, c
        ldh (_SVBK_REG), a
        ld d, (hl)
        ld a, b
        ldh (_SVBK_REG), a
        ld a, d
        ld (hl+), a
        ld a, l
        cp #0x40
        jr nz, 07103$
        ldhl sp, #0
07104$:
        ld a, c
        ldh (_SVBK_REG), a
        ld d, (hl)
        ld a, b
        ldh (_SVBK_REG), a
        ld a, d
        ld (hl+), a
        ld a, h
        cp #0xe0
        jr nz, 07104$
        ret
    __endasm;
}
#endif

uint8_t campaign_bank(uint8_t bank,uint8_t mirror) MINE_BANKED
{
#ifdef MINE_BANKED_ROM
    uint8_t old=SVBK_REG&7u;
    if (!old) old=FIELD_BANK;
    if (bank!=old) move_frame(bank,mirror);
    return old;
#else
    (void)bank;
    (void)mirror;
    return BOOK_BANK;
#endif
}
