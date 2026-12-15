#include <assert.h>
#include <stdio.h>
#include <string.h>
#define HOUSE_LETTERPRESS_MARKS
#include "type.h"
#include "hours/sheets.h"
#include "hours/leaders.h"
#include "hours/talents.h"
#include "hours/risk.h"
#include "face.h"

static struct {
    uint8_t line[320], invalid;
} v;
#include "letterpress.h"

static unsigned cards, rows, articles, widest;

/* Only the display and pad hardware are replaced in this fixture. */
void ui_init(void) {}
void page_beep(uint8_t n) { (void)n; }
void page_motion(void) {}
void page_point(void) {}
void page_render(uint8_t n) { (void)n; }
void hal_vsync(void) {}
uint8_t hal_pad(void) { return 0; }

static void card(uint8_t ref)
{
    memset(&U,0,sizeof U);
    U.page=PG_SHEET;
    U.ref=ref;
    U.anchor=NONE;
    page_build();
}

static void position(uint8_t ref,uint8_t tab,uint8_t leaf,uint8_t cursor)
{
    assert(U.page==PG_SHEET && U.ref==ref && U.tab==tab && U.leaf==leaf && U.cursor==cursor);
}

static void tap(uint8_t key)
{
    page_key(key);
    page_build();
    assert(!U.invalid);
}

static void assess(void)
{
    ++cards;
    assert(U.tabs==hours_sheet_tabs(U.ref) && U.choices<=12u && U.choices);
    assert(U.tabs==1u || U.style[0]==7);
    assert(!U.invalid && U.line[1][0] && U.line[2][0]);
    for (uint8_t y=0;y<18u;++y) {
        const char *s=U.line[y];
        if (!*s) continue;
        uint8_t style=U.style[y];
        unsigned width=measure(s);
        unsigned limit=style==4u ? 138u : 150u;
        if (width>limit) fprintf(stderr,"Overfull %u.%u.%u row %u (%u px): %s\n",U.ref,U.tab,U.leaf,y,width,s);
        assert(width<=limit);
        if (width>widest) widest=width;
        ++rows;
    }
    for (uint8_t i=0;i<U.choices;++i) {
        assert(U.row[i]<17u && U.style[U.row[i]]==4u);
        assert(!i || U.row[i]>U.row[i-1u]);
        assert((U.opcode[i]==PG_MANUAL)==!strncmp(U.line[U.row[i]],"[i] ",4));
    }
}

static void scan(uint8_t ref)
{
    card(ref);
    Realm before=R;
    for (uint8_t tab=0;tab<U.tabs;++tab) {
        const uint8_t leaves=U.leaves;
        for (uint8_t leaf=0;leaf<leaves;++leaf) {
            assess();
            const uint8_t choices=U.choices;
            for (uint8_t i=0;i<choices;++i) {
                position(ref,tab,leaf,i);
                if (U.opcode[i]==PG_MANUAL) {
                    const uint8_t topic=U.param[i];
                    tap(UI_A);
                    assert(U.page==PG_MANUAL && U.ref==topic && U.line[1][0] && U.line[4][0]);
                    tap(UI_B);
                    position(ref,tab,leaf,i);
                    assert(U.opcode[U.cursor]==PG_MANUAL && U.param[U.cursor]==topic);
                    ++articles;
                }
                if (i+1u<choices) tap(UI_DOWN);
            }
            if (leaf+1u<leaves) tap(UI_DOWN);
        }
        if (tab+1u<U.tabs) tap(UI_RIGHT);
    }
    assert(!memcmp(&before,&R,sizeof R));
}

static void choose(uint8_t op,uint8_t ref)
{
    while (U.cursor+1u<U.choices && (U.opcode[U.cursor]!=op || U.param[U.cursor]!=ref))
        tap(UI_DOWN);
    assert(U.opcode[U.cursor]==op && U.param[U.cursor]==ref);
    tap(UI_A);
}

static void trail(void)
{
    card(SHEET_OWNER);
    choose(PG_SHEET,SHEET_WARD+2);
    position(SHEET_WARD+2,HST_STATE,0,0);
    choose(PG_SHEET,SHEET_SITE+DISTRICT+2);
    position(SHEET_SITE+DISTRICT+2,HST_STATE,0,0);
    choose(PG_SHEET,SHEET_PERSON+1);
    assert(!strcmp(U.line[1],"Mlle. Voss"));
    tap(UI_RIGHT);
    while (!U.leaf) tap(UI_DOWN);
    choose(PG_MANUAL,HI_SKILL_BASE+HS_OPEN_BOOKS);
    assert(!strcmp(U.line[1],"Open Books"));
    tap(UI_B);
    position(SHEET_PERSON+1,HST_WORK,1,1);
    tap(UI_B);
    assert(U.ref==SHEET_SITE+DISTRICT+2 && U.opcode[U.cursor]==PG_SHEET);
    assert(U.param[U.cursor]==SHEET_PERSON+1 && strstr(U.line[U.row[U.cursor]],"Mlle. Voss"));
    tap(UI_RIGHT);
    tap(UI_RIGHT);
    choose(PG_MANUAL,HI_CRIME);
    assert(!strcmp(U.line[1],"Crime"));
    tap(UI_B);
    assert(U.ref==SHEET_SITE+DISTRICT+2 && U.tab==HST_RISK && U.param[U.cursor]==HI_CRIME);
    tap(UI_B);
    assert(U.ref==SHEET_WARD+2 && U.param[U.cursor]==SHEET_SITE+DISTRICT+2);
    tap(UI_B);
    assert(U.ref==SHEET_OWNER && U.param[U.cursor]==SHEET_WARD+2);
}

