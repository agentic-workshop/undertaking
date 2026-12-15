#include <assert.h>
#include <stdio.h>
#define HOUSE_LETTERPRESS_MARKS
#include "type.h"
#include "reach.h"
#include "hours/cabinet.h"
#include "hours/leaders.h"
#include "face.h"

Realm realm;
Album album;
HouseVideo house_video;
#define v house_video
#include "letterpress.h"

static uint8_t volatile_book, saved;
static unsigned cards, lines, widest_option, widest_prose;
static unsigned char routes[256][256];

void hours_scroll_begin(uint8_t expanded);
void hours_scroll_finish(uint8_t expanded);

/* The layout fixture links the real register, clock readout, font,
 * tab/scroll compositor, names and campaign count functions. */
uint8_t campaign_volatile(void) { return volatile_book; }
uint8_t campaign_slot(void) { return saved; }
uint8_t hours_tabs(uint8_t page,uint8_t ref)
{
    (void)page;
    (void)ref;
    return HOURS_CABINET_TABS;
}
uint8_t hours_chunks(uint8_t page,uint8_t ref,uint8_t tab)
{
    (void)page;
    (void)ref;
    return hours_cabinet_chunks(tab);
}
void hours_caption(uint8_t y,uint8_t tag)
{
    assert(tag==PG_DESK || tag==PG_CABINET);
    hours_cabinet_caption(y);
}

static void build(uint8_t page,uint8_t tab,uint8_t leaf)
{
    Realm before=R;
    memset(&U,0,sizeof U);
    U.page=page;
    U.tab=tab;
    U.leaf=leaf;
    hours_scroll_begin(1);
    hours_page_cabinet();
    hours_scroll_finish(1);
    assert(!memcmp(&R,&before,sizeof R));
    assert(!U.invalid && U.start==5u && U.style[5]==7u && U.art);
    assert(U.tab==tab && U.leaf==leaf && U.choices<=9u && U.choices);
    assert(U.bar==(hours_cabinet_chunks(tab)>1u));
    assert(strstr(U.line[17],"L/R Tabs") && strstr(U.line[17],"B Back"));

    for (uint8_t i=0;i<U.choices;++i) {
        const uint8_t y=U.row[i], op=U.opcode[i], ref=U.param[i];
        assert(y>=7u && y<=16u && U.style[y]==4u && U.line[y][0]);
        assert(!i || y>U.row[i-1u]);
        assert(op<OP_ACTION);
        if (op==PG_MANUAL) assert(!strncmp(U.line[y],"[i]",3));
        routes[op][ref]=1u;
    }
    for (uint8_t y=5;y<18u;++y) {
        const char *s=U.line[y];
        if (!*s) continue;
        assert(strlen(s)<=39u);
        unsigned width=measure(s);
        unsigned *widest=U.style[y]==4u ? &widest_option : &widest_prose;
        unsigned limit=U.style[y]==4u ? 137u : y==17u ? 150u : 146u;
        if (width>limit) fprintf(stderr,"tab %u leaf %u row %u: %u pixels for %s\n",tab,leaf,y,width,s);
        assert(width<=limit);
        if (width>*widest) *widest=width;
        memset(v.line,0,sizeof v.line);
        v.invalid=0;
        print(U.style[y]==4u ? 14u : 5u,s,3u);
        assert(!v.invalid);
        ++lines;
    }
    ++cards;
}

static uint8_t shown(uint8_t op,uint8_t ref,uint8_t y)
{
    for (uint8_t i=0;i<U.choices;++i)
        if (U.opcode[i]==op && U.param[i]==ref && U.row[i]==y) return 1u;
    return 0;
}

