/* Six Tolls for Saint Orra. D F E A C D is the sound of the cage bell.
 * Each bar has eight clock positions. The rows are the upper pulse,
 * answering pulse, wave bass and brushed noise. Zero leaves a voice
 * to finish its own envelope. The ending turns F into F sharp. */
#include <gb/gb.h>
#include "album.h"
#include "score.h"
#ifdef MINE_HOURS
#include "hours/cases.h"
#include "hours/machinery.h"
#include "hours/response.h"
#endif

enum {
    REST,
    C2,Cs2,D2,Eb2,E2,F2,Fs2,G2,Ab2,A2,Bb2,B2,
    C3,Cs3,D3,Eb3,E3,F3,Fs3,G3,Ab3,A3,Bb3,B3,
    C4,Cs4,D4,Eb4,E4,F4,Fs4,G4,Ab4,A4,Bb4,B4,
    C5,Cs5,D5,Eb5,E5,F5,Fs5,G5,Ab5,A5,Bb5,B5,
    C6,Cs6,D6,Eb6,E6,F6,Fs6,G6,Ab6,A6,Bb6,B6
};

/* 2048 - round(131072 / Hz). The 32-sample channel uses the same
 * register values one octave below the pulses. */
static const uint16_t periods[]={
    0,
    44,157,263,363,457,547,631,711,786,856,923,986,
    1046,1102,1155,1205,1253,1297,1339,1379,1417,1452,1486,1517,
    1547,1575,1602,1627,1650,1673,1694,1714,1732,1750,1767,1783,
    1798,1812,1825,1837,1849,1860,1871,1881,1890,1899,1907,1915,
    1923,1930,1936,1943,1949,1954,1959,1964,1969,1974,1978,1982
};

typedef struct { uint8_t tune[8], reply[8], bass[8], brush[8]; } Bar;
#define SOFT(n) (128u+(n))
#define LONG(n) (64u+(n))
enum { HUSH, SAND, CHAIN, RIM, THUD
#ifdef MINE_HOURS
    , HAND_CONTACT, PLANT_CONTACT
#endif
};

static const Bar winding[]={
    {{D5,0,F5,E5,0,A4,0,C5},{0,A3,0,0,F4},{LONG(D2)}},
    {{D5,0,0,0,0,0,A4,G4},{0,0,C4,F4,0,A4},{Bb2,0,0,0,F2},{0,0,0,0,SAND}},
    {{E4,0,0,G4,0,0,D5},{G3,0,C4,0,0,E4},{C3,0,0,0,G2}},
    {{Cs5,0,A4,0,0,0,0,SOFT(E5)},{0,E4,0,0,Cs4},{A2},{0,0,0,0,0,0,SAND}},
    {{D5,0,F5,E5,0,A4,0,C5},{0,D4,0,0,A3},{LONG(D2)}},
    {{D5,0,0,A5,0,G5,F5},{0,F4,A4,0,0,C5},{F2,0,0,0,C3}},
    {{E5,0,0,D5,0,C5},{C4,0,G4,0,0,0,E4},{C3,0,0,0,G2},{0,0,0,0,SAND}},
    {{B4,0,0,0,A4},{0,0,G4,0,0,0,E4},{G2,0,0,0,A2}},
    {{0,0,D4,0,F4,E4,0,A3},{SOFT(A5),0,0,0,0,0,A4},{LONG(D2)}},
    {{C4,0,D4},{0,A4,0,0,0,SOFT(F4)},{Bb2}},
    {{0,0,0,0,0,Cs4,E4},{0,0,G4,0,E4},{G2,0,0,0,A2}},
    {{SOFT(A4)},{0,0,0,SOFT(E4)},{0},{0,0,0,0,0,0,SAND}}
};

