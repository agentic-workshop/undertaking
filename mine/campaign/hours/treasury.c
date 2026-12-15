#include "type.h"
#include "cases.h"
#include "relics.h"

static const char *const cycles[]={"The Bell","The Stag","The Moth","Civic Petitions"};
static const char *const effects[][2]={
    {"Corda honours the old fare.", "Take $18 at Dove Relay."},
    {"Let Strix's clock strike.", "Add 6 crisis shifts once."},
    {"Claim the mender's salve.", "Take 2 " WARE_TONIC " in Saint Orra."},
    {"Set the stamp on your bond.", "Surety falls by $12 or $8."},
    {"Fit a shaft lamp rail.", "Defend one pit from Darkness."},
    {"Ring when you seal the hill.", "Begin with 3 or 2 more resolve."},
    {"Set a palisade at Dove Relay.", "Defend the Relay from Wilds."},
    {"Call the old hunt to witness.", "Gain up to 3 leverage."},
    {"Bring Droz's lamp to court.", "Cancel the next open hearing."},
    {"Build a bonded storehouse.", "Defend Iron Depot from Crime."},
    {"Lodge the old mile survey.", "Gain up to 13 Engine standing."},
    {"Lay the ring by the crown.", "Begin with 3 or 2 more resolve."},
    {"Call in Vey's spare panes.", "Take 2 " WARE_GLASS " in Saint Orra."},
    {"Endow a hearing room.", "Defend Seal Court from Politics."},
    {"Enter a name on the roll.", "Add 1 support at Seal Court."},
    {"Fit a white lamp gallery.", "Defend Physic Row from Darkness."},
    {"Release the Physic waybill.", "Reopen its seal and lift demand."},
    {"Show the gate Ada's likeness.", "Begin with 3 or 2 more resolve."},
    {"Tender scrip to your creditor.", "Strike up to $20 from the debt."},
    {"Show the unredeemed fares.", "Add up to 2 Engine Hall support."},
    {"Put the glass before a judge.", "Strike up to $14 from a fine."},
    {"Endorse a clean sheet.", "Take 1 " WARE_SEAL " in Saint Orra."},
    {"Call on the pew's trustees.", "Gain up to 15 Chapel standing."},
    {"Fit an iron shaft grille.", "Defend one pit from the Wilds."}
};
typedef char RelicCopyFits[sizeof effects/sizeof *effects==HOURS_CASES ? 1 : -1];

static void title(uint8_t y,uint8_t id,uint8_t head)
{
    char name[CASE_TEXT_BYTES];
    hours_case_relic_name(id,name);
    if (head) headline(y,name);
    else gold(y,name);
}

static uint8_t visible(uint8_t id)
{
    return id<HOURS_CASES && HRS.cases[id]>=CASE_FIRST_VERDICT;
}

static void condition(uint8_t y,const HoursRelicTerms *q)
{
    if (q->kind==HR_BOND) { row(y,"Used when surety is charged."); return; }
    if (q->kind==HR_RITE) { row(y,"Used when that rite begins."); return; }
    row(y,"Use at ");
    add(y,q->at==HR_ANY_PIT ? "a pit you lease." : place(q->at));
}

static void note(uint8_t y,uint8_t id,const HoursRelicTerms *q)
{
    if (q->kind==HR_RITE || q->kind==HR_BOND) {
        if (!hours_relic(id)) {
            hint(y,"The first verdict grants more.");
        } else if (q->kind==HR_BOND) {
            row(y,"Your rebate ceiling ");
            money(y,hours_relic_used(id) ? (HRS.cases[id]==CASE_CLOSED ? 12u : 8u) :
                     12u-hours_relic_surety(12));
        } else {
            row(y,"Resolve for your verdict +");
            num(y,HRS.cases[id]==CASE_CLOSED ? 3u : 2u);
        }
    } else if (q->kind==HR_WORK) {
        hint(y,"Requires an empty defence slot.");
    } else if (id==HR_STILL_CLOCK) {
        hint(y,"Offer at 28 shifts or fewer.");
    } else if (id==HR_INQUEST_LANTERN) {
        hint(y,"Prior fines stay on the books.");
    } else if (id==HR_SILK_RECEIPT) {
        hint(y,"Use after sending a Physic load.");
    }
}

