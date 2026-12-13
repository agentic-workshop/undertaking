/* ONO-124. Exercise both the model preflight and the actual dispatcher.
 * No menu simulation, private journal format or substitute rail graph. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "rail.h"
#include "reach.h"
#include "streets.h"
#include "tenders.h"

#ifdef NDEBUG
#error Keep assertions enabled for tender tests
#endif

Album album;
static unsigned refusals, shipments;

static void calendar(void)
{
    Tender q,next;
    campaign_start(0x51a7);
    for (unsigned seed=0;seed<65536;++seed) {
        R.seed=seed;
        unsigned stops=0;
        for (uint8_t w=0;w<WARDS;++w) {
            for (R.turn=0;R.turn<18;R.turn+=6) {
                tender_quote(w,0,&q);
                assert(q.ward==w && q.good==GLASS+w && q.left==6);
                assert(q.station>=PLACES && q.station<STATIONS);
                stops|=1u<<(q.station-PLACES);
                tender_quote(w,1,&next);
                assert(!next.done && next.left==6);
                assert(next.cash_result==WAIT_DUE && next.support_result==WAIT_DUE);
                assert((next.station-PLACES)/3==(q.station-PLACES)/3 && next.station!=q.station);
            }
        }
        assert(stops==0xfff);
    }

    campaign_start(0x51a7);
    for (unsigned turn=0;turn<65536;++turn) {
        R.turn=turn;
        R.loan_terms=0xf0u|(turn&15u);
        tender_bell();
        assert(R.loan_terms==((turn%6 ? 0xf0u : 0u)|(turn&15u)));
        uint16_t bell=turn;
        do ++bell; while (bell%6);
        for (uint8_t w=0;w<WARDS;++w) {
            tender_quote(w,0,&q);
            if (!w && turn>=18 && turn<=23) assert(q.station==9);
            assert(q.done==!!(turn%6) && q.left==(uint16_t)(bell-turn));
            tender_quote(w,1,&next);
            assert(next.station!=q.station && !next.done);
            R.turn=bell;
            tender_quote(w,0,&q);
            assert(q.station==next.station && q.left==next.left);
            R.turn=turn;
        }
    }
    puts("PASS all 65536 seeds and all 65536 turns, twelve stops per rotation, previews and rollover");
}

static void connect_line(uint8_t a,uint8_t b)
{
    assert(campaign_act(ACT_CONNECT,rail_pair(a,b))==OKAY);
}

static void fixture(uint8_t w,uint8_t train)
{
    campaign_start(0x51a7);
    R.ready=1;
    R.where=CITY;
    R.home=R.posts[CITY];
    R.cash=3000;
    R.turn=18;
    R.month=0;
    R.loan_terms=5;
    R.votes[w]=2;
    R.site[DISTRICT+w].owned=1;
    R.site[DISTRICT+w].timer=12;
    memset(R.inventory,3,sizeof R.inventory);
    Tender q;
    tender_quote(w,0,&q);
    if (train>=3) connect_line(HOME_PIT,RELAY);
    if (train>=2) connect_line(RELAY,CITY);
    if (train) connect_line(q.station,train==1 ? CITY : train==2 ? RELAY : HOME_PIT);
    assert(rail_sane() && rail_service(q.station,CITY)==train);
    R.act_value=22;
    R.act_cost=39;
    R.act_good=COIL;
}

static void refuse(uint8_t code,uint8_t w,uint8_t reason)
{
    Realm before;
    memcpy(&before,&R,sizeof R);
    Tender q;
    tender_quote(w,0,&q);
    assert((code==ACT_INVOICE ? q.cash_result : q.support_result)==reason);
    assert(!memcmp(&before,&R,sizeof R));
    assert(tender_order(code,w)==reason && !memcmp(&before,&R,sizeof R));
    assert(campaign_act(code,w)==reason && !memcmp(&before,&R,sizeof R));
    ++refusals;
}

static void both(uint8_t w,uint8_t reason)
{
    refuse(ACT_INVOICE,w,reason);
    refuse(ACT_SPONSOR,w,reason);
}

/* In these fixtures no pits are owned. Compare every byte after one
 * ordinary shift from the credited position, including the RNG and mail. */