/* Cart wheels in pairs. A line of open fifths approaches the town. */
static const Bar road[]={
    {{A4,0,0,D5,0,C5},{0,D4,0,0,G4},{D2,0,0,0,A2},{0,0,CHAIN,0,0,0,SAND}},
    {{A4,0,F4,0,0,0,0,G4},{0,0,0,0,A3,C4},{F2,0,0,0,C3}},
    {{B4,0,A4,G4,0,0,D5},{0,G3,0,0,D4},{G2,0,0,0,D3},{0,0,SAND,0,0,0,CHAIN}},
    {{A4},{0,0,F4,0,D4},{D2}},
    {{0,0,D5,0,F5,E5,0,A4},{C4,0,0,G4},{C3,0,0,0,G2},{0,0,CHAIN,0,0,0,SAND}},
    {{C5,0,A4,0,F4},{0,F4,0,A3,0,C4},{F2,0,0,0,A2}},
    {{B3,0,D4,0,0,0,E4},{0,0,0,B4,0,G4},{G2},{0,0,SAND}},
    {{D4},{0,0,0,0,SOFT(A4)},{D2}}
};

/* The second pulse plays after the downbeat. Each street has a
 * pair of three-beat phrases followed by a two-beat answer. */
static const Bar streets[]={
    {{F4,A4,0,D5,0,C5,A4},{0,0,C4,0,0,F4,0,C4},{F2,0,0,C3,0,0,A2},{0,0,SAND,0,0,SAND}},
    {{G4,0,E4,0,0,0,C4,E4},{0,C4,0,G3,0,C4},{C3,0,0,G2,0,0,E2}},
    {{F4,0,D4,A4,0,G4,F4},{0,0,Bb3,0,0,D4,0,F4},{Bb2,0,0,F2,0,0,G2},{0,0,SAND,0,0,SAND}},
    {{E4,0,0,Cs4,0,0,0,E4},{0,A3,0,0,E4},{A2}},
    {{F4,A4,0,D5,0,C5,A4},{0,0,F4,0,0,A4,0,F4},{D2,0,0,A2,0,0,D3},{0,0,SAND,0,0,SAND}},
    {{D5,0,F5,E5,0,D5,0,C5},{0,E4,0,0,G4,0,A4},{C3,0,0,G2,0,0,C3}},
    {{D5,0,0,B4,0,G4,E4},{0,0,D4,0,0,B3,0,D4},{G2,0,0,D3,0,0,A2},{0,0,SAND}},
    {{F4},{0,0,D4,0,0,A3},{D2}}
};

/* The winding drum, one tooth per simulation tick in the live shaft. */
static const Bar pit[]={
    {{0,0,A4,0,0,0,SOFT(D5)},{D3,0,0,F3},{D2,0,0,0,A2},{THUD,0,0,CHAIN,0,0,RIM}},
    {{0,0,0,0,SOFT(E5)},{0,0,A3,0,0,C4},{C3},{0,0,CHAIN,0,0,0,SAND}},
    {{F4,0,0,D4},{0,0,G3,0,0,D4},{G2,0,0,0,A2},{THUD,0,0,CHAIN,0,0,RIM}},
    {{0},{0,0,0,0,A3},{D2},{0,0,SAND}},
    {{0,0,A4,0,0,C5,0,SOFT(D5)},{D3,0,0,F3},{D2,0,0,0,A2},{THUD,0,0,CHAIN,0,0,RIM}},
    {{0,0,0,A4,F4},{0,0,F3,0,0,0,C4},{Bb2},{0,0,CHAIN,0,0,0,SAND}},
    {{E4,0,0,0,SOFT(A4)},{0,0,G3,0,0,Cs4},{G2,0,0,0,A2},{THUD,0,0,CHAIN,0,0,SAND}},
    {{D4},{0},{D2}}
};

static const Bar debt[]={
    {{A4,0,Cs5,0,0,0,Bb4},{0,0,0,0,E4},{A2},{0,0,0,RIM}},
    {{0,0,0,A4},{0,0,G4},{0,0,E2}},
    {{F4,0,0,0,E4},{0,D4,0,0,0,0,Cs4},{D3,0,0,0,A2},{0,0,0,RIM}},
    {{0},{0,0,0,0,SOFT(E4)}},
    {{0,0,Cs5,0,Bb4,0,A4},{A3,0,0,0,E4},{A2},{0,0,0,RIM}},
    {{G4,0,E4},{0,0,0,0,SOFT(Bb3)},{E2}},
    {{Cs4},{0,0,0,0,SOFT(A3)},{A2},{0,0,0,RIM}},
    {{0}}
};