static const char *refusal(const HoursRelicTerms *q)
{
    switch (q->result) {
    case NEED_BOOKS: return "Sign a verdict to claim it.";
    case NEED_TITLES: return "Lease the holding first.";
    case ALREADY: return q->kind==HR_WORK ? "This defence is already built." : "The privilege is spent.";
    case FULL:
        if (q->kind==HR_WORK) return "The paired defence fills its slot.";
        if (q->kind==HR_STOCK) return "Make room in the warehouse.";
        if (q->kind==HR_CLOCK) return "The clock is above 28.";
        if (q->kind==HR_CASH) return "Make room in the purse.";
        return "The register is full.";
    case NOT_READY:
        switch (q->kind) {
        case HR_CLOCK: return "Wait for the crisis.";
        case HR_HEARING: return "No hearing is open.";
        case HR_WAYBILL: return "The Physic seal is open.";
        case HR_DEBT: return "There is no debt to strike.";
        case HR_FINE: return "There is no fine to strike.";
        default: return "Hold for the appointed hour.";
        }
    case BAD_SITE: return "This is the wrong station.";
    default: return "The order desk is closed.";
    }
}

void hours_relic_article(uint8_t id) MINE_BANKED
{
    if (!visible(id)) {
        headline(1,"Sealed case");
        row(4,"The reward is still unknown.");
        return;
    }
    HoursRelicTerms quote;
    hours_relic_quote(id,&quote);
    title(1,id,1);
    gold(3,!hours_relic(id) ? "Verdict due" : hours_relic_used(id) ? "Privilege recorded" : "In the Treasury");
    row(5,effects[id][0]);
    row(6,effects[id][1]);
    condition(8,&quote);
    note(10,id,&quote);
}

void hours_page_treasury(void) MINE_BANKED
{
    uint8_t cycle=U.tab<CASE_CYCLES ? U.tab : 0;
    uint8_t first=cycle*CASE_PER_CYCLE;
    headline(1,"HOUSE TREASURY");
    gold(2,cycles[cycle]);
    uint8_t y=4;
    for (uint8_t id=first;id<first+CASE_PER_CYCLE;++id) {
        if (!hours_relic(id)) continue;
        char name[CASE_TEXT_BYTES];
        hours_case_relic_name(id,name);
        option(y++,PG_RELIC,id,name);
        hint(y++,hours_relic_used(id) ? "Privilege recorded" : "Privilege available");
    }
    if (y==4u) row(4,"No heirlooms from these cases.");
    option(16,PG_CASES,0,"Open the Casebook");
}

void hours_page_relic(void) MINE_BANKED
{
    uint8_t id=U.ref;
    hours_relic_article(id);
    if (!visible(id)) return;
    HoursRelicTerms quote;
    hours_relic_quote(id,&quote);
    if (quote.result==OKAY) review(14,ACT_RELIC,id,"Invoke this privilege");
    else if (hours_relic(id) && !hours_relic_used(id) &&
            quote.kind!=HR_BOND && quote.kind!=HR_RITE) {
        if (quote.result==BAD_SITE && quote.at<PLACES) {
            option(13,OP_STATION,quote.at,"Find "); add(13,place(quote.at));
        } else hint(13,refusal(&quote));
    }
    option(15,PG_MANUAL,HI_RELIC_BASE+id,"[i] Heirloom terms");
    option(16,PG_CASE,id,"Read the case");
}