static void settle(uint8_t code,uint8_t w)
{
    Realm before,expected;
    memcpy(&before,&R,sizeof R);
    Tender q;
    tender_quote(w,0,&q);
    assert((code==ACT_INVOICE ? q.cash_result : q.support_result)==OKAY);
    assert(!memcmp(&before,&R,sizeof R));
    uint8_t reward=code==ACT_INVOICE ? q.fee : q.support;
    --R.inventory[GLASS+w];
    R.loan_terms|=16u<<w;
    campaign_gain(reward);
    if (code==ACT_SPONSOR) {
        ++R.votes[w];
        campaign_record(EV_VOTE,w,R.votes[w]);
    }
    assert(campaign_next()==OKAY);
    R.act_cost=q.station;
    R.act_good=q.good;
    R.act_value=reward;
    memcpy(&expected,&R,sizeof R);
    memcpy(&R,&before,sizeof R);
    assert(campaign_act(code,w)==OKAY);
    assert(R.turn==(uint16_t)(before.turn+1u) && !memcmp(&R,&expected,sizeof R));
    if (q.left>1) both(w,ALREADY);
    else assert(!(R.loan_terms&0xf0));
    ++shipments;
}

static void fund(uint8_t w)
{
    for (uint8_t cell=0;cell<TOWN_SIZE;++cell) {
        StreetQuote q;
        street_quote(cell,&q);
        if (q.tile.ward!=w || !q.cost || !q.sides) continue;
        assert(campaign_act(ACT_BLOCK,cell)==OKAY);
        assert(campaign_act(ACT_IMPROVE,cell)==OKAY && street_sane());
        return;
    }
    assert(0);
}

static void charter(uint8_t station)
{
    uint8_t bit=station-PLACES,hex=reach_hex(station)-HEXES;
    R.outer[hex>>3]|=1u<<(hex&7u);
    R.contracts[bit>>3]|=1u<<(bit&7u);
    assert(reach_sane() && !reach_running(station));
}

static void terms(void)
{
    static const uint8_t premium[]={0,12,8,4};
    Tender q;
    for (uint8_t w=0;w<WARDS;++w) for (uint8_t train=0;train<=3;++train) {
        for (uint8_t flags=0;flags<4;++flags) {
            fixture(w,train);
            if (flags&1) fund(w);
            tender_quote(w,0,&q);
            if (flags&2) charter(q.station);
            tender_quote(w,0,&q);
            assert(!q.done && q.train==train && q.price==R.price[GLASS+w]);
            assert(q.service==(flags&1) && q.charter==(flags>>1));
            assert(q.fee==q.price+premium[train]+4*q.service+2*q.charter);
            assert(q.support==q.price-6);
            if (!train) {
                both(w,NOT_READY);
                continue;
            }
            Realm before=R;
            settle(ACT_INVOICE,w);
            R=before;
            R.votes[w]=0;
            tender_quote(w,0,&q);
            assert(!q.service && q.fee==q.price+premium[train]+2*q.charter);
            settle(ACT_SPONSOR,w);
            assert(R.votes[w]==1);
        }
    }
}

static void invalid(void)
{
    fixture(0,1);
    Realm before;
    memcpy(&before,&R,sizeof R);
    for (unsigned value=0;value<=255;++value) {
        if (value!=ACT_SPONSOR && value!=ACT_INVOICE)
            assert(tender_order(value,0)==BAD_SITE && !memcmp(&before,&R,sizeof R));
        if (value>=WARDS) both(value,BAD_SITE);
        if (value>1) {
            Tender q;
            tender_quote(0,value,&q);
            assert(q.cash_result==BAD_SITE && q.support_result==BAD_SITE);
        }
    }
    uint8_t *closed[]={&R.ready,&R.ending,&R.looking,&R.route,&R.travelling,&R.where};
    for (unsigned i=0;i<sizeof closed/sizeof closed[0];++i) {
        uint8_t old=*closed[i];
        *closed[i]=!old;
        both(0,i<4 ? CLOSED : BAD_SITE);
        *closed[i]=old;
    }
    R.inventory[GLASS]=0;
    both(0,NEED_GOODS);
    R.inventory[GLASS]=100;
    both(0,FULL);
    R.inventory[GLASS]=1;
    R.site[DISTRICT].owned=0;
    refuse(ACT_SPONSOR,0,NEED_TITLES);
    settle(ACT_INVOICE,0);

    fixture(0,1);
    fund(0);
    R.site[DISTRICT].fault=RUIN;
    Tender q;
    tender_quote(0,0,&q);
    assert(!q.service && q.cash_result==OKAY);
    refuse(ACT_SPONSOR,0,CLOSED);
    R.site[DISTRICT].fault=CLEAR;
    R.votes[0]=5;
    refuse(ACT_SPONSOR,0,FULL);
    settle(ACT_INVOICE,0);
}

