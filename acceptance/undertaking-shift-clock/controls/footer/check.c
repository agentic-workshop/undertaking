#include "album.h"
#include "face.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

Album album;
Realm realm;

void hours_scroll_finish(uint8_t expanded);
void hours_scroll_controls(void);

static uint8_t temporary, replacing;
static unsigned cases, widest;

uint8_t campaign_volatile(void) { return temporary; }
uint8_t campaign_replacing(void) { return replacing; }
void hours_caption(uint8_t y, uint8_t tag) { (void)y; (void)tag; }

static void check(const char *expected)
{
    const char *line=U.line[17];
    assert(!U.invalid && U.style[17]==2);
    unsigned width=0;
    for (const unsigned char *p=(const unsigned char *)line;*p;++p)
        width+=advance[*p-32u];
    if (width) --width;
    if (strcmp(line,expected) || width>152u) {
        fprintf(stderr,"Expected %s, got %s (%u pixels)\n",expected,line,width);
        assert(0);
    }
    if (width>widest) widest=width;
    ++cases;
}

static void page(uint8_t tag)
{
    memset(&U,0,sizeof U);
    U.page=tag;
    U.tabs=U.leaves=1;
}

static void focus(uint8_t cursor,const char *expected)
{
    U.cursor=cursor;
    hours_scroll_controls();
    check(expected);
}

int main(void)
{
    page(PG_CANDIDATE);
    U.choices=3;
    U.opcode[0]=PG_MANUAL;
    U.opcode[1]=OP_REVIEW+ACT_RECRUIT;
    U.opcode[2]=OP_BACK;
    hours_scroll_finish(1);
    check("A Read  B Back  U/D Move");
    focus(1,"A Review  B Back  U/D Move");
    focus(2,"A/B Back  U/D Move");

    page(PG_CONFIRM);
    U.choices=2;
    U.opcode[0]=PG_MANUAL;
    U.opcode[1]=OP_ACCEPT;
    hours_scroll_finish(1);
    check("A Read  B Cancel  U/D Move");
    focus(1,"A Sign  B Cancel  U/D Move");
    U.opcode[1]=OP_BACK;
    focus(1,"A/B Cancel  U/D Move");
    U.opcode[1]=PG_SHIFT;
    focus(1,"A Find work  B Cancel  U/D Move");

    U.opcode[0]=OP_ACCEPT;
    U.opcode[1]=PG_MANUAL;
    U.cursor=0;
    U.code=ACT_CREDIT;
    HRS.quarter=3;
    R.crisis=R.clock=1;
    hours_scroll_finish(0);
    check("A Sign  B Cancel  1/4  Last shift!");
    focus(1,"A Read  B Cancel  U/D Move");
    R.clock=2;
    focus(0,"A Sign  B Cancel  1/4  Shift ends");
    U.code=ACT_BLOCK;
    focus(0,"A Sign  B Cancel  1 shift");

    page(PG_GOOD);
    U.choices=3;
    U.opcode[0]=OP_ACTION+ACT_BUY_GOOD;
    U.opcode[1]=OP_ACTION+ACT_SELL_GOOD;
    U.opcode[2]=OP_ACTION+ACT_WORK;
    hours_scroll_finish(0);
    check("A Quote  B Back  U/D Move");
    focus(1,"A Quote  B Back  U/D Move");
    focus(2,"A Work  B Back  1 shift");
    R.crisis=R.clock=1;
    focus(2,"A Work  B Back  Last shift!");
    U.opcode[2]=OP_ACTION+ACT_EXPLORE;
    focus(2,"A File  B Back  Last shift!");
    U.opcode[2]=OP_ACTION+ACT_WAIT;
    U.param[2]=3;
    R.clock=3;
    focus(2,"A Run  B Back  Deadline expires");
    R.crisis=0;
    U.choices=0;
    U.mark=1;
    hours_scroll_finish(0);
    check("A Sign  B Cancel");
    U.mark=0x81;
    hours_scroll_finish(0);
    check("B Close");
    U.mark=0x80;
    hours_scroll_finish(0);
    check("B Close");

    page(PG_RISK);
    U.tabs=2;
    U.leaves=4;
    U.leaf=1;
    U.choices=2;
    U.opcode[0]=OP_REVIEW+ACT_GUARD;
    U.opcode[1]=PG_MANUAL;
    U.cursor=255;
    R.ready=1;
    hours_scroll_finish(1);
    check("A Read  B Back  L/R Tabs U/D");
    assert(U.cursor==1 && U.first_row==24 && U.scroll==52 && U.marker==80);
    focus(0,"A Review  B Back  L/R Tabs U/D");
    R.ready=0;
    hours_scroll_finish(1);
    check("A Review  B Back  L/R Tabs U/D");
    assert(U.first_row==8 && U.scroll==40 && U.marker==72);
    R.ready=1;
    U.start=5;
    hours_scroll_finish(1);
    check("A Review  B Back  L/R Tabs U/D");
    assert(U.first_row==48 && U.scroll==70 && U.marker==92);

    page(PG_MANUAL);
    U.leaves=2;
    hours_scroll_finish(1);
    check("B Back  U/D Read");
    U.leaves=1;
    hours_scroll_finish(1);
    check("B Back");

    page(PG_GUIDE);
    U.tabs=2;
    U.choices=2;
    U.opcode[0]=OP_SAVE;
    U.opcode[1]=PG_MANUAL;
    hours_scroll_finish(0);
    check("A Save  B Back  L/R Tabs");
    temporary=1;
    focus(0,"A Mark  B Back  L/R Tabs");
    temporary=0;
    replacing=1;
    focus(0,"A Review  B Back  L/R Tabs");
    temporary=1;
    focus(0,"A Review  B Back  L/R Tabs");
    focus(1,"A Read  B Back  L/R Tabs");

    page(PG_RESTORE);
    U.choices=2;
    U.opcode[0]=OP_BACK;
    U.opcode[1]=OP_LOAD;
    hours_scroll_finish(0);
    check("A/B Cancel  U/D Move");
    focus(1,"A Restore  B Cancel  U/D Move");
    U.ref=1;
    U.opcode[1]=OP_SAVE;
    focus(1,"A Replace  B Cancel  U/D Move");

    page(PG_MINE);
    U.choices=1;
    U.opcode[0]=OP_ENTER;
    hours_scroll_finish(0);
    check("A Enter  B Mine  Sel  Start Guide");
    page(PG_WOKE);
    U.choices=1;
    U.opcode[0]=OP_HERE;
    hours_scroll_finish(0);
    check("A Return  B Back  Sel  Start Guide");

    page(PG_CLASH);
    strcpy(U.line[17],"A Commit   Deadline expires");
    U.style[17]=2;
    hours_scroll_finish(0);
    check("A Commit   Deadline expires");
    printf("PASS %u footer prompts through the production builder and GB font, maximum %u pixels\n",cases,widest);
    puts("PASS signed text scroll tracks start at 24px, preserving the active leaf and the full art-backed track");
    return 0;
}
