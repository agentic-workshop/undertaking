/* Native audio fixture: the game owns every write to the APU after boot.
 * This driver only sends existing score entry points synthetic contexts. */
#include <gb/gb.h>
#include "album.h"
#include "game.h"
#include "hours/machinery.h"
#include "hours/response.h"
#include "score.h"

extern __at (0xc7a0) volatile uint8_t audio_command;
extern __at (0xc7a1) volatile uint8_t audio_variant;
extern __at (0xc7a2) volatile uint8_t audio_observed;
extern __at (0xc7a3) volatile uint8_t audio_measure[3];

void observe_score(void) MINE_BANKED;

#ifdef FIXTURE_SCORE
#include "score.c"

__at (0xc7a3) volatile uint8_t audio_measure[3];

void observe_score(void) MINE_BANKED
{
    audio_measure[0]=song;
    audio_measure[1]=position;
    audio_measure[2]=wait_frames;
}
#else
__at (0xc7a0) volatile uint8_t audio_command;
__at (0xc7a1) volatile uint8_t audio_variant;
__at (0xc7a2) volatile uint8_t audio_observed;
__at (0xd000) Realm realm;
__at (0xd540) Album album;
__at (0xdc10) House house;
__at (0xdc69) uint8_t response_hits;
uint8_t hours_plant_strikes[SIM_ENEMY_CAPACITY];
SimState mine_sim;
MineUi ui;

enum {
    IDLE=0, TITLE=1, HOUSE=2, STREETS=3, CASEBOOK=4, SHRINE=5, WOKE=6,
    FIELD_SURFACE=7, FIELD_GALLERY=8, FIELD_THREAT=9, SOUND_OFF=10,
    SOUND_ON=11, FINISH=12, CONTRACT=13, REFUSAL=14, CASE_EVIDENCE=15,
    CONTRACT_THEN_CURSOR=16
};

static uint8_t in_field(uint8_t mode)
{
    return mode>=FIELD_SURFACE && mode<=FIELD_THREAT;
}

static void drive(uint8_t mode)
{
    static uint8_t prior, phase;
    uint8_t entered=mode!=prior;
    if (in_field(mode)) {
        /* This address belongs to the field bank outside the journal. */
        R.muted=255;
        house.page=H_FIELD;
        mine_sim.lift.hp=mode==FIELD_THREAT ? 0 : 20;
        ui.y=mode==FIELD_SURFACE ? WORLD_SURFACE_Y : WORLD_FIRST_LEVEL_Y;
        if (!in_field(prior)) phase=0;
        if (!phase) score_field();
        if (++phase==MINE_FRAMES_PER_TICK) phase=0;
    } else if (mode==TITLE) score_title(0);
    else if (mode) {
        R.muted=mode==SOUND_OFF || (mode==FINISH && (audio_variant&128u));
        R.where=CITY;
        R.crisis=mode==WOKE;
        R.clock=28;
        R.sleeper=audio_variant;
        R.ending=mode==FINISH ? audio_variant&127u : 0;
        R.city_stage=audio_variant;
        if (mode==STREETS) U.page=PG_TOWN;
        else if (mode==CASEBOOK) U.page=PG_CASES;
        else if (mode==SHRINE) U.page=PG_CHAPEL;
        else if (mode==WOKE) U.page=PG_WOKE;
        else if (mode==CASE_EVIDENCE) {
            U.page=PG_CASE;
            U.ref=audio_variant;
            HRS.cases[U.ref]=2;
        } else U.page=PG_CABINET;
        if (entered && mode==SOUND_ON) page_beep(6);
        if (entered && mode==CONTRACT) page_beep(3);
        if (entered && mode==REFUSAL) page_beep(4);
        if (entered && mode==CONTRACT_THEN_CURSOR) {
            page_beep(3);
            page_beep(0);
        }
        page_music();
    }
    observe_score();
    audio_observed=prior=mode;
}

void main(void)
{
    NR52_REG=0;
    audio_command=audio_variant=audio_observed=0;
    while (1) {
        vsync();
        /* No stack variables survive this switch. The driver returns
         * before we change the bank holding the live stack again. */
        SVBK_REG=in_field(audio_command) ? FIELD_BANK : BOOK_BANK;
        drive(audio_command);
    }
}
#endif
