#include "leaders.h"
#include "orders.h"
#include <string.h>

typedef struct {
    char name[HOURS_NAME_LENGTH];
    char origin[18];
    char history[HOURS_PROFILE_LENGTH];
    uint8_t vocation;
} Candidate;

/* The first thirteen identity numbers are the old register's name indices.
 * Signatures refer to these identities, independently of the list order. */
static const Candidate candidates[HOURS_CANDIDATES]={
    {"Inez Shaw","Widow's Cut","Kept the first lift alive.",HV_MINE},
    {"Mlle. Voss","Dove Relay","Heard the dead on the wire.",HV_RAIL},
    {"Herr Kurz","Engine Hall","Knows iron by its scream.",HV_MINE},
    {"Dame Aster","Glassworks","Kept tea for the widows.",HV_WARD},
    {"Abbe Rill","Ash Chapel","Counted the missing names.",HV_WARD},
    {"Miss Cato","Droz Viaduct","Tested the eye of a storm.",HV_RAIL},
    {"Lord Fenn","Cinder Club","Sold a share in his cane.",HV_WARD},
    {"Miss Finch","Finch Aerie","Raised birds for the pits.",HV_WARD},
    {"Sir Ames","Iron Depot","Broke a strike with bread.",HV_RAIL},
    {"Frau Kohl","Coal Hospice","Found fire in a wet seam.",HV_MINE},
    {"Dr. Moss","Linden Baths","Treated the dust cough.",HV_MINE},
    {"Mme. Arno","Seal Court","Replaced a melted wafer.",HV_WARD},
    {"Freiherr Eck","White Stair","Brought in a brakeless car.",HV_RAIL},
    {"Ansel Beck","Greyfriar","Sank a ladder in a flood.",HV_MINE},
    {"Elsa Brunn","Old Mercy","Heard a cracked boiler.",HV_MINE},
    {"Ida Calder","Orphan Hill","Bought the shift new boots.",HV_MINE},
    {"Otto Dorn","Red Abbey","Set the deepest pit prop.",HV_MINE},
    {"Ada Erlen","Black Mill","Fitted a silent pump.",HV_MINE},
    {"Marin Falk","Winterhall","Held a rope for nine men.",HV_MINE},
    {"Jules Gant","Crown Drift","Marked the treacherous rock.",HV_MINE},
    {"Lena Hess","The Narrows","Found water with a sounding.",HV_MINE},
    {"Pavel Iver","Nine Bells","Drew a seam from memory.",HV_MINE},
    {"Mira Jost","Lacuna","Won a dispute over wages.",HV_MINE},
    {"Emil Kern","Vesper Deep","Stayed to douse a pit fire.",HV_MINE},
    {"Rosa Lenz","Vein Abbey","Gave every lamp a number.",HV_MINE},
    {"Marie Baer","Corda Ferry","Kept the last barge afloat.",HV_RAIL},
    {"Jaro Brice","Fir Cross","Taught a horse the signals.",HV_RAIL},
    {"Ines Clay","Strix Lock","Timed the illegal toll.",HV_RAIL},
    {"Fritz Dres","Droz Ropeway","Swung out to mend a rope.",HV_RAIL},
    {"Tessa Eder","Blind Zenith","Drove the frost mail.",HV_RAIL},
    {"Hugo Fosse","Claret Barge","Carried the dye west.",HV_RAIL},
    {"Vera Goll","White Stair","Rehung the fallen semaphore.",HV_RAIL},
    {"Berthe Haan","The Oratory","Won a goods siding at Mass.",HV_RAIL},
    {"Niko Ilse","Dove Relay","Logged a vanished train.",HV_RAIL},
    {"Agnes Jirak","Iron Depot","Turned wagons by lantern.",HV_RAIL},
    {"Leopold Katz","Windlass Yard","Kept a spare coupling.",HV_RAIL},
    {"Maud Lane","Copper Quay","Fought for a Sunday train.",HV_RAIL},
    {"Celia Abel","Physic Row","Made the night ward safe.",HV_WARD},
    {"Sabine Borel","Glassworks","Read the smallest type.",HV_WARD},
    {"Silas Cern","Engine Hall","Stood surety for a widow.",HV_WARD},
    {"Nell Duret","Seal Court","Broke a forged signet.",HV_WARD},
    {"Orla Emer","Orra College","Read a bill by candle ends.",HV_WARD},
    {"Hanne Ewald","Midnight Bank","Balanced an unlit till.",HV_WARD},
    {"Ruth Grabe","Ash Chapel","Pasted up the burial roll.",HV_WARD},
    {"Marta Hulme","Orra Exchange","Sold Ichor in a teacup.",HV_WARD},
    {"Willem Ise","Cinder Club","Refused a gentleman's note.",HV_WARD},
    {"Kira Julien","Vey Studio","Matched faces on glass.",HV_WARD},
    {"Klara Koll","Reuss Terrace","Claimed rent on bare rock.",HV_WARD}
};

