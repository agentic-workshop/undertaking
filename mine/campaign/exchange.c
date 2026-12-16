#include "type.h"
#include "primer.h"
#include "streets.h"
#ifdef MINE_HOURS
#include "hours/clock.h"
#include "hours/market.h"
#endif

/* A quote opens in the same book slot. The Hours list uses A to enter.
 * The high bit marks a signed lot, zero units a refusal. */
enum { RECEIPT = 0x80u };

static void returned(uint8_t good,uint8_t buy)
{
    art(I_DOCK,5,"ORDER RETURNED");
    status_line(6);
    row(8,buy ? "Buy   " : "Sell   "); add(8,wares[good]);
    switch (U.result) {
    case NO_STOCK:
        gold(10,"The Exchange has none.");
        hint(12,"Check again next shift.");
        break;
    case NEED_GOODS:
        gold(10,"None left to sell.");
        hint(12,"Wait for a consignment.");
        break;
    case SHORT_CASH:
        gold(10,"The House is short.");
#ifdef MINE_HOURS
        hint(12,"Review quay work for cash.");
#else
        hint(12,"Work the quay for $9.");
#endif
        break;
    case FULL:
        if (buy) {
            gold(10,"Your shelf is full.");
            hint(12,"Use or sell some first.");
        } else if (R.supply[good]>=99u) {
            gold(10,"Their shelf is full.");
            hint(12,"Try a different good.");
        } else {
            gold(10,"No room in the purse.");
            hint(12,"Spend some cash first.");
        }
        break;
    default:
        gold(10,"Trade at Saint Orra.");
        break;
    }
    row(14,"For sale   "); num(14,R.supply[good]);
    add(14,"    Held   "); num(14,R.inventory[good]);
    footer("B  Back to the counter");
}

/* Retain the agreed price and immediate balances on an Hours receipt.
 * The live balances can also include settlements at the shift bell. */
