/* A save is the only use of cartridge RAM. Both copies fit in the first
 * 8 KiB. Each record contains the actual Realm and every owned mine.
 * A sparse mask covers the editable terrain in each mine. The current
 * slot remains intact while its replacement is written and checked. */
#include <stddef.h>
#include <string.h>
#include "campaign.h"
#include "rail.h"
#include "streets.h"
#include "reach.h"
#ifdef MINE_HOURS
#include "hours/leaders.h"
#include "hours/research.h"
#include "hours/workers.h"
#ifdef MINE_BANKED_ROM
#include "hours/shift_dial.h"
#endif
#endif

enum { SLOT_SIZE=4096, LIMIT=SLOT_SIZE-16, VERSION=5, PRIOR=4,
       TRIAL_VERSION=6, WRITE_FAULT=LIMIT+2 };
#ifdef MINE_HOURS
#define JOURNAL_VERSION 7
#define OFFICER_GROWTH ((STAFF-6u)*sizeof(Officer))
#define LEGACY_BYTES (offsetof(Realm,rail)-OFFICER_GROWTH)
#define V5_BYTES (offsetof(Realm,trial_rules)-OFFICER_GROWTH)
#define V6_BYTES (offsetof(Realm,hours)-OFFICER_GROWTH)
#else
#define LEGACY_BYTES offsetof(Realm,rail)
#endif
#ifdef MINE_BANKED_ROM
#include <gb/gb.h>
#define PAGE(n) ((uint8_t *)((n)==1u ? 0xa000u : 0xb000u))
#else
static uint8_t storage[2][SLOT_SIZE];
#define PAGE(n) (storage[(n)-1u])
void campaign_damage_slot(uint8_t n) { PAGE(n)[37]^=8u; }
#endif
#define META(n) ((volatile uint8_t *)(PAGE(n)+LIMIT))
static uint8_t temporary,newest;
static uint16_t saved;
#ifdef MINE_HOURS
/* A new venture can use exactly the same seed as the previous one.
 * Track the start of play, not the seed, outside both saved records. */
static uint8_t prior_deed;
void campaign_new_deed(void) MINE_BANKED { prior_deed=newest; }
uint8_t campaign_replacing(void) MINE_BANKED { return prior_deed && newest; }
#endif

#ifdef MINE_TRIAL
#include "trial/journal.inc"
#else
#define JOURNAL_VERSION VERSION
#endif

static uint16_t crc(const uint8_t *p,uint16_t size,uint16_t sum)
{
    static const uint16_t step[16]={
        0x0000,0x1021,0x2042,0x3063,0x4084,0x50a5,0x60c6,0x70e7,
        0x8108,0x9129,0xa14a,0xb16b,0xc18c,0xd1ad,0xe1ce,0xf1ef
    };
    while (size--) {
        sum^=(uint16_t)(*p++)<<8;
        sum=(sum<<4)^step[sum>>12];
        sum=(sum<<4)^step[sum>>12];
    }
    return sum;
}

static uint16_t word(volatile const uint8_t *p)
{
    return *p|((uint16_t)p[1]<<8);
}

