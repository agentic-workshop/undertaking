#include "tenders.h"
#include "rail.h"
#include "reach.h"
#include <string.h>
#ifdef MINE_HOURS
#include "hours/regional.h"
#endif

/* Each family has one stamp above the four advance-renewal bits.
 * Both kinds of shipment use the same stamp, even on the last shift. */
void tender_bell(void) MINE_BANKED
{
    if (!(R.turn%6u)) R.loan_terms&=0x0fu;
#ifdef MINE_HOURS
    hours_region();
#endif
}

static uint8_t remaining(uint16_t turn)
{
    /* Shift zero opens a book too. The final book has four shifts. */
    return turn>=65532u ? (uint8_t)(65535u-turn+1u) : 6u-turn%6u;
}

static uint8_t available(const Tender *q)
{
    if (!R.ready || R.ending || R.looking || R.route) return CLOSED;
    if (R.where!=CITY || R.travelling) return BAD_SITE;
    if (q->done) return ALREADY;
    if (!q->train) return NOT_READY;
    if (!R.inventory[q->good]) return NEED_GOODS;
    if (R.inventory[q->good]>99u) return FULL;
    return OKAY;
}

void tender_quote(uint8_t ward,uint8_t ahead,Tender *q) MINE_BANKED
{
    if (ward>=WARDS || ahead>1u) {
        memset(q,0,sizeof *q);
        q->ward=q->good=q->station=NONE;
        q->cash_result=q->support_result=BAD_SITE;
        return;
    }

    /* Deal one corridor to each family. Visiting its three stops in
     * rotation covers all twelve destinations without drawing from rng. */
    uint16_t turn=R.turn;
    if (ahead) turn+=remaining(turn);
    uint8_t corridor=(ward+(R.seed>>8)+3u)&3u;
    uint8_t stop=(R.seed%3u+ward+(turn/6u)%3u+2u)%3u;
    q->ward=ward;
    q->good=GLASS+ward;
    q->station=PLACES+3u*corridor+stop;
    q->left=remaining(turn);
    q->done=!ahead && (R.loan_terms&(0x10u<<ward));
    q->train=rail_service(q->station,CITY);
    const Holding *h=&R.site[DISTRICT+ward];
    /* The railway ledger travels with the player. A bid viewed from
     * the Reach must not reveal what is still in a sealed dispatch. */
    q->distant=R.where!=CITY || R.travelling;
    q->sway=q->distant ? h->known.sway : R.votes[ward];
    q->fault=q->distant ? h->known.fault : h->fault;
    q->service=h->owned && !q->fault && q->sway && R.city_data[4u+ward];
    q->charter=reach_charter(q->station);
    q->price=R.price[q->good];
    uint8_t rail=q->train ? 16u-4u*q->train : 0;
    uint16_t total=q->price+rail+4u*q->service+2u*q->charter;
    q->fee=total>255u ? 255u : (uint8_t)total;
    q->support=q->price>6u ? q->price-6u : 0;

    q->cash_result=q->support_result=ahead ? WAIT_DUE : available(q);
    if (q->cash_result!=OKAY) return;
    if (total>255u || total>65535u-R.cash) q->cash_result=FULL;
    if (!h->owned) q->support_result=NEED_TITLES;
    else if (h->fault) q->support_result=CLOSED;
    else if (R.votes[ward]>=5u || q->support>65535u-R.cash) q->support_result=FULL;
}

uint8_t tender_order(uint8_t code,uint8_t ward) MINE_BANKED
{
    if (code!=ACT_INVOICE && code!=ACT_SPONSOR) return BAD_SITE;
    Tender q;
    tender_quote(ward,0,&q);
    uint8_t sponsor=code==ACT_SPONSOR;
    uint8_t result=sponsor ? q.support_result : q.cash_result;
    if (result!=OKAY) return result;

    /* The signed piece leaves before any standing order or rival bid. */
    --R.inventory[q.good];
    R.loan_terms|=0x10u<<ward;
    uint8_t reward=sponsor ? q.support : q.fee;
    campaign_gain(reward);
    if (sponsor) {
        ++R.votes[ward];
        campaign_record(EV_VOTE,ward,R.votes[ward]);
    }
#ifdef MINE_HOURS
    hours_freight_signal(q.good,sponsor ? 2u : 1u);
#endif
    campaign_next();
    R.act_value=reward;
    R.act_good=q.good;
    R.act_cost=q.station;
    return OKAY;
}
