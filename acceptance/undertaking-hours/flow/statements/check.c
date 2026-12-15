/* Reuse the flow suite's production controller and compositor fixture. */
#define main flow_layout_main
#include "../layout.c"
#undef main
#include "hours/risk.h"

static unsigned report_width;
static char widest_report_line[40];

static uint8_t report_choice(uint8_t row)
{
    for (uint8_t i=0;i<U.choices;++i) if (U.row[i]==row) return i;
    return NONE;
}

static void reading_is(uint8_t row,uint8_t topic,const char *text)
{
    uint8_t i=report_choice(row);
    assert(i!=NONE && U.opcode[i]==PG_MANUAL && U.param[i]==topic);
    assert(!strcmp(U.line[row],text));
}

static void inspect_statement(void)
{
    unsigned clipped=dropped[PG_REPORT];
    inspect();
    assert(dropped[PG_REPORT]==clipped);
    assert(U.choices<=12 && U.tabs==2 && U.leaves==2);
    assert(!strcmp(U.line[0],U.tab ? "Accounts  [Steward]" : "[Accounts]  Steward"));
    for (uint8_t row=1;row<17;++row) {
        uint8_t i=report_choice(row);
        assert((i!=NONE && U.opcode[i]==PG_MANUAL)==!strncmp(U.line[row],"[i] ",4));
        if (!U.line[row][0]) continue;
        unsigned width=measure(U.line[row])+(U.style[row]==4u ? 14u : U.style[row]==3u ? 0u : 5u);
        if (width>report_width) {
            report_width=width;
            strcpy(widest_report_line,U.line[row]);
        }
    }
    uint8_t cursor=U.cursor;
    visit_options();
    U.cursor=cursor;
}

static void recall_is_available(uint8_t id)
{
    assert(U.page==PG_REPORT && U.ref==id && U.leaf==0 && U.cursor==0);
    assert(U.row[0]==2 && U.opcode[0]==OP_REVIEW+ACT_ASSIGN && U.param[0]==HOURS_ASSIGN(id,0));
    assert(!strcmp(U.line[2],"Recall steward at risk"));
    Realm before=R;
    press(UI_A);
    assert(U.page==PG_CONFIRM && U.code==ACT_ASSIGN && U.arg==HOURS_ASSIGN(id,0));
    press(UI_B);
    assert(U.page==PG_REPORT && U.ref==id && !U.leaf && !U.cursor);
    assert(!memcmp(&before,&R,sizeof R));
}