static void ticket(void)
{
    uint8_t i=U.ref, n=U.mark&127u, signed_lot=U.mark&RECEIPT;
    uint8_t buy=U.code==ACT_BUY_GOOD;
    if (!n) { returned(i,buy); return; }
    uint8_t unit;
    uint16_t total;
#ifdef MINE_HOURS
    uint8_t last, held;
    uint16_t cash;
    if (signed_lot) {
        unit=U.has_bill;
        last=U.result;
        total=U.draft;
        held=U.arg;
        cash=U.open_cash;
    } else {
        HoursLot lot;
        hours_lot_quote(U.code,i,n,&lot);
        unit=lot.first;
        last=lot.last;
        total=lot.total;
        held=R.inventory[i];
        cash=R.cash;
    }
    uint8_t next=buy ? held+n : held-n;
    uint16_t after=buy ? cash-total : cash+total;
#else
#ifdef MINE_TRIAL
    uint8_t depth=!buy && TRIAL_ON(T_MARKET),last=0;
    if (depth) {
        uint8_t shelf=signed_lot ? R.supply[i]-n : R.supply[i];
        unit=(uint8_t)trial_sale_total(i,shelf,1);
        last=(uint8_t)trial_sale_total(i,shelf+n-1u,1);
        total=trial_sale_total(i,shelf,n);
    } else
#endif
    {
        unit=buy ? R.price[i] : campaign_offer(i);
        total=(uint16_t)unit*n;
    }
    uint8_t held=R.inventory[i], next=held;
    uint16_t cash=R.cash, after=cash;
    if (signed_lot) {
        held=buy ? next-n : next+n;
        cash=buy ? after+total : after-total;
    } else {
        next=buy ? held+n : held-n;
        after=buy ? cash-total : cash+total;
    }
#endif
    art(I_DOCK,5,signed_lot ? (buy ? "BOUGHT   " : "SOLD   ") :
                             (buy ? "BUY   " : "SELL   "));
    add(5,wares[i]);
#ifdef MINE_HOURS
    row(6,"First   "); money(6,unit);
    add(6,"   Last   "); money(6,last);
    if (signed_lot) hint(13,"Purse at signature.");
    else if (HRS.quarter+HOURS_LOT_QUARTERS>=HOURS_QUARTERS_PER_SHIFT)
        gold(13,R.crisis && R.clock<=1u ? "Signing ends the last shift." : "Signing rings the shift bell.");
    else { hint(13,"Time  1/4 shift   Used "); num(13,HRS.quarter); add(13,"/4"); }
#else
#ifdef MINE_TRIAL
    if (depth) {
        row(6,"First   "); money(6,unit);
        add(6,"   Last   "); money(6,last);
        if (i>=GLASS && street_privilege(ST_EXCHANGE)) {
            hint(13,"Bonus in base bid");
            if (R.heat>=6u) add(13,"   High Heat");
        } else if (R.heat>=6u) hint(13,"High Heat");
    } else
#endif
    {
        row(6,"Each   "); money(6,unit);
        if (!buy && i>=GLASS && street_privilege(ST_EXCHANGE)) add(6,"   Bonus $1 incl.");
        else if (!buy && R.heat>=6u) add(6,"   High Heat");
    }
#endif
    if (signed_lot) {
        gold(8,"Units traded    "); num(8,n);
#ifdef MINE_HOURS
        gold(14,"House now    "); money(14,R.cash);
        if (R.inventory[i]!=next) caption(15,"Held now    ",R.inventory[i]);
        if (R.cash!=after) {
            hint(16,R.cash>after ? "Bell change    +" : "Bell change    -");
            money(16,R.cash>after ? R.cash-after : after-R.cash);
        }
#else
        hint(14,"Entered in the ledger.");
#endif
        footer("B  Back to the counter");
    } else {
        gold(8,"Quantity    < "); num(8,n); add(8," >    of ");
        num(8,campaign_lot_limit(U.code,i));
        hint(14,"Left / Right     by 1");
        hint(15,"Up / Down     by 10");
        footer("A  Sign lot        B  Cancel");
    }
    gold(10,buy ? "House pays    " : "House earns    "); money(10,total);
    caption(11,"Held     ",held); add(11,"   >   "); num(11,next);
    row(12,"Cash    "); money(12,cash); add(12,"   >   "); money(12,after);
}

void page_exchange(void) MINE_BANKED
{
    uint8_t i=U.ref;
    if (U.mark) { ticket(); return; }
    art(I_DOCK,5,wares[i]);
    status_line(6);
    static const char *const use[]={
        "Burn with Salt for Glass.","Crystals for Glass or Tonic.",
        "Pit blood for making Tonic.","Add Cinder for a Coil.",
        "Use for Seals or the Chapel.","Add Tonic to bind a Seal.",
        "Needed to stand at Council."
    };
    hint(7,use[i]);
#ifdef MINE_HOURS
    if (U.has_bill) {
        gold(7,"Quay +$9   House "); money(7,R.cash);
    }
#endif
    caption(8,"For sale   ",R.supply[i]); add(8,"    Held   "); num(8,R.inventory[i]);
#ifdef MINE_HOURS
    if (R.where!=CITY || R.travelling) {
        hint(10,"Trade at Saint Orra.");
        option(11,OP_TOWN,0,"Review ride to Saint Orra");
        option(13,PG_RECIPES,i,"Recipe map");
    } else {
        order(9,ACT_BUY_GOOD,i,"Buy lot. First unit "); money(9,hours_market_ask(i));
        order(10,ACT_SELL_GOOD,i,"Sell lot. First unit "); money(10,campaign_offer(i));
        if (i>=RAW) {
            option(11,PG_MILL,i-GLASS,"Make "); add(11,wares[i]);
        }
        order(12,ACT_WORK,0,"Review quay work");
        if (i>=RAW) {
            option(13,PG_PORT,i-GLASS,"Compare freight for "); add(13,wares[i]);
        }
        if (i==GLASS) option(14,PG_MILL,COIL-GLASS,"Make Coil at Engine Hall");
        else option(14,PG_RECIPES,i,"Recipe map");
    }
    option(15,PG_HOURS_MARKET,i,"Prices and forecast");
    option(16,PG_MANUAL,HI_GOOD_BASE+i,"About "); add(16,wares[i]);
#else
    hint(9,"Lots    Left max    Right pick");
    order(10,ACT_BUY_GOOD,i,"Buy one    "); money(10,R.price[i]);
    order(11,ACT_SELL_GOOD,i,"Sell one    "); money(11,campaign_offer(i));
    if (i>=GLASS && street_privilege(ST_EXCHANGE)) {
#ifdef MINE_TRIAL
        if (TRIAL_ON(T_MARKET)) add(11,"   Base bid bonus");
        else
#endif
        add(11,"   Bonus $1");
    }
    if (i>=RAW) { option(12,PG_MILL,i-GLASS,"Refine in "); add(12,wards[i-GLASS]); }
    order(13,ACT_WORK,0,"Work the quay   +$9");
    option(14,PG_RECIPES,i,"Recipe map");
    option(15,PG_PRIMER,PR_CINDER+i,"About "); add(15,wares[i]);
    if (R.turn>=6u && i==R.shock) gold(16,"Shortage. Prices high.");
    else if (R.industry==i) gold(16,"A local speciality.");
#endif
}