static const uint8_t market[HV_COUNT][16]={
    {0,2,9,10,13,14,15,16,17,18,19,20,21,22,23,24},
    {1,5,8,12,25,26,27,28,29,30,31,32,33,34,35,36},
    {3,4,6,7,11,37,38,39,40,41,42,43,44,45,46,47}
};

uint8_t hours_candidate_vocation(uint8_t id) MINE_BANKED
{
    return id<HOURS_CANDIDATES ? candidates[id].vocation : HV_MINE;
}

uint8_t hours_candidate_at(uint8_t vocation,uint8_t position) MINE_BANKED
{
    if (vocation>=HV_COUNT || position>=16u) return NONE;
    /* Odd strides permute sixteen positions. Shaw remains the first
     * interview, and the remaining mine candidates rotate around her. */
    uint8_t offset=hours_mix(R.seed,vocation,41u);
    if (vocation==HV_MINE) {
        if (!position) return 0;
        position=1u+(offset+position-1u)%15u;
    } else {
        uint8_t stride=1u|(hours_mix(R.seed,vocation,42u)&15u);
        position=(offset+stride*position)&15u;
    }
    return market[vocation][position];
}

uint8_t hours_candidate_grade(uint8_t id) MINE_BANKED
{
    if (id>=HOURS_CANDIDATES) return 0;
    return id ? 2u+hours_mix(R.seed,id,43u)%3u : 3u;
}

uint8_t hours_candidate_fee(uint8_t id) MINE_BANKED
{
    if (id>=HOURS_CANDIDATES) return 0;
    uint8_t fee=id ? 4u*hours_candidate_grade(id)+hours_mix(R.seed,id,44u)%5u : H_FEE;
    return fee-hours_level(HX_RECRUITING);
}

uint8_t hours_candidate_quirk(uint8_t id) MINE_BANKED
{
    if (!id || id>=HOURS_CANDIDATES) return HQ_PRACTICAL;
    return hours_mix(R.seed,id,45u)%HQ_COUNT;
}

void hours_candidate_text(uint8_t id,uint8_t field,char *out) MINE_BANKED
{
    const char *value="Vacant";
    if (id<HOURS_CANDIDATES) {
        const Candidate *c=&candidates[id];
        value=field==HL_ORIGIN ? c->origin : field==HL_HISTORY ? c->history : c->name;
    }
    strcpy(out,value);
}

void hours_candidate_name(uint8_t id,char *out) MINE_BANKED
{
    hours_candidate_text(id,HL_NAME,out);
}

void hours_name(uint8_t slot,char *out) MINE_BANKED
{
    uint8_t id=slot<STAFF && R.officer[slot].hired ? HRS.leader[slot].identity : NONE;
    hours_candidate_name(id,out);
}

uint8_t hours_candidate_signed(uint8_t id) MINE_BANKED
{
    if (id>=HOURS_CANDIDATES) return 0;
    return (HRS.hired[id>>3]>>(id&7u))&1u;
}

static void mark_signed(uint8_t id)
{
    HRS.hired[id>>3]|=1u<<(id&7u);
}

uint8_t hours_candidate_seat(uint8_t id) MINE_BANKED
{
    for (uint8_t slot=0;slot<STAFF;++slot) {
        if (R.officer[slot].hired && HRS.leader[slot].identity==id) return slot;
    }
    return NONE;
}

static uint8_t reusable(uint8_t slot)
{
    const Officer *o=&R.officer[slot];
    return !o->hired || o->dead==DEAD;
}

uint8_t hours_free_seats(void) MINE_BANKED
{
    uint8_t count=0;
    for (uint8_t slot=0;slot<STAFF;++slot) count+=reusable(slot);
    return count;
}

uint8_t hours_appointment(uint8_t slot) MINE_BANKED
{
    if (slot>=STAFF || !R.officer[slot].hired) return NONE;
    uint8_t seat=slot+1u;
    if (R.regent==seat) return CITY_COUNCIL;
    for (uint8_t i=0;i<TITLES;++i) if (R.site[i].officer==seat) return i;
    return NONE;
}

uint8_t hours_is_shaw(uint8_t officer) MINE_BANKED
{
    if (!officer || officer>STAFF) return 0;
    const Officer *o=&R.officer[officer-1u];
    return o->hired && o->dead==ALIVE && HRS.leader[officer-1u].identity==0;
}

static void new_leader(uint8_t slot,uint8_t id)
{
    HoursLeader *p=&HRS.leader[slot];
    memset(p,0,sizeof *p);
    p->identity=id;
    p->loyalty=60u;
    HRS.kit[slot]=0;
}

