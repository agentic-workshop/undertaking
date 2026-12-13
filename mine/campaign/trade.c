#include "socket.h"
#include "streets.h"

/* Each ward owns a different transformation. Craft by hand for a fee,
 * or put an appointed officer in charge of a standing instruction. */
static const uint8_t recipe[WARDS][2]={
    {CINDER,SALT}, {SALT,ICHOR}, {GLASS,CINDER}, {COIL,TONIC}
};
static const uint8_t study[WARDS]={0,0,1,2};
static const uint8_t worth[GOODS]={6,7,9,16,19,27,51};

uint8_t campaign_supplies(uint8_t ware,uint8_t side) MINE_BANKED
{
    return recipe[ware-GLASS][side];
}

uint8_t campaign_need(uint8_t ware) MINE_BANKED
{
    return study[ware-GLASS];
}

uint8_t campaign_offer(uint8_t id) MINE_BANKED
{
    return R.price[id]-2u-(R.heat>=6u)+(id>=GLASS && street_privilege(ST_EXCHANGE));
}

/* A double mould makes a single piece if there is just one shelf left.
 * Full shelves still refuse the entire order before the inputs are spent. */
uint8_t socket_output(uint8_t ward) MINE_BANKED
{
    if (ward>1u || !R.site[DISTRICT+ward].owned || R.inventory[GLASS+ward]>=98u) return 1;
    return R.press&(1u<<(ward ? TWIN_PHIAL : TWIN_MOULD)) ? 2 : 1;
}

uint8_t socket_quiet(uint8_t ward) MINE_BANKED
{
    if ((ward!=1 && ward!=2) || !R.site[DISTRICT+ward].owned) return 0;
    return (R.press&(1u<<(ward==1 ? COLD_STILL : GOVERNOR)))!=0;
}

/* A buyer pays for the work, once per batch. Raising the Exchange bid
 * instead would reward buying its stock and selling it straight back. */
static uint8_t premium(uint8_t ward)
{
    if (ward==0 && (R.press&(1u<<CUTTING_WHEEL))) return 4;
    if (ward==2 && (R.press&(1u<<SCRAP_PRESS))) return 6;
    if (ward==3 && (R.press&(1u<<CROWN_STAMP))) return 10;
    return 0;
}

static uint8_t refine(uint8_t ward,uint8_t staffed)
{
    Holding *h=&R.site[DISTRICT+ward];
    uint8_t left=recipe[ward][0],right=recipe[ward][1],ware=GLASS+ward;
    if (study[ward]>R.research) return NEED_TECH;
    if (h->fault) return CLOSED;
    if (!R.inventory[left] || !R.inventory[right]) return NEED_GOODS;
    /* Reserve space for unattended production until its mail arrives.
     * A purchase in town can still fill that space before delivery, in
     * which case the normal warehouse overflow rule applies. */
    uint16_t stored=R.inventory[ware];
    if (staffed) {
        stored+=h->cargo;
        if (h->due) stored+=h->letter.cargo;
    }
    if (stored>=99u) return FULL;
    uint8_t quiet=socket_quiet(ward),units=socket_output(ward);
    if (stored==98u) units=1;
    uint8_t toll=h->owned ? (staffed && !quiet) : 4u;
    if (!campaign_enough(toll)) return SHORT_CASH;
    uint8_t extra=h->owned ? premium(ward) : 0;
    campaign_pay(toll);
    h->spent=h->spent>65535u-toll ? 65535u : h->spent+toll;
    --R.inventory[left];
    --R.inventory[right];
    R.crafted=R.crafted>65535u-units ? 65535u : R.crafted+units;
    if (!quiet && R.agitation<250u) {
        R.agitation+=units;
        if (R.agitation>250u) R.agitation=250u;
    }
    h->earned=h->earned>65535u-extra ? 65535u : h->earned+extra;
    if (staffed) {
        /* Both goods and premiums wait for the ordinary signed report. */
        h->cost+=toll;
        h->gross+=extra;
        h->remitted+=extra;
        h->cargo+=units;
        h->units=units;
    } else {
        R.inventory[ware]+=units;
        if (extra) {
            campaign_gain(extra);
            h->known.till=h->earned;
        }
        if (ward==3 && h->owned && (R.press&(1u<<PROOF_DIE)) && R.leverage<99u)
            ++R.leverage;
        R.act_good=ware;
        R.act_cost=toll;
        R.act_value=extra;
    }
    return OKAY;
}

void campaign_market(void) MINE_BANKED
{
    /* The Sleeper creates excess demand for one raw material. Public
     * workshops gradually bring the other products to market. */
    if (R.turn && !(R.turn%6u)) {
        R.shock=campaign_random(GOODS);
        R.trade=campaign_random(GOODS);
    }
    if (R.turn>=5u) R.markets=1;
    if (R.turn>=13u) R.markets=2;
    if (R.turn>=24u) R.markets=3;
    for (uint8_t i=0;i<GOODS;++i) {
        uint8_t wave=(uint8_t)((R.seed>>(i&7u))+R.turn/3u+i*3u)%6u;
        uint8_t ask=worth[i]+wave;
        if (i==R.sleeper) ask+=4;
        if (i==R.industry) ask-=2;
        if (R.turn>=6u && R.shock==i) ask+=i<RAW ? 4u : 8u;
        if (R.supply[i]<=2) ask+=2;
        if (R.heat>=6u) ask+=2;
        R.price[i]=ask;
        if (!R.turn) continue;
        uint8_t cap=0;
        if (i<RAW) cap=8u+(i==R.industry ? 3u : 0u);
        else if (i<=TONIC && R.markets) cap=3;
        else if (i==COIL && R.markets>=2u) cap=2;
        else if (i==SEAL && R.markets>=3u && R.research) cap=1;
        if (R.supply[i]<cap && (i<RAW || !(R.turn&1u))) ++R.supply[i];
        if (i==R.trade && R.supply[i]>1u && R.turn%3u==0u) --R.supply[i];
    }
    if (R.turn) {
        for (uint8_t i=0;i<WARDS;++i) {
            Holding *h=&R.site[DISTRICT+i];
            if (h->owned && h->autonomous && h->officer && !R.officer[h->officer-1u].dead && !h->fault) refine(i,1);
        }
    }
}

