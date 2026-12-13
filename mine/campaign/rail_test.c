/* ONO-111. Compare the cartridge graph against a host-only shortest path
 * matrix, including every possible line before and after disconnection. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "album.h"
#include "reach.h"
#include "rail.h"
#include "face.h"

Album album;
static uint8_t links[STATIONS][STATIONS], journey[STATIONS][STATIONS];
static unsigned paths, layouts, widest, high, low=255, changes;

static int distance(uint8_t a,uint8_t b)
{
    int r=reach_y(a),s=reach_y(b);
    int q=reach_x(a)-r/2,p=reach_x(b)-s/2;
    return (abs(r-s)+abs(q-p)+abs(r+q-p-s))/2;
}

/* All 48,620 directed journeys on the paper, including the two vertical
 * edges where a half-step tie must bend back inside the playing area. */
static void geometry(void)
{
    campaign_start(0x51a7);
    uint8_t x[RAIL_PATH],y[RAIL_PATH],xx[RAIL_PATH],yy[RAIL_PATH];
    for (unsigned i=0;i<ATLAS_SIZE;++i) for (unsigned j=0;j<ATLAS_SIZE;++j) {
        if (i==j) continue;
        R.posts[0]=i;
        R.posts[1]=j;
        uint8_t n=rail_trace(0,1,x,y);
        assert(n==distance(i,j)+1 && n<=RAIL_PATH);
        assert(n==rail_trace(1,0,xx,yy));
        assert(!memcmp(x,xx,n) && !memcmp(y,yy,n));
        assert(reach_cell(x[0],y[0])==i && reach_cell(x[n-1],y[n-1])==j);
        for (uint8_t k=1;k<n;++k) {
            uint8_t a=reach_cell(x[k-1],y[k-1]),b=reach_cell(x[k],y[k]);
            assert(b<ATLAS_SIZE && distance(a,b)==1);
        }
    }
}

static void prices(unsigned seeds)
{
    static const uint8_t charge[]={0,2,4,4,0,2,0,4};
    for (unsigned trial=0;trial<seeds;++trial) {
        campaign_start((uint16_t)(trial*40503u+0x51a7u));
        uint16_t rng=R.rng;
        uint8_t pair=0;
        for (uint8_t b=1;b<STATIONS;++b) for (uint8_t a=0;a<b;++a,++pair) {
            assert(rail_pair(a,b)==pair && rail_pair(b,a)==pair);
            assert(rail_from(pair)==a && rail_to(pair)==b);
            uint8_t x[RAIL_PATH],y[RAIL_PATH],n=rail_trace(a,b,x,y);
            assert(n>=2 && n<=RAIL_PATH);
            uint8_t start=reach_hex(a), end=reach_hex(b);
            assert(n==distance(start,end)+1);
            assert(reach_cell(x[0],y[0])==start && reach_cell(x[n-1],y[n-1])==end);
            unsigned paid=10u+3u*(n-1u);
            for (unsigned k=1;k+1<n;++k) {
                uint8_t terrain=reach_terrain(reach_cell(x[k],y[k]));
                assert(terrain<=RIFT);
                paid+=charge[terrain];
            }
            assert(rail_price(a,b)==paid && rail_price(b,a)==paid);
            if (paid<low) low=paid;
            if (paid>high) high=paid;
            ++paths;
        }
        assert(pair==RAIL_PAIRS && R.rng==rng);
    }
    assert(paths==seeds*RAIL_PAIRS && low==13 && high<255);
}

static void layout(uint8_t page,uint8_t ref,uint8_t leaf)
{
    memset(&U,0,sizeof U);
    U.page=page;
    U.ref=ref;
    U.leaf=leaf;
    page_lines();
    assert(!U.invalid && U.choices && U.choices<=12u);
    for (uint8_t i=0;i<U.choices;++i) {
        assert(U.row[i]>=U.start && U.row[i]<17u && U.style[U.row[i]]==4);
        if (i) assert(U.row[i-1]<U.row[i]);
    }
    for (unsigned y=U.start;y<18;++y) {
        if (!U.line[y][0]) continue;
        unsigned pixels=0;
        for (char *c=U.line[y];*c;++c) {
            assert(*c>=32 && *c<=124);
            pixels+=advance[*c-32];
        }
        pixels+=U.style[y]==4 ? 14 : y==17 ? 0 : 5;
        --pixels;
        if (pixels>159u) fprintf(stderr,"Rail line %u at %u px %s\n",y,pixels,U.line[y]);
        assert(pixels<=159u);
        if (pixels>widest) widest=pixels;
    }
    ++layouts;
}

/* Small dense host reference, deliberately different from the labels
 * and the one-change scan used by the cartridge. */
