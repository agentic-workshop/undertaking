/* Exercise the production card compositor and controller with a fixed deed. */
#define main flow_layout_main
#include "../layout.c"
#undef main
#include "hours/standing.h"

static uint8_t finance_choice(uint8_t op,uint8_t arg)
{
    for (uint8_t i=0;i<U.choices;++i)
        if (U.opcode[i]==op && U.param[i]==arg) return i;
    return NONE;
}

static void choose(uint8_t op,uint8_t arg)
{
    uint8_t target=finance_choice(op,arg);
    assert(target!=NONE);
    while (U.cursor!=target) press(U.cursor<target ? UI_DOWN : UI_UP);
    press(UI_A);
}

static void open_finance(uint8_t page,uint8_t ref)
{
    open_card(page,ref);
    page_build();
}

static void finance_reading(void)
{
    unsigned old=dropped[U.page];
    inspect();
    assert(dropped[U.page]==old && U.choices<=12u);
    uint8_t cursor=U.cursor;
    for (uint8_t i=0;i<U.choices;++i) {
        uint8_t y=U.row[i];
        assert((U.opcode[i]==PG_MANUAL)==!strncmp(U.line[y],"[i] ",4));
        if (U.opcode[i]!=PG_MANUAL) continue;
        Realm before=R;
        U.cursor=i;
        Album source=U;
        press(UI_A);
        assert(U.page==PG_MANUAL && U.ref==source.param[i] && U.line[1][0]);
        press(UI_B);
        assert(U.page==source.page && U.ref==source.ref && U.tab==source.tab &&
               U.leaf==source.leaf && U.cursor==i && U.code==source.code && U.arg==source.arg);
        assert(!strcmp(U.line[y],source.line[y]) && !memcmp(&R,&before,sizeof R));
        ++help_returns;
    }
    U.cursor=cursor;
}

static void finance_quote(uint8_t code,uint8_t arg,const char *duration)
{
    Realm before=R;
    uint8_t page=U.page, ref=U.ref, tab=U.tab;
    uint8_t action=finance_choice(OP_REVIEW+code,arg);
    choose(OP_REVIEW+code,arg);
    assert(U.page==PG_CONFIRM && U.code==code && U.arg==arg && U.opcode[0]==OP_ACCEPT);
    assert(strstr(U.line[code==ACT_SETTLE ? 14 : 17],duration));
    finance_reading();
    press(UI_B);
    assert(U.page==page && U.ref==ref && U.tab==tab && U.cursor==action);
    assert(!memcmp(&R,&before,sizeof R));
    ++quote_returns;
    press(UI_A);
    assert(U.page==PG_CONFIRM && U.code==code && U.arg==arg);
}

static void check_credit(void)
{
    static const uint8_t page[]={PG_BANK,PG_CLUB,PG_PATRON};
    static const uint8_t advance[]={48,90,70}, due[]={56,126,84}, term[]={16,19,12};
    for (uint8_t i=0;i<3u;++i) {
        opening(0x51a7u);
        at(CITY);
        R.cash=120;
        R.creditor=R.debt=R.deadline=R.heat=0;
        HRS.quarter=0;
        open_finance(page[i],0);
        finance_reading();
        finance_quote(ACT_CREDIT,i+1u,"1/4");
        char terms[36];
        snprintf(terms,sizeof terms,"Receive $%u. Repay $%u.",advance[i],due[i]);
        assert(!strcmp(U.line[7],terms));
        choose(OP_ACCEPT,0);
        assert(U.page==PG_NEWS && HRS.quarter==1u && R.cash==120u+advance[i]);
        assert(R.creditor==i+1u && R.debt==due[i] && R.deadline==term[i] && R.heat==(i==1u ? 2u : 0));
        press(UI_B);
        open_finance(PG_LOANS,0);
        finance_quote(ACT_SETTLE,0,"1/4");
        choose(OP_ACCEPT,0);
        assert(U.page==PG_NEWS && HRS.quarter==2u && R.cash==120u+advance[i]-due[i] && !R.debt);
    }
}

static void check_notes(void)
{
    opening(0x51a7u);
    at(CITY);
    R.cash=120;
    R.leverage=1;
    R.loan_terms=0;
    HRS.quarter=0;
    open_finance(PG_LOANS,0);
    press(UI_RIGHT);
    assert(U.tab==1u && !U.leaf);
    finance_reading();
    choose(PG_NOTEBOOK,2);
    assert(U.page==PG_NOTEBOOK && U.ref==2u);
    uint8_t first=34u+R.dynasty[2];
    finance_quote(ACT_LEND,2,"1/4");
    assert(!strcmp(U.line[9],"First note at family rates."));
    choose(OP_ACCEPT,0);
    assert(U.page==PG_NEWS && R.cash==94u && R.claim[2]==first && R.maturity[2]==4u);
    press(UI_B);
    finance_reading();
    press(UI_B);
    assert(U.page==PG_LOANS && U.tab==1u && U.param[U.cursor]==2u);
    finance_reading();

    R.loan_terms=1u<<2;
    R.maturity[2]=R.claim[2]=0;
    for (uint8_t pit=0;pit<PITS;++pit) R.site[pit].known.units=0;
    R.site[DISTRICT+2u].known.units=0;
    HRS.science[HX_BANKING]=3;
    choose(PG_NOTEBOOK,2);
    finance_quote(ACT_LEND,2,"1/4");
    assert(!strcmp(U.line[7],"Advance $26. Collect $22."));
    assert(!strcmp(U.line[9],"No filed output. Net loss $4."));
    press(UI_B);

    R.site[HOME_PIT].known.units=4;
    R.site[HOME_PIT].known.fault=CLEAR;
    page_build();
    finance_quote(ACT_LEND,2,"1/4");
    assert(!strcmp(U.line[9],"Filed output backs the return."));
    assert(!strcmp(U.line[11],"Banking adds $3 to return."));
    assert(finance_choice(PG_MANUAL,HI_TECH_BASE+HX_BANKING)!=NONE);
    choose(OP_ACCEPT,0);
    assert(R.claim[2]==first+3u && R.maturity[2]==4u);
    R.site[HOME_PIT].known.units=0;
    press(UI_B);
    assert(U.page==PG_NOTEBOOK && finance_choice(OP_REVIEW+ACT_LEND,2)==NONE);
    char filed[32];
    snprintf(filed,sizeof filed,"[i] Filed return $%u",first+3u);
    assert(!strcmp(U.line[8],filed));
    finance_reading();
}

