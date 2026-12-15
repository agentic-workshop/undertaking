#include "socket.h"
#include "type.h"
#include "streets.h"

/* Every plate names one manufactured component. The picture, quote and
 * final order all use the same index, so a quote cannot fit its neighbour. */
typedef struct {
    uint8_t cost,part,rank;
    const char *name,*effect,*inscription,*detail;
} Plate;

static const Plate plates[FITTINGS]={
    {16,GLASS,0,"Twin mould","Up to 2 Glass per batch.",
        "Two mouths. One breath.","One tremor per pane."},
    {9,TONIC,1,"Cutting wheel","Earn $4 per batch.",
        "The optician buys the chips.","Paid once, even for 2 Glass."},
    {18,GLASS,0,"Twin phial","Up to 2 Tonic per batch.",
        "One pulse fills both veins.","A tremor each unless cooled."},
    {9,COIL,1,"Cold still","No tremors from Tonic.",
        "Frost muffles the kettle.","No $1 fee on standing orders."},
    {12,GLASS,1,"Governor","No tremors from Coils.",
        "Brass weights tame the din.","No $1 fee on standing orders."},
    {14,COIL,2,"Scrap press","Earn $6 per batch.",
        "The tramway buys the ends.","A steward sends it by post."},
    {10,SEAL,2,"Proof die","Hand Seals earn 1 leverage.",
        "The clerk keeps a rubbing.","No bonus on standing orders."},
    {12,COIL,2,"Crown stamp","Earn $10 per batch.",
        "The Mint pays for the crest.","A steward sends it by post."}
};

static uint8_t fee(const Plate *p)
{
    return p->cost-(street_privilege(ST_COLLEGE) ? 3u : 0u);
}

static uint8_t quote(uint8_t index)
{
    if (index>=FITTINGS || R.where!=CITY || R.travelling) return BAD_SITE;
    const Holding *h=&R.site[DISTRICT+(index>>1)];
    const Plate *p=plates+index;
    if (!h->owned) return NEED_TITLES;
    if (R.press&(1u<<index)) return ALREADY;
    if (h->fault) return CLOSED;
    if (R.research<p->rank) return NEED_TECH;
    if (!R.inventory[p->part]) return NEED_GOODS;
    if (!campaign_enough(fee(p))) return SHORT_CASH;
    return OKAY;
}

uint8_t socket_fit(uint8_t index) MINE_BANKED
{
    uint8_t result=quote(index);
    if (result!=OKAY) return result;
    const Plate *p=plates+index;
    Holding *h=&R.site[DISTRICT+(index>>1)];
    --R.inventory[p->part];
    uint8_t amount=fee(p);
    campaign_pay(amount);
    h->spent=campaign_total(h->spent,amount);
    h->known.stock=h->spent;
    R.press|=1u<<index;
    R.act_cost=amount;
    R.act_good=p->part;
    return OKAY;
}

static void price(uint8_t y,const Plate *p)
{
    money(y,fee(p));
    add(y," + 1 ");
    add(y,wares[p->part]);
}

static void review_plate(uint8_t index)
{
    if (index>=FITTINGS) { U.invalid=253; return; }
    uint8_t ward=index>>1,why=quote(index);
    const Plate *p=plates+index;
    art(ward==1 ? I_LAB : ward==3 ? I_CROWN : I_MILL,5,p->name);
    status_line(6);
    row(7,wards[ward]); add(7,index&1u ? "    Right socket" : "    Left socket");
    /* An installed part may predate a change of College patronage.
     * Its original invoice is in the ward total, never reprice it. */
    if (why==ALREADY) {
        gold(8,"List    "); money(8,p->cost); add(8," + 1 "); add(8,wares[p->part]);
    } else {
        gold(8,street_privilege(ST_COLLEGE) ? "College    " : "Fit for    ");
        price(8,p);
    }
    caption(9,"Held   ",R.inventory[p->part]);
    if (p->rank) {
        add(9,"    Needs rank "); num(9,p->rank);
    } else add(9,"    No study needed");
    row(10,p->inscription);
    row(11,p->effect);
    row(12,p->detail);
    switch (why) {
    case ALREADY:
        gold(13,"Permanently fitted.");
        option(15,OP_BACK,0,"Return to sockets");
        footer("A or B   Return");
        return;
    case OKAY:
#ifdef MINE_HOURS
        gold(13,p->part==SEAL && R.inventory[SEAL]==1 ? "Uses your last Seal." : "Cannot be removed.");
#else
        gold(13,p->part==SEAL && R.inventory[SEAL]==1 ? "Uses your last Seal." : "Permanent. No shift spent.");
#endif
        break;
    case NEED_TITLES: gold(13,"Lease this workshop first."); break;
    case NEED_TECH: gold(13,"Study at Orra College first."); break;
    case CLOSED: gold(13,"Restore service first."); break;
    case NEED_GOODS: gold(13,"Missing 1 "); add(13,wares[p->part]); break;
    case SHORT_CASH: gold(13,"Short by    "); money(13,fee(p)-R.cash); break;
    default: gold(13,"Visit Saint Orra first."); break;
    }
    /* A blocked plate opens the missing requirement. The quote is
     * discarded on the way out, so a subsequent B gets back to this
     * socket and can request a fresh quote after the order. */
    switch (why) {
    case OKAY: option(14,OP_ACCEPT,0,"Fit permanently"); break;
    case NEED_TITLES: option(14,PG_WARD,ward,"View the lease"); break;
    case NEED_GOODS: option(14,PG_GOOD,p->part,"Find "); add(14,wares[p->part]); break;
    case NEED_TECH: option(14,PG_LAB,0,"Visit the College"); break;
    case CLOSED: option(14,PG_UPKEEP,DISTRICT+ward,"Restore service"); break;
    case SHORT_CASH: option(14,PG_SHIFT,0,"Work for wages"); break;
    }
    option(15,OP_BACK,0,why==OKAY ? "Decline" : "Back to sockets");
    footer("A Choose    B Cancel");
}

void page_socket(void) MINE_BANKED
{
    if (U.page==PG_CONFIRM) { review_plate(U.arg); return; }
    uint8_t ward=U.ref;
    if (ward>=WARDS) { U.invalid=253; return; }
    art(I_SOCKET,10,wards[ward]);
    row(11,"House "); money(11,R.cash); add(11,"    College rank "); num(11,R.research);
    for (uint8_t side=0;side<2;++side) {
        uint8_t index=ward*2u+side,y=12u+2u*side;
        const Plate *p=plates+index;
        review(y,ACT_FIT,index,side ? "II  " : "I   ");
        add(y,p->name); add(y,"   ");
        if (R.press&(1u<<index)) add(y,"Fitted");
        else price(y,p);
        gold(y+1u,p->effect);
    }
    if (!R.site[DISTRICT+ward].owned) hint(16,"Lease this workshop first.");
    else if (R.site[DISTRICT+ward].fault) hint(16,"Restore service first.");
    else hint(16,"Fittings are permanent.");
    footer("D-pad   A Review    B Back");
}