static Railway independently(void)
{
    Railway reference={0};
    uint8_t cells[STATIONS];
    for (unsigned i=0;i<STATIONS;++i) {
        cells[i]=reach_hex(i);
        for (unsigned j=0;j<STATIONS;++j)
            journey[i][j]=i==j ? 0 : links[i][j] ? 1 : 99;
    }
    for (unsigned k=0;k<STATIONS;++k) for (unsigned i=0;i<STATIONS;++i) {
        for (unsigned j=0;j<STATIONS;++j) {
            unsigned cost=journey[i][k]+journey[k][j];
            if (journey[i][j]>cost) journey[i][j]=cost;
        }
    }
    for (unsigned i=0;i<STATIONS;++i) {
        int member=journey[CITY][i]<99;
        assert(rail_city(i)==(member && i!=CITY));
        if (member && i!=CITY) ++reference.stops;
        for (unsigned j=0;j<i;++j) {
            int length=journey[i][j], rail=length>=99 ? 0 : length>=3 ? 3 : length;
            assert(rail_connected(i,j)==(length<99));
            assert(rail_linked(j,i)==(length==1));
            assert(rail_service(i,j)==rail && rail_service(j,i)==rail);
            assert(rail_trip(cells[i],cells[j],10)==(rail ? rail : 10));
            uint8_t road=(distance(cells[i],cells[j])+1u)/2u;
            assert(campaign_turns(cells[i],cells[j])==(rail && rail<road ? rail : road));
            if (links[i][j]) {
                ++reference.lines;
                if (member) ++reference.loops;
            }
        }
    }
    reference.loops-=reference.stops;
    reference.fares=reference.stops/3+(reference.stops%3!=0);
    if (reference.loops) ++reference.fares;
    if (reference.loops>1) ++reference.fares;
    assert(rail_count()==reference.lines && rail_income()==reference.fares && rail_income()<=9);
    Railway sheet;
    rail_ledger(&sheet);
    assert(!memcmp(&reference,&sheet,sizeof sheet) && rail_sane());
    return sheet;
}

static void edit(uint8_t pair)
{
    uint8_t a=rail_from(pair),b=rail_to(pair),lift=links[a][b];
    uint8_t code=lift ? ACT_LIFT_LINE : ACT_CONNECT;
    R.cash=4096;
    Realm old=R;
    RailQuote q;
    Railway before=independently();
    assert(rail_quote(pair,&q) && !memcmp(&before,&q.before,sizeof before));
    assert(q.price==rail_price(a,b) && q.price==10u+3u*q.distance+q.works && q.salvage==q.price/3u);
    assert(q.old_train==rail_service(a,b));
    if (q.old_train==2 || q.new_train==2) {
        assert(q.via<STATIONS && links[a][q.via] && links[q.via][b]);
    } else assert(q.via==NONE);
    layout(PG_LINK,pair,0);
    assert(U.opcode[0]==OP_ACTION+code && U.param[0]==pair);
    assert(U.opcode[1]==OP_BACK);
    assert(!memcmp(&old,&R,sizeof R));
    assert(campaign_act(code,pair)==OKAY);
    assert(R.turn==old.turn+1u && R.home==old.home);
    assert(lift ? R.act_value==q.salvage : R.act_cost==q.price);
    links[a][b]=links[b][a]=!lift;
    Railway after=independently();
    assert(!memcmp(&after,&q.after,sizeof after) && q.new_train==rail_service(a,b));
    assert(campaign_act(code,pair)==(lift ? BAD_SITE : ALREADY));
    assert(R.turn==old.turn+1u);
    ++changes;
}

static void fixture(void)
{
    /* Start the ordinary first repair. The test grants a capital budget
     * after signing, so every possible order can be placed in one run. */
    sim_init(0x51a7);
    house_reset();
    house_act(UI_A);
    for (unsigned i=0;i<H_FIRST_BREAK+16u && house.page==H_TOWN;++i) house_tick();
    assert(house.page==H_DISPATCH);
    house_act(UI_A);
    house_act(UI_UP);
    house_act(UI_A);
    house_act(UI_A);
    assert(house.page==H_OFFER && house.offer==REPAIR_NOTE);
    house_act(UI_A);
    house_act(UI_A);
    assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y)==P_OK);
    house_enter();
    assert(!R.looking && R.ready && R.where==HOME_PIT);
    memset(links,0,sizeof links);
    assert(rail_sane() && !rail_count() && !rail_income());
}

static void refusal(uint8_t code,uint8_t edge,uint8_t reason)
{
    R.act_good=NONE;
    R.act_cost=R.act_value=0;
    Realm old=R;
    assert(campaign_act(code,edge)==reason);
    assert(!memcmp(&R,&old,sizeof old));
}