static const Bar post[]={
    {{D5,0,0,0,SOFT(A4)},{0,0,F4},{D3}},
    {{0},{0,0,0,0,C4}},
    {{E5,0,0,C5,0,0,G4},{0,0,E4},{C3},{0,0,0,SAND}},
    {{0}},
    {{A4,0,D5},{0,0,0,0,SOFT(F4)},{F2}},
    {{0}},
    {{0,0,0,0,SOFT(E4)},{0,A3},{A2}},
    {{0}}
};

static const Bar alarm[]={
    {{D4,0,0,Eb4,0,0,A3},{0,0,Ab3,0,0,D4},{D2,0,0,0,D2},{THUD,0,0,RIM,0,0,CHAIN}},
    {{0,0,D4,0,F4,Eb4},{0,0,0,0,A3,0,C4},{C3,0,0,0,A2},{0,0,SAND,0,0,0,RIM}},
    {{D4,0,0,Eb4,0,0,Ab4},{0,0,Ab3,0,0,D4},{D2,0,0,0,D2},{THUD,0,0,RIM,0,0,CHAIN}},
    {{A4,0,0,0,0,0,Eb4},{0,0,E4},{A2}},
    {{D4,0,0,F4,Eb4,0,A3},{0,0,Ab3,0,0,D4},{D2,0,0,0,D2},{THUD,0,0,RIM,0,0,CHAIN}},
    {{0},{0,0,Eb4,0,0,A3},{Eb2,0,0,0,A2},{0,0,SAND,0,0,0,RIM}},
    {{0,0,D5,0,0,SOFT(Eb5)},{A3,0,0,0,Eb4},{D2},{THUD,0,0,CHAIN}},
    {{0},{0,0,SOFT(Ab3)}}
};

static const Bar beneath[]={
    {{D5,0,0,0,0,SOFT(Eb5)},{0,0,Ab3},{LONG(D2)},{THUD}},
    {{0,0,0,A4},{0,0,Eb4,0,0,D4},{Ab2}},
    {{F4,0,0,0,0,E4},{0,0,B3,0,0,0,Eb4},{LONG(B2)},{0,0,0,SAND}},
    {{0},{0,0,SOFT(Ab4)},{Eb2}},
    {{D5,0,F5,Eb5,0,Ab4},{0,0,0,0,Ab3},{LONG(D2)},{THUD}},
    {{C5,0,0,0,B4},{0,0,F4},{Ab2}},
    {{0,0,0,Eb4,0,0,SOFT(A3)},{0,Ab3,0,0,0,B3},{LONG(Eb2)},{0,0,0,SAND}},
    {{0}}
};

static const Bar crown[]={
    {{D5,0,Fs5,E5,0,A4,0,Cs5},{0,A3,0,0,Fs4},{D2,0,0,0,A2},{THUD}},
    {{D5,0,0,A5,0,Fs5,E5},{0,D4,0,0,A4},{D3,0,0,0,Fs2}},
    {{G5,0,0,Fs5,0,E5,D5},{0,0,G4,0,0,B4},{G2,0,0,0,D3},{0,0,0,SAND}},
    {{Cs5,0,0,E5},{0,A4,0,0,Cs4},{A2}},
    {{D5,0,0,A4,0,0,B4},{0,0,Fs4,0,0,D4},{LONG(B2)},{THUD}},
    {{G4,0,B4,0,A4,0,Cs5},{0,0,D4,0,0,E4},{G2,0,0,0,A2}},
    {{D5},{0,0,A4,0,Fs4,0,D4},{LONG(D2)}},
    {{0}}
};

static const Bar empty[]={
    {{D4,0,F4,Eb4,0,A3},{0,0,0,0,D3},{LONG(D2)},{THUD}},
    {{Ab3,0,0,0,G3},{0,0,C4},{C3}},
    {{F3,0,0,0,Eb3},{0,0,A3},{Bb2}},
    {{D3},{0,0,0,SOFT(Ab3)},{LONG(D2)}},
    {{0}},
    {{0,0,0,SOFT(D5)}},
    {{0}},
    {{0}}
};

/* Only these three bytes occupy fixed WRAM. The opening and field
 * run with the book bank unmapped. The top bit of position marks
 * a second, quieter pass through the tune. */