static void limits(void)
{
    Tender q;
    for (uint8_t sponsor=0;sponsor<2;++sponsor) {
        fixture(3,1);
        R.votes[3]=4;
        R.receipts=65534;
        tender_quote(3,0,&q);
        uint8_t reward=sponsor ? q.support : q.fee;
        uint8_t code=sponsor ? ACT_SPONSOR : ACT_INVOICE;
        R.cash=65535u-reward+1u;
        refuse(code,3,FULL);
        --R.cash;
        if (sponsor) refuse(ACT_INVOICE,3,FULL);
        settle(code,3);
        assert(R.votes[3]==4u+sponsor && R.cash==65535 && R.receipts==65535);
    }
    for (unsigned price=0;price<=255;++price) {
        fixture(2,1);
        R.price[COIL]=price;
        tender_quote(2,0,&q);
        assert(q.support==(price>6 ? price-6 : 0));
        if (price+12>255) refuse(ACT_INVOICE,2,FULL);
        else assert(q.fee==price+12 && q.cash_result==OKAY);
        settle(ACT_SPONSOR,2);
    }
}

static void rivals(void)
{
    /* A family and a standing export have the same single bottle due. */
    fixture(1,1);
    Tender q;
    R.turn=21;
    tender_quote(1,0,&q);
    assert(q.station==13 && reach_frequency(q.station)==3);
    charter(q.station);
    assert(campaign_act(ACT_SERVICE,q.station)==OKAY);
    R.inventory[TONIC]=1;
    Realm before=R;
    assert(campaign_next()==OKAY && !R.inventory[TONIC]);
    both(1,NEED_GOODS);
    R=before;
    settle(ACT_INVOICE,1);
    assert(!R.inventory[TONIC] && R.cash==before.cash+R.act_value+rail_income()+R.site[DISTRICT+1].gross);

    /* A commission drawing the last piece cancels the other buyer. */
    fixture(0,1);
    R.deal=0;
    R.inventory[GLASS]=1;
    before=R;
    assert(campaign_act(ACT_CONTRACT,0)==OKAY);
    both(0,NEED_GOODS);
    R=before;
    settle(ACT_SPONSOR,0);
    assert(campaign_act(ACT_CONTRACT,0)==NEED_GOODS);

    /* The automatic coil press also needs the last glass. If the
     * family takes it, even the press's second input must be untouched. */
    fixture(0,1);
    R.inventory[GLASS]=R.inventory[CINDER]=1;
    R.research=1;
    R.site[DISTRICT+2].owned=R.site[DISTRICT+2].autonomous=1;
    R.site[DISTRICT+2].timer=8;
    R.site[DISTRICT+2].officer=R.officer[0].hired=1;
    before=R;
    assert(campaign_next()==OKAY && !R.inventory[GLASS] && !R.inventory[CINDER]);
    assert(R.inventory[COIL]==before.inventory[COIL]+1);
    R=before;
    settle(ACT_INVOICE,0);
    assert(!R.inventory[GLASS] && R.inventory[CINDER]==1 && !R.crafted);

    /* A rival may erase the vote on the very same shift. */
    fixture(0,1);
    R.month=4;
    R.heat=6;
    R.rng=1;
    R.votes[0]=0;
    settle(ACT_SPONSOR,0);
    assert(!R.votes[0] && R.site[DISTRICT].known.incident==EV_LOST);
}