static uint8_t valid(uint8_t bank)
{
    volatile const uint8_t *h=META(bank);
#ifdef MINE_TRIAL
    if (h[2]!=JOURNAL_VERSION && h[2]!=VERSION && h[2]!=PRIOR
#ifdef MINE_HOURS
        && h[2]!=TRIAL_VERSION
#endif
        ) return 0;
    if (h[0]!=0x55 || h[1]!=0x54 || h[3]!=(uint8_t)~h[4] ||
#else
    if (h[0]!=0x55 || h[1]!=0x54 || (h[2]!=VERSION && h[2]!=PRIOR) || h[3]!=(uint8_t)~h[4] ||
#endif
        h[9]!=0x7c || h[12]==0 || h[12]>=8u) return 0;
    uint16_t size=word(h+10);
    if (!size || size>LIMIT) return 0;
    uint16_t sum=crc(PAGE(bank),size,0xffffu);
#ifdef MINE_TRIAL
    sum=crc(PAGE(bank)+LIMIT+7,6,sum^h[3]^(h[2]==PRIOR ? 0u : h[2]));
#else
    sum=crc(PAGE(bank)+LIMIT+7,6,sum^h[3]^(h[2]==PRIOR ? 0u : VERSION));
#endif
    return word(h+5)==sum;
}

static uint8_t readable(uint8_t bank);
static uint8_t select_slot(void)
{
    uint8_t d=META(2)[3]-META(1)[3];
    uint8_t first=d && d<128u ? 2 : 1;
    if (valid(first) && readable(first)) return first;
    uint8_t other=3u-first;
    return valid(other) && readable(other) ? other : 0;
}

void campaign_files(void) MINE_BANKED
{
#ifdef MINE_HOURS
    prior_deed=0;
#endif
    newest=temporary=0;
    saved=0;
#if defined(MINE_TRIAL) && !defined(MINE_HOURS)
    imported=0;
#endif
#ifdef MINE_BANKED_ROM
    if (*(const uint8_t *)0x0149u!=2u) { temporary=1; return; }
    ENABLE_RAM_MBC5;
    SWITCH_RAM_MBC5(0);
#endif
    newest=select_slot();
    if (newest) saved=word(META(newest)+7);
#ifdef MINE_BANKED_ROM
    DISABLE_RAM_MBC5;
#endif
}

uint8_t campaign_slot(void) MINE_BANKED { return newest; }
uint16_t campaign_saved_turn(void) MINE_BANKED { return saved; }
uint8_t campaign_volatile(void) MINE_BANKED { return temporary; }

/* The 20 x 64 terrain has only 16 editable columns. The 50 rows from
 * first gallery to last seam take 100 occupancy bytes. Omit headroom,
 * always one cell over a floor, and the shaft, defined by depth.
 *
 * Per column, successive gallery floors are at least 3 rows apart.
 * At most 17 * 16 floor bytes coexist. world_ore.c seeds seven seams
 * of up to 14 cells and two pockets in each other row. Excavation can
 * only remove ore. The deliberately loose sum is a hard upper bound. */
enum { MASK_BYTES=100, MAX_PADS=272, MAX_ORE=182 };
#define TAIL_BYTES (sizeof(Claim)-offsetof(Claim,surface))
#define FIXED_BYTES (sizeof(SimState)+TAIL_BYTES+MASK_BYTES)
#define MAX_CLAIM (FIXED_BYTES+MAX_PADS+MAX_ORE)
typedef char TerrainFits[WORLD_W==20 && WORLD_H==64 && WORLD_FIRST_LEVEL_Y==8 &&
    WORLD_LAST_LEVEL_Y==56 && WORLD_GALLERY_LEFT==2 && WORLD_GALLERY_RIGHT==18 &&
    SHAFT_X==10 ? 1 : -1];
#ifndef MINE_HOURS
typedef char JournalFits[sizeof(Realm)+PITS*MAX_CLAIM<=LIMIT ? 1 : -1];
#endif

/* A CRC of the destination alone could bless stale SRAM after a missed
 * write. Compare each copied run with its source while the bank is mapped. */
static uint8_t stored(volatile const uint8_t *data,const void *source,uint16_t n)
{
    const uint8_t *from=source;
    while (n--) if (*data++!=*from++) return 0;
    return 1;
}

#ifndef MINE_HOURS
static uint16_t pack(uint8_t *data,uint16_t at,const Claim *pit)
{
    if (at>LIMIT-MAX_CLAIM) return LIMIT+1u;
    uint16_t stop=at+MAX_CLAIM;
    memcpy(data+at,&pit->sim,sizeof(SimState));
    if (!stored(data+at,&pit->sim,sizeof(SimState))) return WRITE_FAULT;
    at+=sizeof(SimState);
    const uint8_t *tail=(const uint8_t *)pit+offsetof(Claim,surface);
    memcpy(data+at,tail,TAIL_BYTES);
    if (!stored(data+at,tail,TAIL_BYTES)) return WRITE_FAULT;
    at+=TAIL_BYTES;
    volatile uint8_t *map=data+at;
    volatile uint8_t *out=data;
    at+=MASK_BYTES;
    for (uint8_t y=WORLD_FIRST_LEVEL_Y;y<=WORLD_LAST_LEVEL_Y+1u;++y) {
        const uint8_t *cell=pit->terrain[y]+WORLD_GALLERY_LEFT;
        for (uint8_t side=0;side<2;++side) {
            uint8_t mask=0;
            for (uint8_t bit=1;bit;bit<<=1) {
                uint8_t value=*cell++;
                if (!value || value==WORLD_CELL_HEADROOM) continue;
                if (at>=stop || value>=WORLD_CELL_HEADROOM) return LIMIT+1u;
                mask|=bit;
                out[at]=value;
                if (out[at++]!=value) return WRITE_FAULT;
            }
            *map=mask;
            /* Use the same independent readback as the bulk records.
             * Some SDCC builds fold an immediate pointer comparison. */
            if (!stored(map,&mask,1u)) return WRITE_FAULT;
            ++map;
            ++cell;
        }
    }
    return at;
}
#endif

static uint16_t unpack(const uint8_t *data,uint16_t at,uint16_t end,Claim *pit)
{
    if (at>end || end>LIMIT || (uint16_t)(end-at)<FIXED_BYTES) return LIMIT+1u;
    uint16_t stop=at+MAX_CLAIM;
    memcpy(&pit->sim,data+at,sizeof(SimState));
    at+=sizeof(SimState);
    memcpy((uint8_t *)pit+offsetof(Claim,surface),data+at,TAIL_BYTES);
    at+=TAIL_BYTES;
    const uint8_t *map=data+at;
    at+=MASK_BYTES;
    if (pit->depth<WORLD_FIRST_LEVEL_Y || pit->depth>WORLD_LAST_LEVEL_Y ||
        (pit->depth-WORLD_FIRST_LEVEL_Y)%WORLD_SINK_STEP) return LIMIT+1u;
    memset(pit->terrain,WORLD_CELL_SKY,WORLD_W*(WORLD_SURFACE_Y+1u));
    memset(pit->terrain[WORLD_SURFACE_Y+1u],WORLD_CELL_SURFACE,WORLD_W);
    memset(pit->terrain[WORLD_SURFACE_Y+2u],0,WORLD_W*(WORLD_H-WORLD_SURFACE_Y-2u));
    for (uint8_t y=0;y<=pit->depth;++y) pit->terrain[y][SHAFT_X]=WORLD_CELL_SHAFT;
    for (uint8_t y=WORLD_FIRST_LEVEL_Y;y<=WORLD_LAST_LEVEL_Y+1u;++y) {
        uint8_t *cell=(uint8_t *)&pit->terrain+y*WORLD_W+WORLD_GALLERY_LEFT;
        for (uint8_t side=0;side<2;++side) {
            uint8_t mask=*map++;
            for (uint8_t bit=1;bit;bit<<=1,++cell) {
                if (!(mask&bit)) continue;
                if (at>=end || at>=stop) return LIMIT+1u;
                uint8_t value=data[at++];
                if (!value || value>=WORLD_CELL_HEADROOM) return LIMIT+1u;
                if (value>=WORLD_CELL_FLOOR) {
                    if (y>pit->depth || *(cell-WORLD_W) ||
                        *(cell-2u*WORLD_W)>=WORLD_CELL_FLOOR) return LIMIT+1u;
                    *(cell-WORLD_W)=WORLD_CELL_HEADROOM;
                }
                *cell=value;
            }
            ++cell;
        }
    }
    return at;
}

#ifdef MINE_HOURS
#include "hours/save.inc"
#endif

static uint8_t write_slot(uint8_t bank)
{
    uint8_t previous=3u-bank;
    uint8_t seq=newest ? META(previous)[3]+1u : 1u;
    volatile uint8_t *header=META(bank);
    uint8_t *data=PAGE(bank);
    header[0]=0; header[1]=0x54;
    if (header[0]!=0 || header[1]!=0x54) return CANNOT_SAVE;
    uint16_t n=sizeof(R);
    memcpy(data,&R,n);
    if (!stored(data,&R,n)) return CANNOT_SAVE;
    uint8_t mask=0;
    for (uint8_t i=0;i<PITS;++i) {
        if (!R.site[i].owned) continue;
        mask|=1u<<i;
        campaign_bank(PIT_BANK+i,0);
#ifdef MINE_HOURS
        n=pack_hours(data,n,&PIT(i));
#else
        n=pack(data,n,&PIT(i));
#endif
        campaign_bank(BOOK_BANK,0);
        if (n==WRITE_FAULT) return CANNOT_SAVE;
    }
    if (n>LIMIT) return NO_ROOM;
    header[2]=JOURNAL_VERSION;
    header[3]=seq; header[4]=~seq;
    header[7]=R.turn; header[8]=R.turn>>8;
    header[9]=0x7c;
    header[10]=n; header[11]=n>>8;
    header[12]=mask;
#ifdef MINE_HOURS
    /* These reserved bytes are outside the journal checksum. */
    header[13]=header[14]=header[15]=0;
#endif
    if (header[2]!=JOURNAL_VERSION || header[3]!=seq || word(header+7)!=R.turn || word(header+10)!=n ||
        header[12]!=mask || !readable(bank)) return CANNOT_SAVE;
    uint16_t sum=crc(data,n,0xffffu);
    sum=crc(data+LIMIT+7,6,sum^seq^JOURNAL_VERSION);
    header[5]=sum; header[6]=sum>>8;
    header[0]=0x55;
    return valid(bank) ? OKAY : CANNOT_SAVE;
}

static uint8_t sane_pit(const Claim *pit)
{
    const SimState *s=&pit->sim;
    if (s->machine_count>SIM_MACHINE_CAPACITY || pit->cart>=SIM_CART_COUNT ||
        pit->cursor>=SIM_CART_COUNT || s->lift.y>pit->depth || s->lift.target>pit->depth ||
        s->lift.phase>SIM_UNLOADING || s->lift.load>SIM_LIFT_CAPACITY ||
        s->truck_load>SIM_TRUCK_CAPACITY) return 0;
    for (uint8_t i=0;i<s->machine_count;++i) {
        const SimMachine *m=s->machines+i;
        if (m->x>=WORLD_W || m->y>pit->depth || m->kind>=B_COUNT ||
            pit->dispatch[i]>=s->machine_count) return 0;
    }
    for (uint8_t i=0;i<SIM_CART_COUNT;++i) {
        const SimCart *c=s->carts+i;
        if (c->x>=WORLD_W || c->y>SIM_CART_UNASSIGNED_Y || c->load>SIM_CART_CAPACITY ||
            c->phase>SIM_UNLOADING || (c->phase && c->target>=s->machine_count)) return 0;
    }
    return 1;
}

static uint8_t sane(void);
static uint8_t read_slot(uint8_t bank,uint8_t trial)
{
    const uint8_t *data=PAGE(bank);
#ifdef MINE_HOURS
    uint8_t version=META(bank)[2];
    uint16_t end=word(META(bank)+10);
    uint16_t n=read_hours(data,end,version);
    uint8_t legacy_tech=0;
    if (!n) return 0;
#else
    uint8_t old=META(bank)[2]==PRIOR;
    uint16_t end=word(META(bank)+10),n=old ? LEGACY_BYTES : sizeof(R);
#ifdef MINE_TRIAL
    if (META(bank)[2]==VERSION) n=V5_BYTES;
#endif
    if (n>end || end>LIMIT) return 0;
    memcpy(&R,data,n);
    /* The original inner chart retains all v4 addresses. No site or
     * road has to be relocated. Empty fields do not consume RNG draws. */
    if (old) {
        if (R.home>=HEXES) return 0;
        memset((uint8_t *)&R+LEGACY_BYTES,0,sizeof(R)-LEGACY_BYTES);
    }
#ifdef MINE_TRIAL
    else if (n==V5_BYTES) memset((uint8_t *)&R+V5_BYTES,0,sizeof(R)-V5_BYTES);
#endif
#endif
    if (word(META(bank)+7)!=R.turn || !sane()) return 0;
    uint8_t mask=0;
    for (uint8_t i=0;i<PITS;++i) {
        if (!R.site[i].owned) continue;
        mask|=1u<<i;
        if (!trial) campaign_bank(PIT_BANK+i,0);
        Claim *pit=&PIT(trial ? 0 : i);
#ifdef MINE_HOURS
        n=version==JOURNAL_VERSION ? unpack_hours(data,n,end,pit) : unpack(data,n,end,pit);
#else
        n=unpack(data,n,end,pit);
#endif
        uint8_t okay=n<=end && sane_pit(pit);
#ifdef MINE_HOURS
        if (okay && version!=JOURNAL_VERSION) legacy_tech|=pit->sim.tech;
#endif
        if (!trial) campaign_bank(BOOK_BANK,0);
        if (!okay) return 0;
    }
#ifdef MINE_HOURS
    if (n!=end || mask!=META(bank)[12]) return 0;
    if (!trial && version!=JOURNAL_VERSION) {
        hours_import_tech(legacy_tech);
        for (uint8_t i=0;i<PITS;++i)
            if (R.site[i].owned) hours_crew_inherit(i);
    }
    return 1;
#else
    return n==end && mask==META(bank)[12];
#endif
}

/* Battery cartridges do not use the volatile checkpoint. Validate the
 * entire record there, one mine at a time, before touching a live game.
 * This also lets an intact older slot win over a broken newest record. */
static uint8_t readable(uint8_t bank)
{
#ifdef MINE_BANKED_ROM
    uint8_t old=campaign_bank(CHECKPOINT_BANK,0);
#else
    Realm live=R;
    Claim first=K[0];
#endif
    uint8_t result=read_slot(bank,1);
#ifdef MINE_BANKED_ROM
    campaign_bank(old,0);
#else
    R=live;
    K[0]=first;
#endif
    return result;
}

#if defined(MINE_BANKED_ROM) || defined(MINE_HOURS)
/* A mapper without save RAM still plays the entire game. A single
 * power-on bookmark uses the last two internal banks. Each span stops
 * immediately below the mirrored House at $DC10. */
enum { SPAN=0x0c10 };
#ifdef MINE_HOURS
/* The solid bedrock below the last possible ore row is always zero. */
enum { BEDROCK_ROW=WORLD_LAST_LEVEL_Y+2u };
#define CLAIM_SPAN (offsetof(Claim,terrain)+BEDROCK_ROW*WORLD_W)
#define BOOKMARK_CLAIM (CLAIM_SPAN+TAIL_BYTES)
typedef char CheckpointFits[sizeof(Realm)+PITS*BOOKMARK_CLAIM<=2u*SPAN ? 1 : -1];
#else
typedef char CheckpointFits[sizeof(Realm)+PITS*sizeof(Claim)<=2u*SPAN ? 1 : -1];
#endif
typedef char LegacyPrefix[LEGACY_BYTES==912u ? 1 : -1];
static void page_copy(uint8_t read,uint8_t *p,uint16_t off,uint16_t n)
{
#ifdef MINE_BANKED_ROM
    uint8_t *buffer=campaign_buffer();
    while (n) {
        uint8_t second=off>=SPAN;
        uint16_t pos=second ? off-SPAN : off;
        uint16_t size=SPAN-pos;
        if (size>n) size=n;
        if (size>256u) size=256u;
        uint8_t *storage=(uint8_t *)(0xd000u+pos);
        if (!read) memcpy(buffer,p,size);
        uint8_t old=campaign_bank(CHECKPOINT_BANK+second,0);
        if (read) memcpy(buffer,storage,size);
        else memcpy(storage,buffer,size);
        campaign_bank(old,0);
        if (read) memcpy(p,buffer,size);
        n-=size; p+=size; off+=size;
    }
#else
    static uint8_t bookmark[2u*SPAN];
    if (read) memcpy(p,bookmark+off,n);
    else memcpy(bookmark+off,p,n);
#endif
}

static void checkpoint(uint8_t read)
{
    page_copy(read,(uint8_t *)&R,0,sizeof(R));
    for (uint8_t i=0;i<PITS;++i) {
        if (!R.site[i].owned) continue;
        campaign_bank(PIT_BANK+i,0);
#ifdef MINE_HOURS
        uint16_t off=sizeof(Realm)+i*BOOKMARK_CLAIM;
        Claim *pit=&PIT(i);
        uint8_t *base=(uint8_t *)pit;
        page_copy(read,base,off,CLAIM_SPAN);
        page_copy(read,base+offsetof(Claim,surface),off+CLAIM_SPAN,TAIL_BYTES);
        if (read) memset(&pit->terrain[BEDROCK_ROW],0,(WORLD_H-BEDROCK_ROW)*WORLD_W);
#else
        page_copy(read,(uint8_t *)&PIT(i),sizeof(Realm)+i*sizeof(Claim),sizeof(Claim));
#endif
        campaign_bank(BOOK_BANK,0);
    }
}
#endif

uint8_t campaign_save(void) MINE_BANKED
{
    if (!R.ready || R.looking || R.travelling || R.route || R.ending) return CANNOT_SAVE;
#ifdef MINE_TRIAL
    if (!trial_sane()) return CANNOT_SAVE;
#endif
#ifdef MINE_HOURS
    if (!hours_sane()) return CANNOT_SAVE;
#endif
    campaign_archive();
    memcpy(&R.copy,&house,sizeof house);
    uint8_t result=OKAY;
    uint8_t target=newest==1 ? 2 : 1;
    if (!temporary) {
#ifdef MINE_BANKED_ROM
        ENABLE_RAM_MBC5;
        SWITCH_RAM_MBC5(0);
#endif
        result=write_slot(target);
#ifdef MINE_BANKED_ROM
        DISABLE_RAM_MBC5;
#endif
    }
#if defined(MINE_BANKED_ROM) || defined(MINE_HOURS)
    if (temporary || (result==CANNOT_SAVE && !newest)) {
        temporary=1;
        target=1;
        checkpoint(0);
        result=OKAY;
    }
#endif
    if (result==OKAY) {
        newest=target;
        saved=R.turn;
#ifdef MINE_HOURS
        prior_deed=0;
#endif
    }
    return result;
}

static uint8_t sane_event(uint8_t kind,uint8_t ref,uint8_t value)
{
    switch (kind) {
    case EV_FOUND: return ref<HEXES;
    case EV_WAKE: case EV_PACT: case EV_DARK: return ref<SPIRITS;
    case EV_VOTE: case EV_LENT: case EV_FAVOUR: return ref<WARDS;
    case EV_OFFICER: return ref<=CITY_COUNCIL && value<=STAFF;
    case EV_KILLED: return ref<TITLES && value && value<=STAFF;
    default: return kind<=EV_REVOLUTION && ref<TITLES;
    }
}

#ifdef MINE_HOURS
static uint8_t sane_chronicle(const Chronicle *entry)
{
    uint8_t value=entry->value;
    if (entry->kind==EV_STUDY) {
        if (value>HOURS_LEVELS) return entry->ref==1u || entry->ref==2u;
        return entry->ref<HX_TOTAL && value;
    }
    /* A reused seat leaves the original person's identity in the news. */
    if ((entry->kind==EV_KILLED || entry->kind==EV_OFFICER) &&
        value>=HOURS_ARCHIVED_NAME && value<HOURS_ARCHIVED_NAME+HOURS_CANDIDATES) value=1;
    return sane_event(entry->kind,entry->ref,value);
}
#endif

static uint8_t sane(void)
{
    if (!R.ready || R.active>=PITS || (R.where>=PLACES && R.where!=NONE) ||
        R.looking || R.travelling || R.route || R.ending || R.sleeper>=SPIRITS ||
        R.map>=CHARTS || R.street[4]!=4u || R.home>=ATLAS_SIZE || R.focus>=ATLAS_SIZE || !R.site[R.active].owned ||
        R.regent>STAFF || R.index>=LOG_SIZE || R.notices>LOG_SIZE || R.deal>=WARDS ||
        R.city_stage>2 || R.copy.loan>TITHES || R.creditor>3 || !R.site[HOME_PIT].owned ||
        R.hearing>4 || R.strikes>3 || (R.hearing && R.strikes<2) || R.leverage>99) return 0;
    if (R.pact && (R.patron>=SPIRITS || R.patron==R.sleeper)) return 0;
    for (uint8_t i=0;i<PLACES;++i) {
        if (R.posts[i]>=HEXES) return 0;
        for (uint8_t j=0;j<i;++j) if (R.posts[i]==R.posts[j]) return 0;
    }
    if (campaign_at(R.home)!=R.where) return 0;
    for (uint8_t i=0;i<9u;++i) {
        if (R.street[i]>=9u) return 0;
        for (uint8_t j=0;j<i;++j) if (R.street[i]==R.street[j]) return 0;
    }
    for (uint8_t i=0;i<WARDS;++i)
        if (R.dynasty[i]>=8u || R.votes[i]>5u || R.maturity[i]>4u) return 0;
    for (uint8_t i=0;i<GOODS;++i)
        if (R.inventory[i]>99u || R.supply[i]>99u) return 0;
    for (uint8_t i=0;i<LOG_SIZE;++i) {
        const Chronicle *c=R.log+i;
#ifdef MINE_HOURS
        if (!sane_chronicle(c)) return 0;
#else
        if (!sane_event(c->kind,c->ref,c->value)) return 0;
#endif
    }
    for (uint8_t i=0;i<PITS;++i) if (R.name[i]>=12 || R.mineral[i]>=RAW) return 0;
    for (uint8_t i=0;i<STAFF;++i) if (R.officer[i].name>12 || R.officer[i].trade>=3) return 0;
    for (uint8_t i=0;i<TITLES;++i) {
        const Holding *h=R.site+i;
        if (h->officer>STAFF || h->fault>FALLEN || h->product>=GOODS ||
            h->known.officer>STAFF || h->known.fault>FALLEN ||
            h->letter.officer>STAFF || h->letter.fault>FALLEN ||
            !sane_event(h->last,i,h->charge) ||
            !sane_event(h->letter.incident,i,h->letter.charge)) return 0;
    }
#ifdef MINE_TRIAL
    if (!trial_sane()) return 0;
#endif
#ifdef MINE_HOURS
    if (!hours_sane()) return 0;
#endif
    return R.tutor[0]<=1u && reach_sane() && rail_sane() && street_sane();
}

uint8_t campaign_restore(void) MINE_BANKED
{
#if defined(MINE_TRIAL) && !defined(MINE_HOURS)
    imported=0;
#endif
#if defined(MINE_BANKED_ROM) || defined(MINE_HOURS)
    if (temporary) {
        if (!newest) return NO_SAVE;
        checkpoint(1);
        if (!sane()) return NO_SAVE;
    } else
#endif
    {
#ifdef MINE_BANKED_ROM
        ENABLE_RAM_MBC5;
        SWITCH_RAM_MBC5(0);
#endif
        newest=select_slot();
        uint8_t good=newest && read_slot(newest,0);
#if defined(MINE_TRIAL) && !defined(MINE_HOURS)
        if (good) imported=META(newest)[2]!=JOURNAL_VERSION;
#endif
#ifdef MINE_BANKED_ROM
        DISABLE_RAM_MBC5;
#endif
        if (!good) { saved=0; return NO_SAVE; }
    }
    saved=R.turn;
    memcpy(&house,&R.copy,sizeof house);
    house.page=H_CAMPAIGN;
#ifdef MINE_HOURS
    prior_deed=0;
    hours_after_load();
#ifdef MINE_BANKED_ROM
    shift_dial_dirty=0u;
#endif
#endif
    campaign_fetch(R.active);
    return OKAY;
}
