#include "type.h"
#include "menu/cash.h"
#include "regional.h"
#include "relics.h"
#include "articles.h"
#include "socket.h"

/* These terms may no longer be available after the closing shift. */
uint16_t hours_closing_detail(uint8_t code,uint8_t arg) MINE_BANKED
{
    switch (code) {
    case ACT_WITHDRAW: return pit_transfer(arg&PIT_ALL);
    case ACT_CONTRACT: return GLASS+R.deal;
    case ACT_MAKE: return arg<WARDS ? (R.inventory[GLASS+arg]==98u ? 1u : socket_output(arg)) : 0;
    default: return 0;
    }
}

/* Travel and ordinary running of the clock retain their own endings.
 * Exchange lots have their own receipt and never enter this controller. */
uint8_t hours_closing_order(uint8_t code) MINE_BANKED
{
    switch (code) {
    case ACT_WAIT: case ACT_TRAVEL: case ACT_WORK:
    case ACT_RITE: case ACT_ADVANCE: case ACT_FLEE: case ACT_SUMMIT:
    case ACT_BUY_GOOD: case ACT_SELL_GOOD:
        return 0;
    default: return 1;
    }
}

static const char *transaction(uint8_t code,uint8_t arg)
{
    switch (code) {
    case ACT_SURVEY: return "Survey agreement";
    case ACT_EXPLORE: return "Survey commission";
    case ACT_BUY: return "Property lease";
    case ACT_REPAIR: return "Service restored";
    case ACT_UPGRADE: return "Works improved";
    case ACT_ASSIGN: return (arg&15u) ? "Steward appointed" : "Steward recalled";
    case ACT_WITHDRAW: return "Mine paid the House";
    case ACT_DEPOSIT: return "Money sent to the pit";
    case ACT_LOCAL_BUILD: return "Mine construction";
    case ACT_RETIRE: return "Founding note paid";
    case ACT_MAKE: return "Batch completed";
    case ACT_AUTOMATE: return "Workshop instructions";
    case ACT_CANVASS: return "Ward canvass";
    case ACT_LEND: return "Family note filed";
    case ACT_CREDIT: return "City advance received";
    case ACT_SETTLE: return "City note paid";
    case ACT_PACT: return "Chapel pact";
    case ACT_MERCY: return "Favour called in";
    case ACT_CONTRACT: return "Club commission";
    case ACT_GUARD: return "Patrol posted";
    case ACT_TRADE: return "Bonded goods sold";
    case ACT_QUASH: return "Hearing dismissed";
    case ACT_FIT: return "Workshop fitting";
    case ACT_BLOCK: return "Block purchased";
    case ACT_IMPROVE: return "Ward service funded";
    case ACT_CONNECT: return "Rail line commissioned";
    case ACT_LIFT_LINE: return "Rail line lifted";
    case ACT_CHARTER: return "Station charter";
    case ACT_SERVICE: return "Station instructions";
    case ACT_INVOICE: return "Rail invoice paid";
    case ACT_SPONSOR: return "Rail sponsorship";
    case ACT_HIRE: case ACT_RECRUIT: return "Retainer signed";
    case ACT_RANK: return "Officer promoted";
    case ACT_OFFICE:
        if (arg>=HOURS_ARTICLE_ORDER) return "House article ratified";
        return arg&15u ? "House office assigned" : "House office vacated";
    case ACT_STAND: return "Elected Lord Provost";
    case ACT_FAVOUR: return "Audience granted";
    case ACT_PLAN: return "Pit instructions";
    case ACT_CREW: return "Crew order";
    case ACT_FUEL: return "Coal delivered";
    case ACT_CASE: return "Case decision filed";
    case ACT_CURATE: return arg&8u ? "Sentence upheld" : "Sentence commuted";
    case ACT_TRAIN: return "Training ordered";
    case ACT_SECURE: return "Protective works";
    case ACT_RESEARCH: return "Patent purchased";
    case ACT_BUREAU: return "Equipment installed";
    case ACT_PLEDGE: return "Standing coal bid";
    case ACT_RELIEVE: return "Paid bills and sent $24";
    case ACT_RELIC: return "Heirloom used";
    case ACT_PORT: return "Consignment shipped";
    case ACT_RETIRE_STAFF: return "Officer retired";
    default: return "Order recorded";
    }
}

static void goods(uint8_t y,const char *label,uint8_t quantity,uint8_t ware)
{
    if (ware>=GOODS || !quantity) return;
    caption(y,label,quantity);
    add(y," ");
    add(y,wares[ware]);
}

static void terms(uint8_t code,uint8_t arg)
{
    switch (code) {
    case ACT_LEND:
        row(9,"Note receivable   "); money(9,R.claim[arg]); break;
    case ACT_CREDIT:
        row(9,"Debt at the bell   "); money(9,R.debt); break;
    case ACT_FAVOUR:
        caption(9,"Standing gained   ",R.act_value);
        goods(10,"Gave   ",1,R.act_good);
        break;
    case ACT_IMPROVE: case ACT_FIT:
        goods(9,"Used   ",1,R.act_good); break;
    case ACT_PACT: goods(9,"Gave   ",1,TONIC); break;
    case ACT_MAKE: goods(9,"Made   ",(uint8_t)U.draft,R.act_good); break;
    case ACT_CASE: goods(9,"Gave   ",R.act_value,R.act_good); break;
    case ACT_CONTRACT: goods(9,"Shipped   ",1,(uint8_t)U.draft); break;
    case ACT_INVOICE: case ACT_SPONSOR:
        goods(9,"Shipped   ",1,R.act_good); break;
    case ACT_PORT: goods(9,"Shipped   ",HOURS_PORT_LOT,R.act_good); break;
    case ACT_FUEL: caption(9,"Sacks delivered   ",R.act_value); break;
    case ACT_SURVEY: case ACT_EXPLORE:
        if (R.act_good<GOODS) {
            row(9,"Sample received   "); add(9,wares[R.act_good]);
        }
        break;
    case ACT_CURATE: case ACT_RELIC:
        goods(9,"Received   ",R.act_value,R.act_good); break;
    }
}

static uint16_t credit(uint8_t code,uint8_t arg)
{
    switch (code) {
    case ACT_WITHDRAW: return U.draft;
    case ACT_RELIC: {
        HoursRelicTerms relic;
        hours_relic_quote(arg,&relic);
        return relic.kind==HR_CASH ? R.act_value : 0;
    }
    case ACT_SURVEY: case ACT_EXPLORE: case ACT_MAKE: case ACT_CREDIT:
    case ACT_CONTRACT: case ACT_TRADE: case ACT_LIFT_LINE: case ACT_INVOICE:
    case ACT_SPONSOR: case ACT_PORT: return R.act_value;
    default: return 0;
    }
}

void hours_closing_receipt(void) MINE_BANKED
{
    uint8_t code=U.ref,arg=U.arg;
    uint8_t paid=code==ACT_INVOICE || code==ACT_SPONSOR ? 0 : R.act_cost;
    uint16_t purse=U.open_cash-paid, received=credit(code,arg);
    art(I_PAPER,5,"THE LAST SIGNATURE");
    row(6,transaction(code,arg));
    if (paid) { row(7,"Paid   "); money(7,paid); }
    else if (!received) row(7,"No cash paid.");
    if (received) { row(8,"Received   "); money(8,received); }
    terms(code,arg);
    row(12,"Before order   "); money(12,U.open_cash);
    row(13,"At signature   "); money(13,campaign_total(purse,received));
    gold(14,"At last bell   "); money(14,R.cash);
    footer("A / B   Read the ending");
}