static uint8_t exchange(uint8_t code,uint8_t ware)
{
    if (ware>=GOODS) return BAD_SITE;
    uint8_t ask=R.price[ware];
    if (code==ACT_BUY_GOOD) {
        if (!R.supply[ware]) return NO_STOCK;
        if (R.inventory[ware]>=99u) return FULL;
        if (!campaign_enough(ask)) return SHORT_CASH;
        campaign_pay(ask);
        --R.supply[ware];
        ++R.inventory[ware];
        R.act_cost=ask;
    } else {
        if (!R.inventory[ware]) return NEED_GOODS;
        if (R.supply[ware]>=99u) return FULL;
        --R.inventory[ware];
        ++R.supply[ware];
        R.act_value=campaign_offer(ware);
        campaign_gain(R.act_value);
    }
    R.act_good=ware;
    return OKAY;
}

uint8_t campaign_canvass_price(uint8_t ward) MINE_BANKED
{
    if (ward>=WARDS) return 0;
    return (street_privilege(ST_COUNCIL) ? 6u : 10u)+R.votes[ward]*2u;
}

static uint8_t canvass(uint8_t ward)
{
    Holding *h=&R.site[DISTRICT+ward];
    if (!h->owned) return NEED_TITLES;
    if (h->fault) return CLOSED;
    if (R.votes[ward]>=5) return FULL;
    uint8_t cost=campaign_canvass_price(ward);
    if (!campaign_enough(cost)) return SHORT_CASH;
    campaign_pay(cost);
    ++R.votes[ward];
    R.act_cost=cost;
    campaign_record(EV_VOTE,ward,R.votes[ward]);
    return campaign_next();
}

/* The first advance earns the family rate. Further notes are backed by
 * the latest signed evidence of a shipment or by this ward's standing order.
 * With neither, a patron may still spend $4 to secure a future favour.
 * Prices lock at signature, even across a change of reports or a save. */
uint8_t campaign_lending_quote(uint8_t ward) MINE_BANKED
{
    uint8_t face=34u+R.dynasty[ward];
    if (!(R.loan_terms&(1u<<ward))) return face;
    const Ledger *local=&R.site[DISTRICT+ward].known;
    if (local->units && !local->fault) return face;
    for (uint8_t i=0;i<PITS;++i) {
        const Ledger *pit=&R.site[i].known;
        if (!pit->fault && pit->units) return face;
    }
    return 22;
}

static uint8_t advance(uint8_t ward)
{
    if (R.maturity[ward]) return WAIT_DUE;
    if (!campaign_enough(26)) return SHORT_CASH;
    campaign_pay(26);
    R.maturity[ward]=4;
    R.claim[ward]=campaign_lending_quote(ward);
    R.act_cost=26;
    campaign_record(EV_LENT,ward,R.claim[ward]);
    return OKAY;
}

static uint8_t leverage(uint8_t ward)
{
    if (!R.site[DISTRICT+ward].owned) return NEED_TITLES;
    if (!R.leverage) return NEED_BOOKS;
    if (R.votes[ward]>=5) return FULL;
    --R.leverage;
    R.votes[ward]+=R.votes[ward]==4 ? 1 : 2;
    R.site[DISTRICT+ward].known.sway=R.votes[ward];
    campaign_record(EV_VOTE,ward,R.votes[ward]);
    return OKAY;
}

uint8_t campaign_economy(uint8_t code,uint8_t arg) MINE_BANKED
{
    if (R.where!=CITY) return BAD_SITE;
    if (code==ACT_FIT) return socket_fit(arg);
    if (code==ACT_BUY_GOOD || code==ACT_SELL_GOOD) return exchange(code,arg);
    if (code==ACT_STUDY) {
        if (R.research>=2u) return FULL;
        uint8_t cost=R.research ? 35 : 20;
        if (R.markets>R.research) cost-=6;
        if (R.insight) cost-=4;
        if (!campaign_enough(cost)) return SHORT_CASH;
        if (R.insight) --R.insight;
        campaign_pay(cost);
        R.act_cost=cost;
        ++R.research;
        campaign_record(EV_STUDY,R.research,cost);
        return campaign_next();
    }
    if (arg>=WARDS) return BAD_SITE;
    if (code==ACT_MAKE) return refine(arg,0);
    if (code==ACT_CANVASS) return canvass(arg);
    if (code==ACT_LEND) return advance(arg);
    if (code==ACT_MERCY) return leverage(arg);
    if (code==ACT_AUTOMATE) {
        Holding *h=&R.site[DISTRICT+arg];
        if (!h->owned) return NEED_TITLES;
        if (!h->autonomous && !h->officer) return NO_OFFICER;
        if (!h->autonomous && R.research<study[arg]) return NEED_TECH;
        h->autonomous^=1;
        return OKAY;
    }
    return BAD_SITE;
}
