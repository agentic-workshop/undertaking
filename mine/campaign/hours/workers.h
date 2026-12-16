#ifndef HOURS_WORKERS_H
#define HOURS_WORKERS_H

#include "sim.h"

enum {
    HOURS_CREW_SLOTS=24,
    HOURS_CREW_PAGE_SIZE=4,
    HOURS_CREW_RELIEVE=24,
    HOURS_CREW_HIRE=48,
    HOURS_CREW_DISCHARGE=49,
    HOURS_CREW_STARTER=4,
    HOURS_CREW_FEE=3,
    HOURS_CREW_RATE=4,
    HOURS_CREW_PAY_TICKS=96
};
#define HOURS_CREW_ARG(pit,order) (((pit)<<6)|(order))

typedef struct {
    uint8_t index, kind, x, y, hp, max_hp;
} HoursStation;

/* Four bytes in fixed WRAM. The field never looks up a post in the book. */
/* Read only outside crews.c. Empty bytes skip eight idle slots at a time. */
extern uint8_t hours_field_posts[3];
extern uint8_t hours_field_pay;
void hours_crew_bootstrap(void) MINE_BANKED;
uint8_t hours_worker(uint8_t index) MINE_BANKED;
void hours_crew_remove(uint8_t index) MINE_BANKED;

/* Book operations also work in a pit bank with mirrored accounts. */
void hours_crew_inherit(uint8_t pit) MINE_BANKED;
uint8_t hours_crew_sane(void) MINE_BANKED;
uint8_t hours_crew_pay(uint8_t pit) MINE_BANKED;
uint8_t hours_crew_posted(uint8_t pit) MINE_BANKED;
/* UI-only diagnoses. Never put these transient values in a dispatch,
 * a journal, or an incident roll. The caller supplies a live pit. */
enum { HP_NO_RIG=7, HP_DRY, HP_BROKEN, HP_CUT, HP_VACANT, HP_COAL_ONLY,
       HP_COLD, HP_COAL_FULL };
uint8_t hours_rig_check(uint8_t pit,uint8_t *station) MINE_BANKED;
uint8_t hours_crew_stations(uint8_t pit,uint8_t start,HoursStation *out,uint8_t max) MINE_BANKED;
uint8_t hours_crew_station(uint8_t pit,uint8_t index,HoursStation *out) MINE_BANKED;
uint8_t hours_crew_quote(uint8_t arg) MINE_BANKED;
uint8_t hours_crew_chunks(uint8_t pit,uint8_t tab) MINE_BANKED;
void hours_crew_review(uint8_t code,uint8_t arg) MINE_BANKED;

#endif