static void check_mail(void)
{
    opening(0x51a7u);
    at(CITY);
    R.turn=40;
    Holding *h=&R.site[HOME_PIT];
    h->owned=1;
    h->product=CINDER;
    R.inventory[CINDER]=22;
    h->officer=2;
    R.officer[0].hired=R.officer[1].hired=1;
    HRS.leader[0].identity=0;
    HRS.leader[1].identity=35;
    h->known=(Ledger){.tick=37,.till=81,.stock=17,.gross=134,.cost=234,
        .units=5,.officer=1,.cargo=2};
    h->due=2;
    h->fault=RAID;
    h->strength=5;
    h->letter=(Ledger){.tick=39,.fault=RAID,.strength=5,.officer=2,.cargo=7};
    HRS.threat[HOME_PIT]=(HZ_CRIME+1u)*6u;
    open_card(PG_REPORT,HOME_PIT);
    page_build();
    inspect_statement();
    reading_is(3,HI_STATEMENT,"[i] Filed shift 37");
    reading_is(4,HI_MAIL,"[i] Report age 3 shifts");
    reading_is(5,HI_STATEMENT,"[i] Filed state Open");
    reading_is(9,HI_TILL,"[i] Mine till $81");
    reading_is(10,HI_ORE,"[i] Ore under drills 17");
    reading_is(11,HI_OUTPUT,"[i] Filed ore sold 5");
    reading_is(12,HI_SALES,"[i] Filed shift gross $134");
    reading_is(13,HI_EXPENSES,"[i] Filed shift costs $234");
    reading_is(14,HI_PROFITS,"[i] Net loss $100");
    assert(!U.line[2][0] && !U.line[6][0] && !U.line[7][0]);

    U.cursor=U.choices-1u;
    press(UI_DOWN);
    assert(U.tab==0 && U.leaf==1 && !U.cursor);
    inspect_statement();
    reading_is(4,HI_TIME,"[i] Current shift 40");
    reading_is(5,HI_MAIL,"[i] Next mail in 2 shifts");
    reading_is(7,HI_CARGO,"[i] Cargo received 2 " WARE_CINDER);
    reading_is(8,HI_STOCK,"[i] Warehouse now 22 " WARE_CINDER);
    press(UI_UP);
    assert(U.tab==0 && !U.leaf && U.cursor==U.choices-1u);
    press(UI_RIGHT);
    assert(U.tab==1 && !U.leaf && !U.cursor);
    reading_is(9,HI_POST,"[i] Filed steward Inez Shaw");
    reading_is(10,HI_ASSIGN,"[i] Assigned Leopold Katz");
    assert(!U.line[2][0] && !U.line[6][0] && !U.line[7][0]);
    inspect_statement();

    campaign_deliver(HOME_PIT);
    open_card(PG_REPORT,HOME_PIT);
    page_build();
    for (uint8_t tab=0;tab<2u;++tab) {
        if (tab) press(UI_RIGHT);
        recall_is_available(HOME_PIT);
        reading_is(3,HI_STATEMENT,"[i] Filed shift 39");
        reading_is(4,HI_MAIL,"[i] Report age 1 shift");
        reading_is(5,HI_BILL,"[i] Filed state Plant damage");
        reading_is(6,HI_HAZARD,"[i] Severity 5");
        reading_is(7,HI_CRIME,"[i] Filed cause Crime");
        inspect_statement();
    }
    press(UI_LEFT);
    U.cursor=U.choices-1u;
    press(UI_DOWN);
    reading_is(5,HI_MAIL,"[i] No mail in transit");
    reading_is(7,HI_CARGO,"[i] Cargo received 7 " WARE_CINDER);
    reading_is(8,HI_STOCK,"[i] Warehouse now 29 " WARE_CINDER);

    h->known.fault=DRY;
    for (uint8_t tab=0;tab<2u;++tab) {
        open_card(PG_REPORT,HOME_PIT);
        U.tab=tab;
        page_build();
        assert(!U.line[2][0] && !U.line[7][0]);
        reading_is(5,HI_REPAIR,"[i] Filed state Rigs idle");
        assert(report_choice(6)==NONE && !strcmp(U.line[6],"Inspect rigs at the mine."));
        inspect_statement();
    }
    puts("Filed conditions, cause and money follow the delivered statement. House stock and mail timing update independently.");
    puts("Both tabs offer free recall review after delivery. An idle rigs report shows inspection advice without a severity or recall.");
}

static void check_names_and_limits(void)
{
    opening(0x51a7u);
    established(3);
    at(CITY);
    for (uint8_t id=0;id<TITLES;++id) {
        Holding *h=&R.site[id];
        h->known.tick=0;
        h->known.till=h->known.stock=h->known.gross=65535u;
        h->known.cost=65534u;
        h->known.units=255;
        h->known.cargo=99;
        h->known.sway=5;
        h->known.fault=RAID;
        h->known.strength=6;
        HRS.threat[id]=(HZ_POLITICS+1u)*25u;
        for (uint8_t identity=0;identity<HOURS_CANDIDATES;++identity) {
            HRS.leader[id].identity=identity;
            open_card(PG_REPORT,id);
            U.tab=1;
            page_build();
            inspect_statement();
        }
        for (uint8_t tab=0;tab<2u;++tab) for (uint8_t leaf=0;leaf<2u;++leaf) {
            open_card(PG_REPORT,id);
            U.tab=tab;
            U.leaf=leaf;
            page_build();
            inspect_statement();
        }
    }
}

static void check_ward(void)
{
    uint8_t id=DISTRICT;
    opening(0x51a7u);
    at(RELAY);
    R.turn=7;
    Holding *h=&R.site[id];
    h->owned=h->autonomous=1;
    R.votes[0]=5;
    h->known=(Ledger){.tick=6,.till=325,.stock=128,.units=2,.gross=12,.cost=8,.sway=1};
    open_card(PG_REPORT,id);
    page_build();
    reading_is(9,HI_SALES,"[i] Total income $325");
    reading_is(10,HI_EXPENSES,"[i] Total costs $128");
    reading_is(11,HI_OUTPUT,"[i] Made 2 " WARE_GLASS);
    reading_is(14,HI_PROFITS,"[i] Net gain $4");
    inspect_statement();
    press(UI_RIGHT);
    reading_is(11,HI_SUPPORT,"[i] Filed support 1");
    reading_is(12,HI_PRODUCTION,"[i] Batch order On");
    inspect_statement();
}

int main(void)
{
    check_mail();
    check_ward();
    check_names_and_limits();
    printf("%u cards, %u lines, %u help returns, %u cancelled recall reviews, %u layout failures\n",
           cards,rows,help_returns,quote_returns,failures);
    printf("Widest report row with inset is %u px | %s\n",report_width,widest_report_line);
    return failures!=0;
}