static void reopening(void)
{
    fixture();
    RailQuote q;
    uint8_t edge=rail_pair(HOME_PIT,CITY);
    assert(!rail_quote(NONE,&q));
    assert(rail_from(NONE)==NONE && rail_to(RAIL_PAIRS)==NONE);
    assert(!rail_price(CITY,CITY) && !rail_price(NONE,0));
    assert(!rail_linked(CITY,CITY) && !rail_connected(STATIONS,0));
    assert(rail_pair(CITY,CITY)==NONE && rail_pair(HOME_PIT,NONE)==NONE);
    refusal(ACT_CONNECT,NONE,BAD_SITE);
    refusal(ACT_LIFT_LINE,edge,BAD_SITE);
    R.cash=rail_price(HOME_PIT,CITY)-1u;
    refusal(ACT_CONNECT,edge,SHORT_CASH);
    layout(PG_LINK,edge,0);
    edit(edge);
    assert(rail_income()==1 && rail_city(HOME_PIT));
    uint16_t paid=R.receipts;
    R.cash=10;
    rail_shift();
    assert(R.cash==11 && R.receipts==paid+1u);
    R.cash=65535;
    refusal(ACT_LIFT_LINE,edge,FULL);
    rail_shift();
    assert(R.cash==65535);
    /* Corrupt a spare bit and every byte of the derived component table.
     * A structurally invalid map must fail even under a fresh checksum. */
    R.rail[23]^=0x40u;
    assert(!rail_sane());
    R.rail[23]^=0x40u;
    for (unsigned i=0;i<sizeof R.rail_data;++i) {
        R.rail_data[i]^=1;
        assert(!rail_sane());
        R.rail_data[i]^=1;
    }
    assert(rail_sane());
    edit(edge);
    edit(rail_pair(HOME_PIT,PEAK));
    edit(rail_pair(PEAK,19));
    assert(rail_income()==0 && rail_service(HOME_PIT,19)==2);
    edit(rail_pair(19,CITY));
    assert(rail_income()==1 && rail_service(HOME_PIT,CITY)==3);
    edit(rail_pair(PEAK,CITY));
    assert(rail_income()==2 && rail_service(HOME_PIT,CITY)==2);
    edit(edge);
    assert(rail_income()==3 && rail_service(HOME_PIT,CITY)==1);
    assert(campaign_save()==OKAY);
    uint16_t turn=R.turn;
    uint8_t map[sizeof R.rail],table[sizeof R.rail_data];
    memcpy(map,R.rail,sizeof map);
    memcpy(table,R.rail_data,sizeof table);
    edit(edge);
    campaign_files();
    assert(campaign_restore()==OKAY);
    assert(R.turn==turn && !memcmp(map,R.rail,sizeof map) && !memcmp(table,R.rail_data,sizeof table));
    assert(rail_service(HOME_PIT,CITY)==1 && rail_income()==3 && rail_sane());
}

/* The only route out of an enterprise is lifted, while the contract
 * itself is kept. A suspended order must stay suspended on reconnection. */
static void freight(void)
{
    fixture();
    R.cash=512;
    const uint8_t n=PLACES;
    uint8_t edge=rail_pair(n,CITY);
    assert(campaign_act(ACT_TRAVEL,reach_hex(n))==OKAY);
    assert(campaign_act(ACT_EXPLORE,R.home)==OKAY);
    assert(campaign_act(ACT_CHARTER,n)==OKAY && reach_running(n) && !reach_frequency(n));
    RailQuote q;
    assert(rail_quote(edge,&q) && !q.old_orders && q.new_orders==1);
    edit(edge);
    assert(reach_frequency(n)==3);
    uint8_t stock=R.inventory[CINDER];
    assert(campaign_act(ACT_WAIT,3)==OKAY && R.inventory[CINDER]==stock+1);
    assert(rail_quote(edge,&q) && q.old_orders==1 && !q.new_orders);
    edit(edge);
    assert(!reach_frequency(n) && reach_running(n));
    stock=R.inventory[CINDER];
    assert(campaign_act(ACT_WAIT,3)==OKAY && R.inventory[CINDER]==stock);
    assert(campaign_act(ACT_SERVICE,n)==OKAY && !reach_running(n));
    assert(rail_quote(edge,&q) && !q.old_orders && !q.new_orders);
    edit(edge);
    assert(campaign_act(ACT_WAIT,3)==OKAY && R.inventory[CINDER]==stock);
    assert(campaign_act(ACT_SERVICE,n)==OKAY && reach_running(n));
    assert(campaign_act(ACT_WAIT,3)==OKAY && R.inventory[CINDER]==stock+1);
}

/* A route to another holding helps its courier. Only an uninterrupted
 * connection to the city qualifies the pit for cheaper carriage. */