/* Never advance from a receipt by pressing A. The normal error cards
 * offer links, so an extra tap there could previously start another trade. */
static void refuse(uint8_t why)
{
    U.mark=RECEIPT;
    U.result=why;
    page_beep(4);
}

void exchange_key(uint8_t key) MINE_BANKED
{
    U.first=1;
    if (!U.mark) {
        U.code=U.cursor ? ACT_SELL_GOOD : ACT_BUY_GOOD;
#ifndef MINE_HOURS
        if (key&UI_A) {
            uint8_t result=campaign_act(U.code,U.ref);
            if (result!=OKAY) refuse(result);
            else page_beep(3);
            return;
        }
#endif
        uint8_t limit=campaign_lot_limit(U.code,U.ref);
        if (!limit) { refuse(campaign_lot_check(U.code,U.ref,1)); return; }
        U.mark=key&UI_LEFT ? limit : 1;
        page_beep(1);
        return;
    }
    if (key&UI_B) {
        U.cursor=U.code==ACT_SELL_GOOD;
        U.mark=0;
#ifdef MINE_HOURS
        U.has_bill=0;
#endif
        page_beep(2);
        return;
    }
    if ((U.mark&RECEIPT) || (key&(UI_SELECT|UI_START))) { U.first=0; return; }
    if (key&UI_A) {
#ifdef MINE_HOURS
        /* Retain the signed quote in the open album. The fourth quarter
         * can reprice the shelf, deliver a letter or settle a bill. */
        HoursLot lot;
        uint8_t why=hours_lot_quote(U.code,U.ref,U.mark,&lot);
        if (why!=OKAY) { refuse(why); return; }
        U.draft=lot.total;
        U.open_cash=R.cash;
        U.arg=R.inventory[U.ref];
        U.has_bill=lot.first;
        U.result=lot.last;
#endif
        uint8_t result=campaign_lot(U.code,U.ref,U.mark);
        if (result!=OKAY) { refuse(result); return; }
        U.mark|=RECEIPT;
        page_beep(3);
        return;
    }
    uint8_t limit=campaign_lot_limit(U.code,U.ref);
    if (key&UI_LEFT) U.mark=U.mark==1u ? limit : U.mark-1u;
    else if (key&UI_RIGHT) U.mark=U.mark>=limit ? 1u : U.mark+1u;
    else if (key&UI_UP) U.mark=U.mark+10u>=limit ? limit : U.mark+10u;
    else if (key&UI_DOWN) U.mark=U.mark>10u ? U.mark-10u : 1u;
    page_beep(0);
}
