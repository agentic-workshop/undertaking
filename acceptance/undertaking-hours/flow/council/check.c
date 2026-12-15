/* Exercise the shipped Council renderer, controller and settlement code. */
#define main flow_layout_main
#include "../layout.c"
#undef main
#include "hours/standing.h"

static uint8_t choice_at(uint8_t row)
{
    for (uint8_t i=0;i<U.choices;++i)
        if (U.row[i]==row) return i;
    assert(!"Missing Council choice");
    return 0;
}

static void help_is(uint8_t row,uint8_t topic,const char *label)
{
    uint8_t i=choice_at(row);
    assert(U.opcode[i]==PG_MANUAL && U.param[i]==topic);
    if (strcmp(U.line[row],label))
        fprintf(stderr,"%s row %u tab %u | expected %s | saw %s\n",
                page_names[U.page],row,U.tab,label,U.line[row]);
    assert(!strcmp(U.line[row],label));
}

static void visit(uint8_t op,uint8_t ref)
{
    uint8_t page=U.page,tab=U.tab,cursor=find_choice(op,ref);
    Realm before=R;
    U.cursor=cursor;
    press(UI_A);
    assert(U.page==op && U.ref==ref);
    press(UI_B);
    assert(U.page==page && U.tab==tab && !U.leaf && U.cursor==cursor);
    assert(!memcmp(&before,&R,sizeof R));
}

static void inspect_council(void)
{
    uint8_t page=U.page, cursor=U.cursor;
    unsigned clipped=dropped[page], clipped_quote=dropped[PG_CONFIRM];
    inspect();
    assert(U.leaves==1u && U.choices<=12u);
    for (uint8_t i=0;i<U.choices;++i) {
        assert((U.opcode[i]==PG_MANUAL)==!strncmp(U.line[U.row[i]],"[i] ",4));
        assert(measure(U.line[U.row[i]])<=138u);
    }
    visit_options();
    assert(dropped[page]==clipped && dropped[PG_CONFIRM]==clipped_quote);
    U.cursor=cursor;
}

static void check_votes(void)
{
    opening(0x51a7u);
    at(CITY);
    for (uint8_t w=0;w<3u;++w) {
        R.site[DISTRICT+w].owned=1;
        R.votes[w]=4;
        R.site[DISTRICT+w].known.sway=4;
    }
    R.site[DISTRICT].known.sway=1;
    R.site[DISTRICT+1u].fault=STRIKE;
    R.votes[2]=2;
    R.leverage=99;
    R.heat=255;
    R.maturity[0]=1;
    R.claim[0]=30;
    R.maturity[1]=4;
    R.claim[1]=34;
    R.site[DISTRICT].officer=1;
    R.officer[0].hired=1;
    HRS.leader[0].identity=0;

    open_card(PG_COUNCIL,0);
    page_build();
    U.cursor=find_choice(PG_VOTES,0);
    press(UI_A);
    assert(U.page==PG_VOTES && U.tabs==3 && U.choices==12u);
    assert(!strcmp(U.line[2],"Live city register"));
    help_is(5,HI_SUPPORT,"[i] Support 4/5  Vote held");
    help_is(8,HI_SUPPORT,"[i] Support 4/5  Arrears");
    help_is(11,HI_SUPPORT,"[i] Support 2/5  Needs 3");
    help_is(14,HI_LEASE,"[i] Lease available");
    for (uint8_t w=0;w<WARDS;++w) {
        visit(PG_SHEET,SHEET_WARD+w);
        visit(PG_WARD,w);
    }
    inspect_council();
    press(UI_RIGHT);
    assert(U.tab==1 && !U.cursor);
    help_is(5,HI_POST,"[i] Steward Inez Shaw");
    help_is(15,HI_LEVERAGE,"[i] Leverage 99");
    help_is(16,HI_HEAT,"[i] Heat 255");
    char label[40];
    snprintf(label,sizeof label,"[i] Guard %u",hours_ward_guard(0));
    help_is(4,HI_VOTE_GUARD,label);
    inspect_council();
    press(UI_RIGHT);
    assert(U.tab==2 && !U.cursor);
    help_is(5,HI_LOANS,"[i] Due $30 in 1 shift");
    help_is(7,HI_LOANS,"[i] Due $34 in 4 shifts");
    help_is(9,HI_LOANS,"[i] No advance due");
    visit(PG_NOTEBOOK,1);
    find_choice(PG_LETTERS,0);
    find_choice(OP_TOWN,0);
    inspect_council();
    press(UI_B);
    assert(U.page==PG_COUNCIL && U.opcode[U.cursor]==PG_VOTES);

    at(RELAY);
    open_card(PG_VOTES,0);
    page_build();
    assert(!strcmp(U.line[2],"Last filed ward reports"));
    help_is(5,HI_SUPPORT,"[i] Support 1/5  Needs 3");
    help_is(8,HI_SUPPORT,"[i] Support 4/5  Vote held");
    for (uint8_t i=0;i<U.choices;++i) assert(U.opcode[i]!=PG_WARD);
    inspect_council();
    press(UI_RIGHT);
    help_is(4,HI_VOTE_GUARD,"[i] Check guard in town");
    help_is(5,HI_POST,"[i] Steward Vacant");
    inspect_council();
    open_card(PG_COUNCIL,0);
    page_build();
    help_is(9,HI_VOTES,"[i] Filed votes 2  Need 3");
    assert(U.opcode[0]==OP_TOWN);
    inspect_council();
}

