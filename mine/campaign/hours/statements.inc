#include "hours/glossary.h"
#include "hours/fuel.h"
#include "hours/risk.h"

static void statement_number(uint8_t y,uint8_t topic,const char *label,uint16_t n)
{
    option(y,PG_MANUAL,topic,label);
    num(y,n);
}

static void statement_money(uint8_t y,uint8_t topic,const char *label,uint16_t n)
{
    option(y,PG_MANUAL,topic,label);
    money(y,n);
}

static void statement_stock(uint8_t y,uint8_t topic,const char *label,uint8_t n,uint8_t good)
{
    statement_number(y,topic,label,n);
    add(y," ");
    add(y,wares[good]);
}

static void statement_bunker(uint8_t y,uint8_t id)
{
    option(y,PG_SUPPLY,id,"Coal bunker    "); num(y,HRS.crew[id].bunker);
    add(y,"/"); num(y,HH_BUNKER_MAX);
}

static void statement_heading(uint8_t id,const Holding *h)
{
    const Ledger *file=&h->known;
    if (h->officer && file->fault && file->fault!=DRY && file->strength>=5u)
        review(2,ACT_ASSIGN,HOURS_ASSIGN(id,0),"Recall steward at risk");
    statement_number(3,HI_STATEMENT,"[i] Filed shift ",file->tick);
    uint16_t age=(uint16_t)(R.turn-file->tick);
    statement_number(4,HI_MAIL,"[i] Report age ",age);
    add(4,age==1u ? " shift" : " shifts");
    uint8_t topic=file->fault==DRY ? HI_REPAIR : file->fault ? HI_BILL : HI_STATEMENT;
    option(5,PG_MANUAL,topic,"[i] Filed state ");
    add(5,faults[file->fault]);
    if (file->fault==DRY) {
        hint(6,"Inspect rigs at the mine.");
        return;
    }
    if (file->fault) statement_number(6,HI_HAZARD,"[i] Severity ",file->strength);
    uint8_t hazard=hours_hazard(id,1);
    if (hazard!=NONE) {
        char cause[9];
        hours_hazard_name(id,1,cause);
        option(7,PG_MANUAL,HI_DARK+hazard,"[i] Filed cause ");
        add(7,cause);
    }
    if (id<PITS && file->fault==STRIKE) hint(8,"Settle wages at the pit.");
}

static void statement_accounts(uint8_t id,const Ledger *file)
{
    uint8_t y=9;
    if (id<PITS) {
        statement_money(y++,HI_TILL,"[i] Mine till ",file->till);
        statement_number(y++,HI_ORE,"[i] Ore under drills ",file->stock);
        statement_number(y++,HI_OUTPUT,"[i] Filed ore sold ",file->units);
    } else {
        statement_money(y++,HI_SALES,"[i] Total income ",file->till);
        statement_money(y++,HI_EXPENSES,"[i] Total costs ",file->stock);
        if (id>=DISTRICT)
            statement_stock(y++,HI_OUTPUT,"[i] Made ",file->units,GLASS+id-DISTRICT);
    }
    /* A truck can post after the bell has already recorded payroll. */
    statement_money(y++,HI_SALES,id<PITS ? "[i] Reported sales " : "[i] Reported income ",file->gross);
    statement_money(y++,HI_EXPENSES,"[i] Reported costs ",file->cost);
    if (file->gross>=file->cost)
        statement_money(y,HI_PROFITS,"[i] Net gain ",file->gross-file->cost);
    else statement_money(y,HI_PROFITS,"[i] Net loss ",file->cost-file->gross);
    if (id<PITS && U.choices<sizeof U.row) statement_bunker(16,id);
}

static void statement_steward(uint8_t id,const Holding *h)
{
    option(9,PG_MANUAL,HI_POST,"[i] Filed steward ");
    add(9,person(h->known.officer));
    option(10,PG_MANUAL,HI_ASSIGN,"[i] Assigned ");
    add(10,person(h->officer));
    if (id<PITS) option(11,PG_ORDERS,id,"Read work order");
    else if (id>=DISTRICT) {
        statement_number(11,HI_SUPPORT,"[i] Filed support ",h->known.sway);
        option(12,PG_MANUAL,HI_PRODUCTION,h->autonomous ? "[i] Batch order On" : "[i] Batch order Off");
    }
    option(13,PG_POST,id,"Appoint a steward");
    uint8_t p=id<DISTRICT ? id : CITY;
    if (p!=R.where || R.travelling) option(14,OP_ATLAS,p,"Find on map");
    else if (p==CITY) option(14,PG_WARD,id-DISTRICT,"Visit the ward");
    else option(14,OP_HERE,0,"Visit in person");
    if (id<PITS) {
        if (U.choices+1u<sizeof U.row) option(15,PG_RISK,id,"Forecast and patrols");
        statement_bunker(16,id);
    }
}

static void statement_mail(uint8_t id,const Holding *h)
{
    gold(3,"House record");
    statement_number(4,HI_TIME,"[i] Current shift ",R.turn);
    if (h->due) {
        statement_number(5,HI_MAIL,"[i] Next mail in ",h->due);
        add(5,h->due==1u ? " shift" : " shifts");
    } else option(5,PG_MANUAL,HI_MAIL,"[i] No mail in transit");
    if (!U.tab && h->product<GOODS) {
        if (h->known.cargo)
            statement_stock(7,HI_CARGO,"[i] Cargo received ",h->known.cargo,h->product);
        if (id<PITS)
            statement_stock(8,HI_STOCK,"[i] Warehouse now ",R.inventory[h->product],h->product);
    }
    option(10,PG_SHEET,SHEET_SITE+id,"Open holding sheet");
    if (U.tab) {
        option(11,PG_SHIFT,0,"Run the works");
        option(12,PG_LETTERS,0,"Dispatches");
    } else if (id==HOME_PIT) option(11,PG_NOTE,0,"Opening agreement");
    option(14,PG_PRIMER,PR_REPORT,"How reports travel");
    option(id<PITS ? 15u : 16u,PG_TITLES,0,"All holdings");
    if (id<PITS) statement_bunker(16,id);
}

static void report(void)
{
    uint8_t id=U.ref;
    const Holding *h=&R.site[id];
    headline(1,site(id));
    if (U.leaf) {
        statement_mail(id,h);
        return;
    }
    statement_heading(id,h);
    if (U.tab) statement_steward(id,h);
    else statement_accounts(id,&h->known);
}