static void carriage(void)
{
    const uint8_t outer=PLACES;
    uint8_t local=rail_pair(HOME_PIT,outer), trunk=rail_pair(outer,CITY);
    for (uint8_t depot=0;depot<=1;++depot) {
        fixture();
        R.cash=512;
        R.site[DEPOT_YARD].owned=depot;
        R.site[DEPOT_YARD].timer=9;
        Holding *h=&R.site[HOME_PIT];
        assert(campaign_act(ACT_WAIT,1)==OKAY && h->units);
        uint16_t cost=h->cost, gross=h->gross;
        assert(cost==(depot ? 2 : 4)+house.paid);
        assert(campaign_act(ACT_CONNECT,local)==OKAY);
        assert(h->gross==gross && h->cost==cost);
        assert(campaign_act(ACT_CONNECT,trunk)==OKAY);
        assert(h->gross==gross && h->cost==cost-1);
        assert(campaign_act(ACT_LIFT_LINE,trunk)==OKAY);
        assert(h->gross==gross && h->cost==cost);
    }
    /* The bag already on the road keeps its original arrival date.
     * The next dispatch rides the train even if the rails are lifted
     * the following shift. Check the contents and timing both ways. */
    fixture();
    R.cash=512;
    Holding *h=&R.site[HOME_PIT];
    assert(campaign_act(ACT_TRAVEL,reach_hex(outer))==OKAY);
    assert(campaign_act(ACT_WAIT,1)==OKAY && h->due==4);
    Ledger road=h->letter;
    uint16_t bag=h->bag;
    assert(bag && h->known.tick<road.tick);
    assert(campaign_act(ACT_CONNECT,local)==OKAY && campaign_delay(HOME_PIT)==2);
    assert(h->due==3 && h->bag==bag && !memcmp(&road,&h->letter,sizeof road));
    assert(campaign_act(ACT_WAIT,3)==OKAY);
    assert(!memcmp(&road,&h->known,sizeof road) && h->due==2);
    Ledger express=h->letter;
    assert(campaign_act(ACT_LIFT_LINE,local)==OKAY && campaign_delay(HOME_PIT)==4);
    assert(h->due==1 && !memcmp(&road,&h->known,sizeof road));
    assert(campaign_act(ACT_WAIT,1)==OKAY && h->due==4);
    assert(!memcmp(&express,&h->known,sizeof express));
    R.site[RELAY].owned=R.site[RELAY].rank=1;
    R.site[RELAY].timer=9;
    assert(campaign_delay(HOME_PIT)==3);
    assert(campaign_act(ACT_CONNECT,local)==OKAY && campaign_delay(HOME_PIT)==1);
}

static void directories(void)
{
    Realm save=R;
    R.turn=R.cash=65535;
    R.clock=33;
    R.crisis=1;
    for (unsigned i=0;i<STATIONS;++i) {
        layout(PG_LINES,i,0);
        assert(U.opcode[0]==OP_PLAN && U.param[0]==i);
        unsigned choices=0;
        for (uint8_t leaf=1;leaf<=3u;++leaf) {
            layout(PG_LINES,i,leaf);
            for (unsigned k=0;k<U.choices;++k) {
                uint8_t stop=choices+(choices>=i);
                assert(U.opcode[k]==PG_LINK && U.param[k]==rail_pair(i,stop));
                ++choices;
            }
        }
        assert(choices==STATIONS-1);
    }
    assert(R.rng==save.rng && !memcmp(R.rail,save.rail,sizeof R.rail));
    R=save;
}

int main(int argc,char **argv)
{
    assert(argc==1 || (argc==2 && !strcmp(argv[1],"--all")));
    geometry();
    unsigned seeds=argc==2 ? 65536u : 256u;
    prices(seeds);
    reopening();
    freight();
    carriage();
    fixture();
    for (uint8_t i=0;i<STATIONS;i+=2) edit(rail_pair(i,i+1u));
    for (uint8_t i=0;i<STATIONS;i+=2) edit(rail_pair(i,i+1u));
    assert(!rail_count());
    for (unsigned step=0;step<RAIL_PAIRS;++step) {
        edit((step*73u+41u)%RAIL_PAIRS);
        if (!(step%32u)) directories();
    }
    assert(rail_count()==190 && rail_income()==9);
    directories();
    for (unsigned step=0;step<RAIL_PAIRS;++step)
        edit((step*31u+27u)%RAIL_PAIRS);
    assert(!rail_count() && !rail_income());
    directories();
    printf("PASS railways, %u seeds, %u prices ($%u to $%u), %u network changes, "
           "%u layouts, right edge %u/160 pixels\n",seeds,paths,low,high,changes,layouts,widest);
    return 0;
}