static uint8_t song, position, wait_frames;
enum {
    OFF, TITLE, ROAD, STREET, PIT, DEBT, POST, ALARM, DEEP, WIN, LOSS,
#ifdef MINE_HOURS
    HOUSE, WORKSHOPS, METROPOLIS, INQUEST, BELL, STAG, MOTH,
#endif
    MUTED=255
};
typedef struct { const Bar *bars; uint8_t steps, tempo, duty; } Part;
#define PART(a,t,d) {a,sizeof(a)/sizeof(Bar)*8u,t,d}
#ifdef MINE_HOURS
#include "hours/score.inc"
enum { SHIFT_PENDING=32u, SCORE_FLAGS=AWAKE_MASK|SHIFT_PENDING };

void score_shift(void) MINE_BANKED
{
    /* Travel and batches can close several shifts before the next frame. */
    if (!R.muted && !R.ending) wait_frames|=SHIFT_PENDING;
    else wait_frames&=(uint8_t)~SHIFT_PENDING;
}

static void shift_bell(void)
{
    if (!(wait_frames&SHIFT_PENDING) || (NR52_REG&2u)) return;
    wait_frames&=(uint8_t)~SHIFT_PENDING;
    /* The narrow pulse gives one D6 strike bright upper partials.
     * The falling envelope and 26 length ticks release it within 102 ms. */
    uint16_t pitch=periods[D6];
    NR21_REG=38u;
    NR22_REG=0x51u;
    NR23_REG=pitch;
    NR24_REG=0xc0u|(pitch>>8);
}
#endif
static const Part parts[]={
    {0,0,0,0}, PART(winding,12,0x40), PART(road,14,0x80),
    PART(streets,10,0x40), PART(pit,15,0x00), PART(debt,16,0x00),
    PART(post,17,0x80), PART(alarm,8,0x40), PART(beneath,19,0x80),
    PART(crown,11,0x40), PART(empty,21,0x80)
#ifdef MINE_HOURS
    , PART(house_hours,13,0x40), PART(workshops,10,0x40),
    PART(metropolis,9,0x80), PART(inquest,15,0x00),
    PART(bell_below,18,0x80), PART(hollow_stag,11,0x40),
    PART(moth_queen,14,0x00)
#endif
};

static void power(void)
{
    /* A rounded reed with a small second peak. Only touch wave RAM
     * with its DAC off. Center every voice for the handheld speaker. */
    static const uint8_t reed[]={
        0x00,0x13,0x59,0xcf,0xfe,0xdb,0x98,0x77,
        0x78,0x99,0x87,0x54,0x32,0x21,0x10,0x00
    };
    NR52_REG=0;
    NR52_REG=0x80;
    NR51_REG=0;
    NR50_REG=0x66;
    NR10_REG=NR30_REG=0;
    for (uint8_t i=0;i<16;++i) AUD3WAVE[i]=reed[i];
    NR30_REG=0x80;
    NR32_REG=0x40;
    NR51_REG=0xff;
}

static void answer(uint8_t key,uint8_t envelope,uint8_t length)
{
    uint16_t pitch=periods[key];
    NR21_REG=0x80u|length;
    NR22_REG=envelope;
    NR23_REG=pitch;
    NR24_REG=0xc0u|(pitch>>8);
}

static void tap(uint8_t kind)
{
    static const uint8_t colour[]={0,0x35,0x4c,0x29,0x65
#ifdef MINE_HOURS
        ,0x2d,0x63
#endif
    };
    static const uint8_t duration[]={0,54,48,56,37
#ifdef MINE_HOURS
        ,57,49
#endif
    };
    NR41_REG=duration[kind];
#ifdef MINE_HOURS
    /* A brief, pitched crack for a hand. A lower, wider knock for plant. */
    static const uint8_t envelope[]={0,0x21,0x21,0x21,0x32,0x41,0x42};
    NR42_REG=envelope[kind];
#else
    NR42_REG=kind==THUD ? 0x32 : 0x21;
#endif
    NR43_REG=colour[kind];
    NR44_REG=0xc0;
}