void hours_leaders_init(uint8_t legacy) MINE_BANKED
{
    for (uint8_t slot=0;slot<STAFF;++slot) {
        Officer *o=&R.officer[slot];
        if (legacy && slot<6u && o->name<13u) {
            new_leader(slot,o->name);
            if (!o->hired) continue;
            mark_signed(o->name);
            /* A repair tally stays in the old book. Only the equivalent
             * first promotion and earned experience move to the new one. */
            HRS.leader[slot].xp=o->victories>=42u ? 252u : 6u*o->victories;
        } else {
            memset(o,0,sizeof *o);
            new_leader(slot,0);
        }
    }
}

void hours_leader_lost(uint8_t slot) MINE_BANKED
{
    if (slot>=STAFF) return;
    uint8_t seat=slot+1u;
    for (uint8_t office=0;office<HOURS_POSTS;++office)
        if (HRS.office[office]==seat) HRS.office[office]=0;
    hours_plan_recall();
}

static void archive_identity(uint8_t slot)
{
    uint8_t seat=slot+1u;
    uint8_t identity=HRS.leader[slot].identity|HOURS_ARCHIVED_NAME;
    for (uint8_t i=0;i<LOG_SIZE;++i) {
        Chronicle *c=&R.log[i];
        if ((c->kind==EV_KILLED || c->kind==EV_OFFICER) && c->value==seat)
            c->value=identity;
    }
    for (uint8_t i=0;i<TITLES;++i) {
        Holding *h=&R.site[i];
        if (h->known.officer==seat) h->known.officer=0;
        if (h->letter.officer==seat) h->letter.officer=0;
    }
    for (uint8_t i=0;i<PITS;++i) {
        HoursPlanData *plan=&HRS.plan[i];
        if (plan->officer==seat && !hours_plan_pending(i)) plan->officer=identity;
    }
}

uint8_t hours_retirement_check(uint8_t slot) MINE_BANKED
{
    if (slot>=STAFF || !R.officer[slot].hired || R.officer[slot].dead!=ALIVE)
        return NO_OFFICER;
    if (hours_appointment(slot)!=NONE) return NOT_READY;
    uint8_t seat=slot+1u;
    for (uint8_t i=0;i<HOURS_POSTS;++i)
        if (HRS.office[i]==seat) return NOT_READY;
    for (uint8_t i=0;i<PITS;++i)
        if (HRS.plan[i].officer==seat && hours_plan_pending(i)) return NOT_READY;
    /* Let the clerk receive an outstanding report under the existing
     * signature before the register gives its seat to another person. */
    for (uint8_t i=0;i<TITLES;++i) {
        const Holding *h=&R.site[i];
        if (h->last==EV_KILLED && h->charge==seat) return WAIT_DUE;
        if (h->due && (h->letter.officer==seat ||
            (h->letter.incident==EV_KILLED && h->letter.charge==seat))) return WAIT_DUE;
    }
    return OKAY;
}

static uint8_t retire(uint8_t slot)
{
    uint8_t result=hours_retirement_check(slot);
    if (result!=OKAY) return result;
    uint8_t identity=HRS.leader[slot].identity;
    archive_identity(slot);
    memset(&R.officer[slot],0,sizeof R.officer[slot]);
    new_leader(slot,0);
    R.act_cost=0;
    R.act_value=identity;
    return OKAY;
}

static uint8_t recruit(uint8_t id)
{
    if (id>=HOURS_CANDIDATES) return NO_OFFICER;
    if (hours_candidate_signed(id)) return ALREADY;

    uint8_t slot=0;
    while (slot<STAFF && R.officer[slot].hired) ++slot;
    if (slot==STAFF) {
        slot=0;
        while (slot<STAFF && !reusable(slot)) ++slot;
        if (slot==STAFF) return FULL;
    }
    uint8_t fee=hours_candidate_fee(id);
    if (!campaign_enough(fee)) return SHORT_CASH;
    campaign_pay(fee);
    R.act_cost=fee;
    Officer *o=&R.officer[slot];
    if (o->hired) {
        hours_leader_lost(slot);
        archive_identity(slot);
    }
    new_leader(slot,id);
    uint8_t intake=3u*hours_level(HX_RECRUITING);
    HRS.leader[slot].xp=intake;
    HRS.leader[slot].loyalty+=intake;
    o->name=id<13u ? id : 0;
    o->trade=hours_candidate_vocation(id);
    o->grade=hours_candidate_grade(id);
    o->cost=fee;
    o->dead=ALIVE;
    o->victories=0;
    o->hired=1;
    mark_signed(id);
    R.act_value=slot+1u;
    return OKAY;
}

uint8_t hours_leader_order(uint8_t code,uint8_t arg) MINE_BANKED
{
    if (code==ACT_RECRUIT) return recruit(arg);
    if (code==ACT_RETIRE_STAFF) return retire(arg);
    return hours_career_order(code,arg);
}