static void release_post(void)
{
    R.site[HOME_PIT].owned=1u;
    R.site[RED_PIT].owned=1u;
    R.site[DEEP_PIT].owned=1u;
    R.name[HOME_PIT]=0u;
    R.name[RED_PIT]=9u;
    R.name[DEEP_PIT]=2u;
    R.site[HOME_PIT].officer=1u;
    R.site[RED_PIT].officer=2u;
    R.site[DEEP_PIT].officer=3u;
    R.officer[0].hired=R.officer[1].hired=R.officer[2].hired=1u;
    HRS.leader[0].identity=0u;
    HRS.leader[1].identity=19u;
    HRS.leader[2].identity=36u;
    HRS.office[HO_WORKS]=1u;
    R.officer[0].dead=UNREPORTED;
    R.site[HOME_PIT].fault=STRIKE;
    R.site[RED_PIT].fault=RAID;
    R.site[RED_PIT].strength=7u;

    build(PG_DESK,0,0);
    assert(!U.line[12][0] && !U.line[13][0] && !U.line[14][0]);
    build(PG_DESK,1,0);
    assert(shown(PG_OFFICER,0,11) && strstr(U.line[11],"Inez Shaw"));

    R.site[HOME_PIT].known.fault=STRIKE;
    R.site[RED_PIT].known.fault=RAID;
    R.site[RED_PIT].known.strength=7u;
    R.site[DEEP_PIT].officer=0u;
    R.letters=6u;
    R.crisis=1u;
    R.clock=28u;
    R.cash=65535u;
    R.turn=65535u;
    HRS.quarter=3u;
    build(PG_DESK,0,0);
    assert(U.art==I_HOURS_SEAL);
    assert(shown(OP_HERE,0,7) && strstr(U.line[7],"Widow's Cut"));
    assert(strstr(U.line[8],"65535") && strstr(U.line[8],"3/4"));
    assert(shown(PG_MANUAL,HI_CASH,9) && strstr(U.line[9],"$65535"));
    assert(shown(PG_MANUAL,HI_CRISIS,10) && strstr(U.line[10],"28 shifts"));
    assert(shown(PG_LETTERS,0,11) && strstr(U.line[11],"6 new"));
    assert(shown(PG_REPORT,HOME_PIT,12) && strstr(U.line[12],"Arrears"));
    assert(shown(PG_POST,DEEP_PIT,13) && strstr(U.line[13],"No steward"));
    assert(shown(PG_REPORT,RED_PIT,14) && strstr(U.line[14],"At risk"));

    R.where=CITY;
    R.site[HOME_PIT].known.fault=CLEAR;
    R.debt=255u;
    R.deadline=0;
    build(PG_CABINET,0,0);
    assert(shown(OP_HERE,0,7) && strstr(U.line[7],"Saint Orra"));
    assert(shown(PG_LOANS,0,12) && strstr(U.line[12],"Loan overdue"));
    R.fine=255u;
    build(PG_CABINET,0,0);
    assert(shown(PG_LOANS,0,12) && strstr(U.line[12],"Unpaid writ"));

    R.officer[0].dead=DEAD;
    build(PG_CABINET,1,0);
    assert(shown(PG_OFFICERS,0,11) && strstr(U.line[11],"Vacant"));
}

static void tree(void)
{
    static const struct { uint8_t op, ref; } required[]={
        {OP_HERE,0},{PG_LETTERS,0},{PG_GOAL,0},{PG_GUIDE,0},{OP_SAVE,0},
        {PG_RESTORE,0},{PG_OFFICERS,0},{PG_CANDIDATES,0},
        {PG_TITLES,0},{PG_SHIFT,0},{PG_TOWN,0},{PG_LINES,NONE},{PG_WORLD,0},
        {PG_PORT,NONE},{PG_ROLL,0},{PG_TENDERS,0},{PG_BOOK,0},
        {PG_TREASURY,0},{PG_LOANS,0},{PG_HOURS_MARKET,CINDER},
        {PG_BAG,0},{PG_RECIPES,GLASS},{PG_SCIENCE,0},{PG_CASES,0},{PG_FACTIONS,0},
        {PG_SHEET,SHEET_OWNER},{PG_SHEET,SHEET_HOUSE},
        {PG_SHEET,SHEET_WARD+3u},{PG_ORDERS,HOME_PIT},{PG_CREWS,HOME_PIT},
        {PG_PLANS,HOME_PIT},{PG_SUPPLY,HOME_PIT},{PG_RISK,HOME_PIT},{PG_SECURITY,HOME_PIT},
    };
    for (uint8_t i=0;i<sizeof required/sizeof *required;++i)
        assert(routes[required[i].op][required[i].ref]);
}

int main(void)
{
    release_post();
    saved=1u;
    R.inventory[SEAL]=99u;
    for (uint8_t layout=0;layout<4u;++layout) {
        R.where=layout==0 ? HOME_PIT : layout==1 ? CITY : NONE;
        R.home=layout==2 ? 0u : reach_hex(19u);
        volatile_book=layout&1u;
        for (uint8_t id=0;id<TITLES;++id) R.site[id].owned=layout<3u;
        for (uint8_t tab=0;tab<HOURS_CABINET_TABS;++tab) {
            for (uint8_t leaf=0;leaf<hours_cabinet_chunks(tab);++leaf)
                build(layout&1u ? PG_CABINET : PG_DESK,tab,leaf);
        }
    }
    tree();
    printf("Hours House host: %u cards, %u lines, option %u px, prose %u px\n",
           cards,lines,widest_option,widest_prose);
    return 0;
}