static void check_commission(void)
{
    opening(0x51a7u);
    at(CITY);
    R.cash=120;
    R.loan_terms=R.leverage=R.debt=R.creditor=R.hearing=R.fine=0;
    R.deal=2;
    HRS.quarter=1;
    uint8_t good=GLASS+R.deal;
    R.inventory[good]=0;
    open_finance(PG_FINANCE,0);
    finance_reading();
    choose(PG_DEMAND,0);
    finance_reading();
    finance_quote(ACT_CONTRACT,0,"1 shift");
    Realm before=R;
    choose(OP_ACCEPT,0);
    assert(U.page==PG_BAD && U.ref==NEED_GOODS && !memcmp(&R,&before,sizeof R));
    finance_reading();
    press(UI_B);
    assert(U.page==PG_DEMAND && U.opcode[U.cursor]==OP_REVIEW+ACT_CONTRACT);

    R.inventory[good]=1;
    uint8_t stamp=hours_commission_stamp(), payment=hours_commission_quote();
    uint16_t day=R.turn;
    page_build();
    finance_quote(ACT_CONTRACT,0,"1 shift");
    char receipt[20];
    snprintf(receipt,sizeof receipt,"Receive $%u.",payment);
    assert(!strcmp(U.line[8],receipt));
    choose(OP_ACCEPT,0);
    assert(U.page==PG_NEWS && R.turn==day+1u && HRS.quarter==1u);
    assert(R.act_value==payment && R.leverage==1u && R.loan_terms&stamp && !R.inventory[good]);
    press(UI_B);
    R.deal=good-GLASS;
    page_build();
    assert(finance_choice(OP_REVIEW+ACT_CONTRACT,0)==NONE && finance_choice(OP_ACTION+ACT_CONTRACT,0)==NONE);
    finance_reading();
}

static void check_hearing(void)
{
    opening(0x51a7u);
    at(CITY);
    R.cash=100;
    R.turn=5;
    R.creditor=R.debt=R.fine=R.hearing=0;
    R.heat=4;
    R.strikes=1;
    R.leverage=3;
    HRS.quarter=1;
    open_finance(PG_CLUB,0);
    finance_quote(ACT_TRADE,0,"1 shift");
    assert(!strcmp(U.line[8],"A hearing follows in 4 shifts."));
    choose(OP_ACCEPT,0);
    assert(U.page==PG_NEWS && R.turn==6u && HRS.quarter==1u && R.act_value==34u);
    assert(R.heat==8u && R.hearing==4u && R.strikes==2u);
    press(UI_B);
    open_finance(PG_LOANS,0);
    finance_quote(ACT_QUASH,0,"1/4");
    assert(!strcmp(U.line[8],"Spend 2 leverage."));
    choose(OP_ACCEPT,0);
    assert(U.page==PG_NEWS && HRS.quarter==2u && R.leverage==1u && !R.hearing);
}

static void check_recovery_and_limits(void)
{
    opening(0x51a7u);
    established(3);
    at(CITY);
    R.hearing=1;
    R.fine=255;
    R.heat=255;
    for (uint8_t i=0;i<WARDS;++i) R.maturity[i]=R.claim[i]=255;
    open_finance(PG_LOANS,0);
    finance_reading();
    assert(U.tabs==2u && U.choices==12u);
    press(UI_RIGHT);
    assert(U.tab==1u && U.choices==12u);
    finance_reading();
    at(RELAY);
    page_build();
    assert(finance_choice(OP_TOWN,0)!=NONE);
    finance_reading();

    at(HOME_PIT);
    open_finance(PG_BAD,NO_DRILL);
    finance_reading();
    choose(PG_PLANS,HOME_PIT);
    assert(U.page==PG_PLANS && U.ref==HOME_PIT);
    open_finance(PG_BAD,NEED_TECH);
    finance_reading();
    choose(PG_SCIENCE,0);
    assert(U.page==PG_SCIENCE);
    open_finance(PG_BAD,SHORT_CASH);
    assert(!strcmp(U.line[13],"Find work   $6 a shift"));
    at(CITY);
    page_build();
    assert(!strcmp(U.line[13],"Find work   $9 a shift"));
}

int main(void)
{
    check_credit();
    check_notes();
    check_commission();
    check_hearing();
    check_recovery_and_limits();
    printf("%u cards, %u rows, %u help returns, %u cancelled quotes, %u layout failures\n",
           cards,rows,help_returns,quote_returns,failures);
    for (uint8_t i=0;i<PG_TOTAL;++i) if (widest[i])
        printf("%s %u px | %s\n",page_names[i],widest[i],wide_line[i]);
    return failures!=0;
}