typedef struct {
    char line[HST_COUNT][2][18][40];
    uint8_t cursor[HST_COUNT][2];
} Copy;

static void disclosed(uint8_t ref,Copy *copy)
{
    memset(copy,0,sizeof *copy);
    for (uint8_t tab=0;tab<HST_COUNT;++tab) {
        for (uint8_t leaf=0;leaf<hours_sheet_chunks(ref,tab);++leaf) {
            card(ref);
            U.tab=tab;
            U.leaf=leaf;
            page_build();
            memcpy(copy->line[tab][leaf],U.line,sizeof U.line);
            copy->cursor[tab][leaf]=U.choices;
        }
    }
}

static void remote(void)
{
    static Copy expected[4], after;
    const uint8_t id=DISTRICT+2;
    const uint8_t refs[]={SHEET_SITE+DISTRICT+2,SHEET_WARD+2,SHEET_PERSON+1,SHEET_CREW+HOME_PIT};
    R.where=RELAY;
    for (uint8_t i=0;i<4u;++i) disclosed(refs[i],&expected[i]);
    uint8_t authority=hours_leader_filed(1,id);
    uint8_t skill=hours_filed_talent(1,HS_OPEN_BOOKS);
    R.site[id].fault=FALLEN;
    R.site[id].strength=6;
    R.site[id].patrol=3;
    R.site[id].letter.tick=R.turn;
    R.site[id].letter.fault=FALLEN;
    R.site[id].gross=0;
    R.site[id].cost=111;
    R.votes[id-DISTRICT]=0;
    R.officer[1].dead=UNREPORTED;
    HRS.crew[HOME_PIT].bunker=0;
    HRS.crew[HOME_PIT].assigned[0]=0;
    assert(hours_leader_filed(1,id)==authority && skill && hours_filed_talent(1,HS_OPEN_BOOKS)==skill);
    assert(!hours_leader_bonus(1,id) && !hours_talent(1,HS_OPEN_BOOKS));
    for (uint8_t i=0;i<4u;++i) {
        disclosed(refs[i],&after);
        /* Contents beyond each NUL are scratch from earlier construction. */
        for (uint8_t t=0;t<HST_COUNT;++t)
            for (uint8_t l=0;l<2u;++l)
                for (uint8_t y=0;y<18u;++y)
                    assert(!strcmp(after.line[t][l][y],expected[i].line[t][l][y]));
        assert(!memcmp(after.cursor,expected[i].cursor,sizeof after.cursor));
    }
}

static void estate(void)
{
    R.ready=1;
    R.seed=0x51a7;
    R.cash=R.receipts=R.expenses=R.extracted=R.crafted=R.turn=65535u;
    R.debt=R.leverage=R.heat=R.agitation=99;
    for (uint8_t level=0;level<HX_TOTAL;++level) HRS.science[level]=5;
    for (uint8_t id=0;id<TITLES;++id) {
        Holding *h=&R.site[id];
        h->owned=1;
        h->product=id>=DISTRICT ? GLASS+id-DISTRICT : ICHOR;
        h->rank=3;
        h->known.units=255u;
        h->known.till=h->known.stock=h->known.cost=65535u;
        h->known.gross=0;
        h->known.sway=5;
    }
    for (uint8_t i=0;i<STAFF;++i) {
        R.officer[i].hired=1;
        R.officer[i].trade=i%3u;
        HRS.leader[i].identity=i;
        HRS.leader[i].rank=2;
        HRS.leader[i].xp=255;
        HRS.leader[i].loyalty=100;
        HRS.leader[i].corruption=100;
        HRS.leader[i].training=7;
    }
    for (uint8_t i=0;i<HOURS_POSTS;++i) HRS.office[i]=i+1u;
    R.site[DISTRICT+2].officer=R.site[DISTRICT+2].known.officer=2;
    HRS.kit[1]=(HS_OPEN_BOOKS<<4)|HS_NIGHT_WATCH;
    for (uint8_t i=0;i<PITS;++i) {
        HRS.crew[i].hands=24;
        HRS.crew[i].bunker=48;
        HRS.crew[i].assigned[0]=255;
    }
}

int main(void)
{
    estate();
    R.where=CITY;
    for (uint8_t slot=0;slot<STAFF;++slot) scan(SHEET_PERSON+slot);
    for (uint8_t id=0;id<TITLES;++id) scan(SHEET_SITE+id);
    for (uint8_t w=0;w<WARDS;++w) scan(SHEET_WARD+w);
    for (uint8_t i=0;i<PITS;++i) {
        R.where=i;
        scan(SHEET_CREW+i);
    }
    scan(SHEET_OWNER);
    scan(SHEET_HOUSE);
    R.crisis=1;
    R.route=1;
    R.clock=28;
    R.strength=6;
    scan(SHEET_OWNER);
    R.crisis=R.route=0;
    R.ending=4;
    scan(SHEET_OWNER);
    R.ending=0;
    R.where=CITY;
    trail();
    remote();
    R.site[DISTRICT+2].owned=0;
    R.officer[1].dead=DEAD;
    scan(SHEET_PERSON+1);
    scan(SHEET_SITE+DISTRICT+2);
    scan(SHEET_WARD+2);
    R.site[HOME_PIT].owned=0;
    scan(SHEET_CREW+HOME_PIT);
    printf("House of Hours sheets: %u chunks, %u lines, %u information returns, %u px max\n",
           cards,rows,articles,widest);
    return 0;
}