static void play(uint8_t part,uint8_t field,uint8_t occupied)
{
#ifdef MINE_HOURS
    uint8_t carry=city_score(part) && city_score(song);
    if (part!=song && !carry) {
        if (!song) power();
        position=0;
    } else if (!field && (wait_frames&FRAME_WAIT) && (--wait_frames&FRAME_WAIT)) {
        song=part;
        return;
    }
    song=part;
#else
    if (part!=song) {
        if (!song) power();
        song=part;
        position=0;
    }
    else if (!field && wait_frames && --wait_frames) return;
#endif
    const Part *track=parts+part;
    uint8_t echo=position&128u;
    /* Both endings close on a single cadence. Leave the score page quiet. */
    if (echo && (part==WIN || part==LOSS)) return;
    const Bar *bars=track->bars;
#ifdef MINE_HOURS
    if (part==PIT && field==UNDERGROUND) bars=gallery;
#endif
    const Bar *bar=bars+((position&127u)>>3);
    uint8_t at=position&7u;
#ifdef MINE_HOURS
    wait_frames=(wait_frames&SCORE_FLAGS)|track->tempo;
    uint8_t bass_level=(part==MOTH || (part==PIT && field==ABOVE_GROUND)) ? 0x60 : 0x40;
    if ((NR32_REG&0x60u)!=bass_level) NR32_REG=bass_level;
#else
    wait_frames=track->tempo;
#endif
    if ((++position&127u)==track->steps) position=echo^128u;

    uint8_t n=bar->bass[at];
    if (n) {
        uint16_t base=periods[(n&63u)+12u];
        NR31_REG=n&64u ? 58u : 142u;
        NR33_REG=base;
        NR34_REG=0xc0u|(base>>8);
    }
    n=bar->tune[at];
    if (n) {
        uint8_t key=n&63u;
        if (echo) key-=12u;
        uint16_t pitch=periods[key];
        NR11_REG=echo ? 0x80u : track->duty;
        NR12_REG=n&128u ? 0x23 : echo ? 0x43 : at ? 0x52 : 0x62;
        NR13_REG=pitch;
        NR14_REG=0xc0u|(pitch>>8);
    }
    n=bar->reply[at];
    if (n && !occupied) answer(n&63u,n&128u ? 0x22 : 0x33,8);
#ifdef MINE_HOURS
    if (field && house.condition==WORKING && (SVBK_REG&6u)==0u) {
        uint8_t strikes=0;
        for (uint8_t i=0;i<SIM_ENEMY_CAPACITY;++i) strikes|=hours_plant_strikes[i];
        /* Give a shared tick one voice. Plant takes the heavier accent. */
        if (strikes&HOURS_PLANT_FRESH) { tap(PLANT_CONTACT); return; }
        if (response_hits) { tap(HAND_CONTACT); return; }
    }
#endif
    n=bar->brush[at];
    if (n && (!echo || n==THUD)) tap(n);
}

void score_title(uint8_t moved) MINE_BANKED
{
#ifdef MINE_HOURS
    wait_frames&=FRAME_WAIT;
#endif
    if (song==MUTED) return;
    play(TITLE,0,moved);
    if (moved) answer(A5,0x31,50);
}

void score_opening(void) MINE_BANKED
{
    if (song==MUTED) return;
    uint8_t part=ROAD;
    switch (house.page) {
    case H_TOWN: part=STREET; break;
    case H_DISPATCH: case H_AT_MINE: part=ALARM; break;
    case H_TELLER: case H_BROKER: case H_OFFER: part=DEBT; break;
    case H_SHRINE: part=DEEP; break;
    case H_SIGNED: part=POST; break;
    }
    play(part,0,0);
}

void score_field(void) MINE_BANKED
{
    if (song==MUTED || house.page) return;
#ifndef MINE_HOURS
    if (song==DEEP) { play(DEEP,1,0); return; }
#endif
    uint8_t threat=!mine_sim.lift.hp || mine_sim.debt;
    for (uint8_t i=0;i<SIM_ENEMY_CAPACITY;++i) threat|=mine_sim.enemies[i].kind;
#ifdef MINE_HOURS
    uint8_t awake=wait_frames>>AWAKE_SHIFT;
    uint8_t part=threat ? ALARM : awake ? power_score(awake-1u) : PIT;
    play(part,ui.y>WORLD_SURFACE_Y ? UNDERGROUND : ABOVE_GROUND,0);
    shift_bell();
#else
    play(threat ? ALARM : PIT,1,0);
#endif
}