static void open_election(void)
{
    open_card(PG_COUNCIL,0);
    page_build();
    assert(U.tabs==2 && U.opcode[0]==OP_REVIEW+ACT_STAND && U.param[0]==0u);
}

static void check_election(void)
{
    opening(0x51a7u);
    at(CITY);
    R.turn=37;
    R.site[HOME_PIT].owned=R.site[1].owned=1;
    R.site[2].owned=0;
    R.site[HOME_PIT].known.fault=DRY;
    R.site[1].known.fault=STRIKE;
    R.site[HOME_PIT].fault=R.site[1].fault=CLEAR;
    for (uint8_t w=0;w<3u;++w) {
        R.site[DISTRICT+w].owned=1;
        R.site[DISTRICT+w].known.fault=RAID;
        R.votes[w]=5;
    }
    R.inventory[SEAL]=1;
    R.cash=1;
    uint8_t surety=campaign_surety();
    assert(surety==2u*campaign_surety_rate());
    open_election();
    help_is(8,HI_TITLES,"[i] Mine leases 2  Need 2");
    help_is(9,HI_VOTES,"[i] Live votes 3  Need 3");
    help_is(10,HI_GOOD_BASE+SEAL,"[i] " WARE_SEAL " held 1  Need 1");
    char label[40];
    snprintf(label,sizeof label,"[i] Surety by post $%u",surety);
    help_is(11,HI_SURETY,label);
    help_is(12,HI_CASH,"[i] House cash $1  Short");
    help_is(13,HI_TIME,"[i] Time to sign 1/4 shift");
    help_is(14,HI_CRISIS,"[i] Signing wakes the Sleeper");
    inspect_council();

    press(UI_RIGHT);
    assert(U.tab==1 && !U.cursor);
    help_is(8,HI_POST,"[i] City regent Vacant");
    find_choice(PG_POST,CITY_COUNCIL);
    find_choice(PG_LOANS,0);
    find_choice(PG_LAB,0);
    find_choice(PG_PATHS,0);
    find_choice(PG_FINANCE,0);
    find_choice(OP_TOWN,0);
    inspect_council();
    press(UI_LEFT);
    assert(!U.tab && !U.cursor);

    Realm before=R;
    press(UI_A);
    assert(U.page==PG_CONFIRM && U.code==ACT_STAND && !U.arg);
    snprintf(label,sizeof label,"Bond $%u.",surety);
    assert(!strncmp(U.line[8],label,strlen(label)) && strstr(U.line[17],"1/4"));
    press(UI_A);
    assert(U.page==PG_BAD && U.ref==SHORT_CASH && !memcmp(&before,&R,sizeof R));
    press(UI_B);
    assert(U.page==PG_COUNCIL && !U.cursor);

    R.cash=500;
    HRS.quarter=3;
    R.crisis=R.clock=U.wake=1;
    open_election();
    help_is(14,HI_CRISIS,"[i] Signing ends last shift");
    press(UI_A);
    assert(U.page==PG_CONFIRM && strstr(U.line[17],"Last shift!"));
    press(UI_B);
    assert(U.page==PG_COUNCIL && HRS.quarter==3u && R.clock==1u && !R.ending);

    HRS.quarter=0;
    R.crisis=R.clock=U.wake=0;
    open_election();
    press(UI_A);
    press(UI_A);
    assert(U.page==PG_WOKE && R.victory && R.crisis && R.clock==28u);
    assert(R.cash==500u-surety && R.act_cost==surety && R.inventory[SEAL]==1u &&
           R.turn==37u && HRS.quarter==1u);
    open_card(PG_COUNCIL,0);
    page_build();
    find_choice(OP_ATLAS,PEAK);
    help_is(14,HI_CRISIS,"[i] Crisis time left 28 shifts");
    inspect_council();
}

static void check_width_limits(void)
{
    opening(0x51a7u);
    established(3);
    at(CITY);
    R.cash=65535u;
    R.victory=0;
    R.clock=255;
    R.inventory[SEAL]=99;
    R.leverage=99;
    R.heat=255;
    R.city_data[0]=2;
    R.site[DISTRICT].owned=1;
    R.site[DISTRICT].fault=CLEAR;
    R.site[DISTRICT].officer=R.regent=1;
    R.site[DISTRICT+1u].fault=RAID;
    R.votes[0]=5;
    R.officer[0].hired=1;
    for (uint8_t id=0;id<HOURS_CANDIDATES;++id) {
        HRS.leader[0].identity=id;
        open_card(PG_COUNCIL,0);
        U.tab=1;
        page_build();
        inspect_council();
        open_card(PG_VOTES,0);
        U.tab=1;
        page_build();
        inspect_council();
    }
    open_card(PG_COUNCIL,0);
    page_build();
    inspect_council();
    open_card(PG_VOTES,0);
    page_build();
    inspect_council();
}

int main(void)
{
    check_votes();
    check_election();
    check_width_limits();
    printf("%u cards, %u measured rows, %u help returns, %u cancelled reviews, %u layout failures\n",
           cards,rows,help_returns,quote_returns,failures);
    printf("Widest Council row %u px | %s\n",widest[PG_COUNCIL],plain(wide_line[PG_COUNCIL]));
    printf("Widest votes row %u px | %s\n",widest[PG_VOTES],plain(wide_line[PG_VOTES]));
    return failures!=0;
}