static void dispatch(void)
{
    Tender a,b;
    fixture(0,1);
    fund(0);
    campaign_report(DISTRICT,1);
    Holding *h=&R.site[DISTRICT];
    R.where=HOME_PIT;
    R.home=R.posts[HOME_PIT];
    tender_quote(0,0,&a);
    assert(a.distant && a.service && a.sway==R.votes[0] && a.cash_result==BAD_SITE);
    R.votes[0]=0;
    h->fault=RAID;
    campaign_report(DISTRICT,0);
    assert(h->due && h->letter.fault==RAID && !h->letter.sway);
    tender_quote(0,0,&b);
    assert(!memcmp(&a,&b,sizeof a));
    campaign_deliver(DISTRICT);
    tender_quote(0,0,&b);
    assert(b.distant && !b.service && !b.sway && b.fault==RAID && b.fee==a.fee-4);
    h->fault=CLEAR;
    R.votes[0]=2;
    R.where=CITY;
    R.travelling=1;
    tender_quote(0,0,&a);
    assert(!memcmp(&a,&b,sizeof a));
    R.travelling=0;
    tender_quote(0,0,&a);
    assert(!a.distant && a.service && a.sway==2 && a.fault==CLEAR && a.cash_result==OKAY);
    puts("PASS distant offers change on delivery or arrival, never on sealing the dispatch");
}

static void ignore(void)
{
    /* Browsing both books between shifts cannot perturb quiet play,
     * even as family advances mature and the market redraws. */
    fixture(1,2);
    R.maturity[1]=4;
    R.claim[1]=39;
    Realm start=R;
    for (uint8_t n=0;n<18;++n) assert(campaign_act(ACT_WAIT,1)==OKAY);
    Realm expected=R;
    R=start;
    for (uint8_t n=0;n<18;++n) {
        for (uint8_t w=0;w<WARDS;++w) {
            Tender q;
            tender_quote(w,0,&q);
            assert(!q.done);
            tender_quote(w,1,&q);
        }
        assert(campaign_act(ACT_WAIT,1)==OKAY);
    }
    assert(R.loan_terms==7 && !memcmp(&expected,&R,sizeof R));
}

static void boundary(void)
{
    fixture(0,1);
    R.turn=23;
    R.loan_terms=0xe5;
    R.maturity[1]=1;
    R.claim[1]=35;
    settle(ACT_INVOICE,0);
    assert(R.turn==24 && R.loan_terms==7);
    Tender q;
    tender_quote(0,0,&q);
    assert(q.station!=R.act_cost && !q.done && q.left==6);
    fixture(0,0);
    R.turn=65532;
    tender_quote(0,0,&q);
    connect_line(CITY,q.station);
    R.turn=65535;
    settle(ACT_SPONSOR,0);
    assert(!R.turn && R.loan_terms==5);
}

/* Keep a single real mine open and alternate journal slots. Every
 * stamped family stays closed after restoring, until shift six. */
static void recall(void)
{
    sim_init(0x51a7);
    house_reset();
    campaign_ready();
    house.condition=WORKING;
    house_enter();
    R.cash=3000;
    assert(campaign_act(ACT_TRAVEL,R.posts[CITY])==OKAY);
    for (uint8_t n=PLACES;n<STATIONS;++n) connect_line(CITY,n);
    while (R.turn%6) assert(campaign_next()==OKAY);
    R.loan_terms=11;
    memset(R.inventory,2,sizeof R.inventory);
    for (uint8_t w=0;w<WARDS;++w) {
        assert(campaign_act(ACT_INVOICE,w)==OKAY);
        assert(campaign_save()==OKAY);
        Realm saved=R;
        campaign_start(0);
        campaign_files();
        assert(campaign_restore()==OKAY && !memcmp(&saved,&R,sizeof R));
        assert(R.loan_terms==(11u|((32u<<w)-16u)));
        for (uint8_t i=0;i<=w;++i) both(i,ALREADY);
    }
    assert(campaign_act(ACT_WAIT,2)==OKAY && R.loan_terms==11);
    for (uint8_t w=0;w<WARDS;++w) {
        Tender q;
        tender_quote(w,0,&q);
        assert(!q.done && q.left==6 && q.cash_result==OKAY);
    }
    puts("PASS four journal recalls across both slots, renewed tenders and preserved lending terms");
}

int main(void)
{
    calendar();
    terms();
    invalid();
    limits();
    rivals();
    dispatch();
    ignore();
    boundary();
    recall();
    printf("PASS %u single-shift shipments, %u atomic refusals, line grades, civic bonuses, caps and rivals\n",
           shipments,refusals);
    return 0;
}