static void amount(uint8_t y,const HoursRelicTerms *q,uint8_t id)
{
    uint8_t n=q->value;
    switch (q->kind) {
    case HR_CASH: row(y,"House receives "); money(y,n); break;
    case HR_CLOCK: caption(y,"Crisis gains ",n); add(y," shifts"); break;
    case HR_STOCK: caption(y,"Store gains ",n); add(y," "); add(y,wares[q->target]); break;
    case HR_WORK:
        row(y,"Build at "); add(y,site(q->target));
        break;
    case HR_LEVERAGE: caption(y,"Leverage increases by ",n); break;
    case HR_HEARING: row(y,"Cancel the open hearing."); break;
    case HR_STANDING: caption(y,"Standing increases by ",n); break;
    case HR_SUPPORT: caption(y,"Support increases by ",n); break;
    case HR_WAYBILL: row(y,"The Physic seal reopens."); break;
    case HR_DEBT:
        row(y,"Debt falls by "); money(y,n);
        break;
    case HR_FINE: row(y,"Fine falls by "); money(y,n); break;
    default: row(y,effects[id][1]); break;
    }
}

uint8_t hours_relic_parley(uint8_t y) MINE_BANKED
{
    static const char *const testimony[][2]={
        {"You brought both rolls, then.", "I hear your nameless toll."},
        {"The wet road remembers you.", "Your door remembers the herd."},
        {"Ada keeps her own face now.", "A hundred hands in one locket."}
    };
    uint8_t id=hours_relic_voice(R.route);
    if (id==NONE || !hours_relic_used(id) || R.round) return 0;
    row(y,testimony[R.route-SEALED][HRS.cases[id]==CASE_LAST_VERDICT]);
    return 1;
}

void hours_relic_ledger(void) MINE_BANKED
{
    headline(0,"THE LAST TESTIMONY");
    uint8_t closed=0,used=0;
    for (uint8_t id=0;id<HOURS_CASES;++id) {
        if (hours_relic(id)) ++closed;
        if (hours_relic_used(id)) ++used;
    }
    caption(2,"Cases closed   ",closed); add(2,"/24");
    caption(3,"Privileges invoked   ",used);
    uint8_t witness=hours_relic_voice(R.route);
    if (witness==NONE && hours_relic_used(HR_DEAD_STAMP)) witness=HR_DEAD_STAMP;
    if (witness==NONE) {
        for (uint8_t id=HOURS_CASES;id;--id) {
            if (!hours_relic(id-1u)) continue;
            witness=id-1u;
            break;
        }
    }
    if (witness!=NONE) {
        char line[CASE_TEXT_BYTES];
        hours_case_text(witness,CASE_TITLE,0,0,line);
        headline(5,line);
        uint8_t step=HRS.cases[witness]-1u;
        for (uint8_t i=0;i<CASE_COPY_LINES;++i) {
            hours_case_text(witness,CASE_RESULT,step,i,line);
            row(7u+i,line);
        }
        if (witness==HR_DEAD_STAMP && hours_relic_used(witness))
            row(11,"The Council honoured this stamp.");
        else if (hours_relic_used(witness) && witness==hours_relic_voice(R.route))
            row(11,"This testimony reached the summit.");
        hours_case_relic_name(witness,line);
        option(13,PG_RELIC,witness,line);
    } else row(6,"No verdicts entered.");
    option(15,PG_TREASURY,0,"Read the Treasury");
    option(16,OP_BACK,0,"Return to the last ledger");
    footer("A Choose    B Back");
}

void hours_relic_review(uint8_t code,uint8_t id) MINE_BANKED
{
    if (code!=ACT_RELIC || !visible(id)) return;
    HoursRelicTerms quote;
    hours_relic_quote(id,&quote);
    title(4,id,0);
    row(6,effects[id][0]);
    if (quote.result!=OKAY) {
        hint(8,refusal(&quote));
        return;
    }
    amount(8,&quote,id);
    note(10,id,&quote);
    hint(12,"One use. The House keeps it.");
}

void hours_relic_receipt(uint8_t id) MINE_BANKED
{
    if (!visible(id)) return;
    HoursRelicTerms quote;
    hours_relic_quote(id,&quote);
    title(4,id,0);
    quote.value=R.act_value;
    if (quote.kind==HR_WORK) quote.target=R.act_value;
    amount(8,&quote,id);
    hint(11,"Recorded in the Treasury.");
}
