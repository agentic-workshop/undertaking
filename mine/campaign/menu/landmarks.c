#include "type.h"
#include "menu/layout.h"
#include "menu/landmarks.h"
#include "hours/cases.h"
#include "streets.h"
#include "hours/glossary.h"

/* The Well uses the actual Casebook progress. A verdict of either kind
 * closes a case. Archive flags and the sleeper are deliberately private. */
static const char *const patrons[]={"Bell","Stag","Moth"};
static const char *const purpose[]={
    "Who owes the dead?",
    "Who owns the old roads?",
    "Can a body belong to two?"
};

static uint8_t settled(uint8_t line)
{
    uint8_t n=0;
    for (uint8_t i=0;i<CASE_PER_CYCLE;++i)
        if (HRS.cases[line*CASE_PER_CYCLE+i]>=CASE_CLOSED) ++n;
    return n;
}

/* Return first to testimony in progress, then to a rumour that the
 * House can pursue at its present location, then to the next open file. */
static uint8_t next_file(uint8_t line)
{
    uint8_t first=NONE,local=NONE,active=NONE;
    for (uint8_t i=0;i<CASE_PER_CYCLE;++i) {
        uint8_t id=line*CASE_PER_CYCLE+i;
        uint8_t step=HRS.cases[id];
        if (step>=CASE_CLOSED) continue;
        if (first==NONE) first=id;
        if (step && active==NONE) active=id;
        if (hours_case_check(HOURS_CASE_ARG(id,step))==OKAY ||
            (step==CASE_FIRST_VERDICT && hours_case_check(HOURS_CASE_ARG(id,step+1u))==OKAY)) {
            if (step) return id;
            if (local==NONE) local=id;
        }
    }
    return active!=NONE ? active : local!=NONE ? local : first;
}

static void keeper(void)
{
    art(I_WELL,10,"Saint's Well");
    gold(11,"Choose an investigation");
    for (uint8_t i=0;i<3u;++i) {
        uint8_t y=12u+i;
        option(y,PG_WELL,i+1u,patrons[i]);
        add(y,"    "); num(y,settled(i)); add(y,"/6 solved");
    }
}

/* The keeper names the lead. The file still owns evidence, expense,
 * prerequisites and each decision, including the choice of verdict. */
static void lead(uint8_t line)
{
    uint8_t id=next_file(line);
    art(I_BELL+line,10,powers[line]);
    gold(11,purpose[line]);
    if (id==NONE) option(12,PG_TREASURY,line+1u,"View six heirlooms");
    else {
        char title[CASE_TEXT_BYTES];
        hours_case_text(id,CASE_TITLE,0,0,title);
        option(12,PG_CASE,id,title);
    }
    option(13,PG_CASES,line+1u,"All six cases");
    option(14,PG_WELL,line+4u,"Ask the keeper");
}

static void testimony(uint8_t line)
{
    headline(0,patrons[line]);
    gold(2,purpose[line]);
    if (!line) {
        row(4,"The Bell calls the dead to");
        row(5,"collect debts. Compare names");
        row(6,"on pay lists with the people");
        row(7,"who came home from work.");
    } else if (line==1u) {
        row(4,"The Stag wants its old paths");
        row(5,"back. Follow the herds. Look");
        row(6,"for a gate where a deed says");
        row(7,"there should be a fence.");
    } else {
        row(4,"The Moth Queen offers a way");
        row(5,"to bring someone back. Find");
        row(6,"out whose body the returning");
        row(7,"soul would have to borrow.");
    }
    row(9,"Open a case for the next");
    row(10,"place, cost and evidence.");
    row(11,"Your verdict changes who");
    row(12,"trusts you. Each closed case");
    row(13,"gives you an heirloom.");
    option(15,PG_MANUAL,HI_CASES,"[i] How cases work");
    option(16,PG_MANUAL,HI_FAVOUR,"[i] Reputation");
}

void menu_landmark(void) MINE_BANKED
{
    /* A remote map can show the public files. Only a visit confers
     * access to the keeper's advice. No flags are set by inspecting it. */
    if (R.where!=CITY || R.travelling || U.ref>6u) {
        headline(0,"Saint's Well");
        gold(2,"Visit E7 in Saint Orra");
        option(4,OP_TOWN,0,"Review journey to Orra");
    } else if (!U.ref) keeper();
    else if (U.ref<4u) lead(U.ref-1u);
    else testimony(U.ref-4u);
}