static void silence(void)
{
    if (song!=MUTED) {
        NR51_REG=0;
        NR52_REG=0;
        song=MUTED;
    }
    U.sound_step=0;
#ifdef MINE_HOURS
    wait_frames&=(uint8_t)~SHIFT_PENDING;
#endif
}

/* Cursor, forward, back, contract, refusal, resolution, sound on.
 * The two-note receipts occupy pulse two until their reply decays. */
void page_beep(uint8_t sound) MINE_BANKED
{
    static const uint8_t keys[]={A5,D5,A4,D5,Eb4,D4,A4};
    if (R.muted) { silence(); return; }
#ifdef MINE_HOURS
    /* Let a signed order or refusal finish over a subsequent cursor move. */
    if (sound<3u && U.sound>=3u && U.sound_step>=7u) return;
#endif
    if (song==MUTED || !song) {
        power();
        song=POST;
        position=0;
#ifdef MINE_HOURS
        wait_frames=(wait_frames&SHIFT_PENDING)|9u;
#else
        wait_frames=9;
#endif
    }
    U.sound=sound;
    U.sound_step=sound>=3u ? 18u : 5u;
#ifdef MINE_HOURS
    answer(keys[sound],sound==0u ? 0x21 : sound<3u ? 0x32 : 0x42,
           sound==0u ? 54u : sound<3u ? 45u : 36u);
#else
    answer(keys[sound],sound ? 0x42 : 0x21,sound ? 36u : 54u);
#endif
}

static uint8_t book_part(void)
{
    if (R.ending) return R.ending==DEVOURED ? LOSS : WIN;
#ifdef MINE_HOURS
    return hours_book_part();
#else
    if (R.crisis || U.page==PG_CHAPEL || U.page==PG_OATH || U.page==PG_MOUNT) return DEEP;
    if (U.page==PG_CONFIRM || U.page==PG_BAD || U.page==PG_NEWS)
        return song ? song : POST;
    if (R.debt && R.deadline<=2u) return DEBT;
    if (U.page==PG_NOTE || (U.page>=PG_FINANCE && U.page<=PG_PATRON)) return DEBT;
    if (U.page==PG_TOWN || U.page==PG_PRIVILEGE || (U.page>=PG_WARD && U.page<=PG_GOOD) ||
        (U.page>=PG_BLOCK && U.page<=PG_ADDRESSES)) return STREET;
    if (U.page==PG_MINE || U.page==PG_WORKS || U.page==PG_UPKEEP)
        return R.where<PITS && R.site[R.where].fault ? ALARM : PIT;
    if (U.page==PG_DESK || (U.page>=PG_REPORT && U.page<=PG_LETTERS) ||
        U.page==PG_GUIDE || U.page==PG_FILE || U.page==PG_RESUME) return POST;
    return ROAD;
#endif
}

void page_music(void) MINE_BANKED
{
    if (R.muted) { silence(); return; }
    if (song==MUTED) song=OFF;
#ifdef MINE_HOURS
    /* Cache the revealed power while the book is mapped. The field
     * only reads fixed WRAM and the active mine. */
    uint8_t awake=R.crisis && R.sleeper<SPIRITS ? R.sleeper+1u : 0;
    wait_frames=(wait_frames&(SHIFT_PENDING|FRAME_WAIT))|(awake<<AWAKE_SHIFT);
    if (R.ending || U.page==PG_ORIGIN || U.page==PG_RESUME || U.page==PG_RESTORE)
        wait_frames&=(uint8_t)~SHIFT_PENDING;
#endif
    if (U.sound_step && --U.sound_step==12u) {
        static const uint8_t replies[]={A5,D4,Fs4,D5};
        answer(U.sound==5u && R.ending==DEVOURED ? Ab3 : replies[U.sound-3u],0x43,10);
    }
    play(book_part(),0,U.sound_step);
#ifdef MINE_HOURS
    /* Leave the receipt and answering pulse intact. Start only in a
     * rest with enough time before the next score step. */
    if (!U.sound_step && (wait_frames&FRAME_WAIT)>=7u) shift_bell();
#endif
}
