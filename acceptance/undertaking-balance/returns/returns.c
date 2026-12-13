/* ONO-143. Paired campaigns using the native R8 orders and opening. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "album.h"
#include "rail.h"
#include "socket.h"
#include "streets.h"
#include "ui.h"

Album album;

enum { BARE_WAIT, BARE_WORK, ONE_WAIT, ONE_WORK, TWO_WAIT, TWO_WORK, PROPERTY, RAIL,
       MAKER, PROPERTY_CARE, MAKER_CARE, POLICIES };
enum { COMMON, CAPITAL, INPUT, MAINTENANCE, SPENDING };
enum { WORKS=DISTRICT, GALLERY_COST=23 };
static const char *const policies[]={
    "bare_wait","bare_work","one_wait","one_work","two_wait","two_work","property","rail","glass",
    "property_maintained","glass_maintained"
};
static const unsigned horizons[]={12,24,48};
static const uint16_t reference[]={0x51a7u,0xec1cu,0xfd10u,0x0045u,0x66d5u,0x0000u,0xffffu};

typedef struct {
    int earned, spent, till, letter, remitted, ore;
} Account;

typedef struct {
    uint16_t cash, receipts, expenses, turn, extracted;
    uint8_t stock[GOODS];
    Account account[TITLES];
} Snapshot;

typedef struct {
    unsigned limit, policy, work, orders, refusals, short_cash, closed, waiting, jobs, rides, plot_orders;
    unsigned brought[PITS], draws[PITS], rent, fare, wages, sale, spend[SPENDING];
    unsigned ticks, start_cash, signed_balance, drum, installation, cash_after_repair;
    unsigned home_gallery, red_lease, red_gallery, red_ready, city_arrival;
    unsigned project_ready, payback, sold_glass, batches, raw_from_stock, raw_stock_offer, rail_saved;
} Trial;

static Trial trial;
static int trace;

static void check_recovery(void)
{
    if (trial.project_ready==NONE || trial.payback!=NONE) return;
    unsigned receipts;
    switch (trial.policy) {
    case TWO_WAIT: case TWO_WORK: receipts=trial.brought[RED_PIT]; break;
    case RAIL: receipts=trial.fare; break;
    case PROPERTY: case PROPERTY_CARE: receipts=trial.rent; break;
    case MAKER: case MAKER_CARE: receipts=trial.rent+trial.sale; break;
    default: return;
    }
    if (receipts>=trial.spend[CAPITAL]+trial.spend[INPUT]+trial.spend[MAINTENANCE]) trial.payback=R.turn;
}

static const SimState *engine(unsigned id)
{
    return id==R.active ? &mine_sim : &K[id].sim;
}

/* Count every installed face's stock so an outage doesn't make ore vanish. */
static int installed_stock(unsigned id)
{
    const SimState *s=engine(id);
    int ore=0;
    for (unsigned i=0;i<s->machine_count;++i) {
        const SimMachine *m=&s->machines[i];
        if (m->kind!=B_DRILL && m->kind!=B_HEAVY_DRILL) continue;
        uint8_t n=id==R.active ? world_terrain_cells[m->y+1u][m->x] : K[id].terrain[m->y+1u][m->x];
        if (n<128u) ore+=n;
    }
    return ore;
}

static Snapshot snapshot(void)
{
    Snapshot s={.cash=R.cash,.receipts=R.receipts,.expenses=R.expenses,.turn=R.turn,.extracted=R.extracted};
    memcpy(s.stock,R.inventory,sizeof s.stock);
    for (unsigned id=0;id<TITLES;++id) {
        const Holding *h=&R.site[id];
        if (!h->owned) continue;
        assert(h->due || !h->bag);
        Account *a=&s.account[id];
        a->earned=h->earned;
        a->spent=h->spent;
        a->letter=h->bag;
        a->remitted=h->remitted;
        if (id<PITS) {
            a->till=engine(id)->cash;
            a->ore=installed_stock(id);
            assert(!engine(id)->debt);
        }
    }
    return s;
}

static void open_house(uint16_t seed)
{
    sim_init(seed);
    trial.start_cash=mine_sim.cash;
    house_reset();
    house_act(UI_A);
    for (unsigned i=0;i<H_FIRST_BREAK+16u && house.page==H_TOWN;++i) house_tick();
    assert(house.page==H_DISPATCH && house.incident==H_FIRST_BREAK && !mine_sim.lift.hp);
    trial.ticks=mine_sim.tick;
    trial.drum=house.drum;
    house_act(UI_A);
    house_act(UI_UP);
    house_act(UI_A);
    house_act(UI_DOWN);
    house_act(UI_A);
    assert(house.page==H_OFFER && house.offer==GROWTH_NOTE);
    house_act(UI_A);
    assert(house.page==H_SIGNED);
    trial.signed_balance=house.balance;
    house_act(UI_A);
    unsigned cash=mine_sim.cash;
    trial.installation=sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y);
    assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y)==P_OK);
    assert(mine_sim.cash+trial.installation==cash);
    trial.cash_after_repair=mine_sim.cash;
    house_enter();
    assert(R.ready && !R.looking && R.seed==seed && !R.turn && !R.cash && R.where==HOME_PIT);
}

static unsigned order(uint8_t code,uint8_t arg,unsigned category)
{
    Snapshot before=snapshot();
    unsigned result=campaign_act(code,arg);
    Snapshot after=snapshot();
    unsigned elapsed=after.turn-before.turn;
    unsigned paid=after.expenses-before.expenses;
    unsigned received=after.receipts-before.receipts;
    if (trace)
        fprintf(stderr,"%04X shift %u->%u place %u order %u/%u response %u house %u out %u in %u\n",
            R.seed,before.turn,after.turn,R.where,code,arg,result,R.cash,paid,received);
    ++trial.orders;

    if (result!=OKAY) {
        assert(!elapsed && !paid && !received && before.cash==after.cash);
        assert(before.extracted==after.extracted && !memcmp(before.stock,after.stock,sizeof before.stock));
        ++trial.refusals;
        trial.short_cash+=result==SHORT_CASH;
        trial.closed+=result==CLOSED;
        return result;
    }
    assert(after.turn<=trial.limit && paid==R.act_cost);
    assert((int)after.cash==(int)before.cash+(int)received-(int)paid);
    unsigned expected=(code==ACT_WORK || code==ACT_SELL_GOOD) ? R.act_value : 0;
    unsigned fare=rail_income()*elapsed;
    expected+=fare;
    trial.fare+=fare;
    trial.spend[category]+=paid;
    switch (code) {
    case ACT_WAIT: assert(elapsed==1); ++trial.waiting; break;
    case ACT_WORK: assert(elapsed==1); ++trial.jobs; trial.wages+=R.act_value; break;
    case ACT_TRAVEL: trial.rides+=elapsed; break;
    case ACT_BLOCK: assert(elapsed==1); ++trial.plot_orders; break;
    case ACT_CANVASS: assert(elapsed==1); ++trial.plot_orders; break;
    case ACT_SELL_GOOD: trial.sale+=R.act_value; ++trial.sold_glass; break;
    default: break;
    }

    int used_ore=0;
    for (unsigned i=0;i<TITLES;++i) {
        Account a=before.account[i], b=after.account[i];
        int delivered=b.earned-a.earned+a.letter+a.remitted-b.letter-b.remitted;
        if (i<PITS) {
            int drew=code==ACT_WITHDRAW && arg==i ? a.till-b.till : 0;
            delivered-=b.spent-a.spent;
            delivered+=a.till-b.till-drew;
            if (code==ACT_BUY && arg==i) delivered+=SHIFT_RESERVE;
            if (code==ACT_REPAIR && arg==i) delivered+=paid;
            assert(drew>=0 && delivered>=0);
            expected+=drew;
            trial.draws[i]+=drew;
            trial.brought[i]+=delivered;
            used_ore+=a.ore-b.ore;
        } else {
            assert(delivered>=0);
            trial.rent+=delivered;
        }
        expected+=delivered;
    }
    if (code==ACT_LOCAL_BUILD || (code==ACT_BUY && arg<PITS)) {
        assert(after.extracted==before.extracted && used_ore<0);
    } else {
        assert(used_ore==after.extracted-before.extracted);
    }
    assert(expected==received);

    if (code==ACT_MAKE) {
        unsigned left=campaign_supplies(GLASS,0), right=campaign_supplies(GLASS,1);
        assert(arg==0 && after.stock[left]+1==before.stock[left] && after.stock[right]+1==before.stock[right]);
        assert(after.stock[GLASS]==before.stock[GLASS]+2);
        ++trial.batches;
    } else if (code==ACT_FIT || code==ACT_SELL_GOOD) {
        assert(after.stock[GLASS]+1==before.stock[GLASS]);
    } else if (code==ACT_BUY_GOOD) {
        assert(after.stock[arg]==before.stock[arg]+1);
    }
    check_recovery();
    return OKAY;
}

static void idle(void)
{
    assert(R.turn<trial.limit && !R.ending);
    assert(order(trial.work ? ACT_WORK : ACT_WAIT,trial.work ? 0 : 1,COMMON)==OKAY);
}

/* First try the displayed order. A refused quote consumes neither cash
 * nor time. While it remains unaffordable, take a shift without retrying. */
static int fund(uint8_t code,uint8_t arg,unsigned quote,unsigned category)
{
    if (code==ACT_CONNECT && R.turn==trial.limit) return 0;
    unsigned result=order(code,arg,category);
    if (result!=SHORT_CASH) return result==OKAY;
    while (R.cash<quote && R.turn<trial.limit) idle();
    if (R.cash<quote || (code==ACT_CONNECT && R.turn==trial.limit)) return 0;
    return order(code,arg,category)==OKAY;
}

static int ride(unsigned place)
{
    uint8_t dest=R.posts[place];
    unsigned length=campaign_turns(R.home,dest);
    if (R.turn+length>trial.limit) return 0;
    unsigned before=R.turn;
    assert(order(ACT_TRAVEL,dest,COMMON)==OKAY && R.where==place && R.home==dest);
    assert(R.turn==before+length);
    if (place==CITY) trial.city_arrival=R.turn;
    return 1;
}

static int prepare_home(void)
{
    if (!fund(ACT_LOCAL_BUILD,HOME_PIT,GALLERY_COST,COMMON)) return 0;
    assert(campaign_east_drill() && campaign_yield(HOME_PIT)>=2);
    trial.home_gallery=R.turn;
    if (!fund(ACT_HIRE,0,R.officer[0].cost,COMMON)) return 0;
    assert(order(ACT_ASSIGN,1,COMMON)==OKAY);
    return 1;
}

static unsigned steward(void)
{
    unsigned best=1;
    for (unsigned i=2;i<STAFF;++i)
        if (campaign_ability(i,RED_PIT)>campaign_ability(best,RED_PIT) ||
            (campaign_ability(i,RED_PIT)==campaign_ability(best,RED_PIT) &&
             R.officer[i].cost<R.officer[best].cost)) best=i;
    return best;
}

static int prepare_red(void)
{
    if (!ride(RED_PIT) || !fund(ACT_BUY,RED_PIT,campaign_price(RED_PIT),CAPITAL)) return 0;
    trial.red_lease=R.turn;
    if (!fund(ACT_LOCAL_BUILD,RED_PIT,GALLERY_COST,CAPITAL)) return 0;
    assert(campaign_east_drill() && campaign_yield(RED_PIT)>=2);
    trial.red_gallery=R.turn;
    unsigned o=steward();
    if (!fund(ACT_HIRE,o,R.officer[o].cost,CAPITAL)) return 0;
    assert(order(ACT_ASSIGN,(RED_PIT<<3)|(o+1),CAPITAL)==OKAY);
    trial.red_ready=R.turn;
    if (R.site[RED_PIT].known.fault && R.site[RED_PIT].known.fault!=DRY &&
        !fund(ACT_REPAIR,RED_PIT,campaign_bill(RED_PIT),MAINTENANCE)) return 0;
    trial.project_ready=R.turn;
    check_recovery();
    return 1;
}

static unsigned cheap_plot(unsigned *cost)
{
    unsigned best=NONE;
    *cost=NONE;
    for (unsigned cell=0;cell<STREET_CELLS;++cell) {
        if (street_ward(cell)!=0) continue;
        StreetQuote q;
        street_quote(cell,&q);
        if (q.tile.held || !q.sides || !q.cost || q.cost>=*cost) continue;
        best=cell;
        *cost=q.cost;
    }
    return best;
}

/* These two city policies keep the owner in Saint Orra. Repairs do not
 * run the clock, but restoring lost support by canvassing takes a shift. */
static int care_shop(int support)
{
    if (R.site[WORKS].known.fault) {
        if (R.cash<campaign_bill(WORKS)) return 0;
        assert(order(ACT_REPAIR,WORKS,MAINTENANCE)==OKAY);
    }
    if (support && !R.votes[0]) {
        if (R.cash<campaign_canvass_price(0) || R.turn==trial.limit) return 0;
        assert(order(ACT_CANVASS,0,MAINTENANCE)==OKAY);
        if (!R.votes[0] || R.site[WORKS].known.fault) return 0;
    }
    return 1;
}

static int buy_plot(int maintained)
{
    int refused=0;
    while (R.turn<trial.limit) {
        if (maintained) {
            if (!care_shop(1)) {
                if (R.turn<trial.limit) idle();
                continue;
            }
            if (R.turn==trial.limit) return 0;
        }
        unsigned cost,cell=cheap_plot(&cost);
        if (cell==NONE) return 0;
        if (!refused || R.cash>=cost || !R.votes[0] || R.site[WORKS].known.fault) {
            unsigned result=order(ACT_BLOCK,cell,CAPITAL);
            if (result!=SHORT_CASH) return result==OKAY;
            refused=1;
        }
        idle();
    }
    return 0;
}

static void property(int maintained)
{
    if (!fund(ACT_BUY,WORKS,campaign_price(WORKS),CAPITAL) ||
        !buy_plot(maintained) || !buy_plot(maintained)) return;
    assert(street_sane());
    trial.project_ready=R.turn;
    check_recovery();
    if (maintained) while (R.turn<trial.limit) {
        care_shop(1);
        if (R.turn<trial.limit) idle();
    }
}

static int railway(void)
{
    uint8_t pair=rail_pair(HOME_PIT,CITY);
    RailQuote q;
    assert(rail_quote(pair,&q) && q.price && q.after.fares==1);
    unsigned road=campaign_turns(R.posts[HOME_PIT],R.posts[CITY]);
    if (!fund(ACT_CONNECT,pair,q.price,CAPITAL)) return 0;
    assert(rail_sane());
    trial.project_ready=R.turn;
    trial.rail_saved=road-campaign_turns(R.posts[HOME_PIT],R.posts[CITY]);
    check_recovery();
    return 1;
}

static int fit_glass(int maintained)
{
    /* Glass appears on the public Exchange after the market matures. */
    while ((!R.supply[GLASS] || R.cash<R.price[GLASS]+16u) && R.turn<trial.limit) {
        if (R.site[WORKS].known.fault && (!maintained || !care_shop(0))) break;
        idle();
    }
    if (!R.supply[GLASS] || R.cash<R.price[GLASS]+16u || R.site[WORKS].known.fault) return 0;
    assert(order(ACT_BUY_GOOD,GLASS,CAPITAL)==OKAY);
    assert(order(ACT_FIT,TWIN_MOULD,CAPITAL)==OKAY);
    trial.project_ready=R.turn;
    check_recovery();
    return 1;
}

static void glass(int maintained)
{
    if (!fund(ACT_BUY,WORKS,campaign_price(WORKS),CAPITAL) || !fit_glass(maintained)) return;
    uint8_t left=campaign_supplies(GLASS,0),right=campaign_supplies(GLASS,1);
    while (R.turn<trial.limit) {
        if (R.site[WORKS].known.fault) {
            if (!maintained) break;
            if (!care_shop(0)) { idle(); continue; }
        }
        unsigned cost=(!R.inventory[left] ? R.price[left] : 0)+(!R.inventory[right] ? R.price[right] : 0);
        if (R.cash>=cost && (R.inventory[left] || R.supply[left]) && (R.inventory[right] || R.supply[right]) &&
            2u*campaign_offer(GLASS)>cost && R.supply[GLASS]<=97u) {
            if (!R.inventory[left]) assert(order(ACT_BUY_GOOD,left,INPUT)==OKAY);
            else {
                ++trial.raw_from_stock;
                trial.raw_stock_offer+=campaign_offer(left);
            }
            if (!R.inventory[right]) assert(order(ACT_BUY_GOOD,right,INPUT)==OKAY);
            else {
                ++trial.raw_from_stock;
                trial.raw_stock_offer+=campaign_offer(right);
            }
            assert(order(ACT_MAKE,0,INPUT)==OKAY);
            assert(order(ACT_SELL_GOOD,GLASS,INPUT)==OKAY);
            assert(order(ACT_SELL_GOOD,GLASS,INPUT)==OKAY);
        }
        idle();
    }
}

static void setup(unsigned policy)
{
    assert(order(ACT_WITHDRAW,HOME_PIT,COMMON)==OKAY);
    if (policy>=ONE_WAIT && !prepare_home()) return;
    if ((policy==TWO_WAIT || policy==TWO_WORK) && !prepare_red()) return;
    if (policy==RAIL && !railway()) return;
    if (!ride(CITY)) return;
    if (policy==PROPERTY || policy==PROPERTY_CARE) property(policy==PROPERTY_CARE);
    else if (policy==MAKER || policy==MAKER_CARE) glass(policy==MAKER_CARE);
}

typedef struct {
    const char *status;
    unsigned leases, plots, spend, elapsed, receipts;
} Probe;

/* A purchase probe spends the checkpoint purse on a separate continuation.
 * The experiment's own counters and checkpoint are already captured. */
static Probe town_probe(void)
{
    Probe p={.status="away"};
    if (R.where!=CITY) return p;
    unsigned before=R.turn,spend=R.expenses,cash=R.cash,receipts=R.receipts;
    p.status="ok";
    for (unsigned id=DISTRICT;id<DISTRICT+3u;++id) {
        if (!R.site[id].owned) {
            unsigned price=campaign_price(id), funds=R.cash;
            unsigned why=campaign_act(ACT_BUY,id);
            if (trace) fprintf(stderr,"probe shift %u lease %u response %u cash %u\n",R.turn,id,why,R.cash);
            if (why!=OKAY) {
                assert(why==SHORT_CASH);
                p.status="lease_cash";
                break;
            }
            assert(R.act_cost==price && R.cash==funds-price && R.turn==before);
        }
        ++p.leases;
    }
    p.plots=R.city_data[0];
    while (p.leases==3u && p.plots<4u) {
        unsigned cost,cell=cheap_plot(&cost);
        if (cell==NONE) {
            p.status="no_plot";
            break;
        }
        unsigned why=campaign_act(ACT_BLOCK,cell);
        if (trace) fprintf(stderr,"probe shift %u plot %u response %u cash %u\n",R.turn,cell,why,R.cash);
        if (why!=OKAY) {
            assert(why==CLOSED || why==SHORT_CASH);
            if (why==SHORT_CASH) p.status="plot_cash";
            else if (R.site[WORKS].known.fault) p.status="plot_fault";
            else {
                assert(!R.votes[0]);
                p.status="plot_support";
            }
            break;
        }
        assert(R.act_cost==cost && street_held(cell) && street_sane());
        ++p.plots;
    }
    p.spend=R.expenses-spend;
    p.elapsed=R.turn-before;
    p.receipts=R.receipts-receipts;
    assert(R.cash+p.spend==cash+p.receipts);
    return p;
}

static void run(uint16_t seed,unsigned policy,unsigned horizon)
{
    trial=(Trial){.limit=horizon,.policy=policy,.work=(policy==BARE_WORK || policy==ONE_WORK || policy==TWO_WORK),
        .home_gallery=NONE,.red_lease=NONE,.red_gallery=NONE,.red_ready=NONE,.city_arrival=NONE,
        .project_ready=NONE,.payback=NONE};
    open_house(seed);
    setup(policy);
    while (R.turn<trial.limit) idle();
    assert(R.turn==trial.rides+trial.waiting+trial.jobs+(policy==RAIL && rail_count())+trial.plot_orders);
    unsigned spends=0;
    for (unsigned i=0;i<SPENDING;++i) spends+=trial.spend[i];
    assert(spends==R.expenses);
    assert(trial.brought[0]+trial.brought[1]+trial.draws[0]+trial.draws[1]+trial.rent+
        trial.fare+trial.wages+trial.sale==R.receipts);
    assert(R.cash+spends==R.receipts);

    unsigned cash=R.cash, due=house.balance, creditor=house.paid, plots=R.city_data[0], wards=campaign_count(N_WARDS);
    unsigned support=R.votes[0], ward_fault=R.site[WORKS].fault, extracted=R.extracted;
    unsigned raws=R.inventory[CINDER]+R.inventory[SALT]+R.inventory[ICHOR];
    unsigned road_price=rail_price(HOME_PIT,CITY);
    unsigned lease_price=campaign_price(DISTRICT), basket=lease_price+campaign_price(DISTRICT+1)+campaign_price(DISTRICT+2);
    unsigned home_fault=R.site[HOME_PIT].fault,red_fault=R.site[RED_PIT].fault;
    Snapshot ledger=snapshot();
    Probe p=town_probe();
    printf("%04X,%s,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u",seed,policies[policy],horizon,trial.ticks,
        trial.start_cash,trial.signed_balance,trial.drum,trial.installation,trial.cash_after_repair,cash,due,creditor);
    printf(",%u,%u,%u,%u,%u,%u,%u,%u,%u",trial.home_gallery,trial.red_lease,trial.red_gallery,
        trial.red_ready,trial.city_arrival,trial.project_ready,trial.orders,trial.refusals,trial.short_cash);
    printf(",%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u",trial.closed,trial.rides,trial.waiting,trial.jobs,
        extracted,trial.wages,trial.rent,trial.fare,trial.sale,trial.sold_glass,trial.batches,trial.raw_from_stock,raws,
        trial.rail_saved);
    printf(",%u,%u,%u,%u,%u,%u,%u,%u,%u,%u",trial.spend[COMMON],trial.spend[CAPITAL],trial.spend[INPUT],
        trial.spend[MAINTENANCE],plots,wards,support,ward_fault,road_price,lease_price);
    printf(",%u,%u,%u,%s,%u,%u,%u,%u,%u",basket,trial.payback,trial.raw_stock_offer,p.status,p.leases,
        p.plots,p.spend,p.elapsed,p.receipts);
    for (unsigned i=0;i<2;++i) {
        Account a=ledger.account[i];
        printf(",%u,%u,%d,%d,%d,%d,%d,%d,%u",trial.brought[i],trial.draws[i],a.earned,a.spent,a.till,
            a.letter,a.remitted,a.ore,i ? red_fault : home_fault);
    }
    putchar('\n');
}

int main(int argc,char **argv)
{
    if (argc<2 || argc>4) return 2;
    unsigned seeds=0,only=POLICIES;
    uint16_t replay=0;
    char *end;
    if (!strcmp(argv[1],"--trace")) {
        if (argc!=4) return 2;
        unsigned long deed=strtoul(argv[2],&end,16);
        if (*end || deed>65535u) return 2;
        replay=(uint16_t)deed;
        for (unsigned i=0;i<POLICIES;++i)
            if (!strcmp(argv[3],policies[i])) only=i;
        if (only==POLICIES) return 2;
        trace=1;
    } else {
        if (argc!=2) return 2;
        unsigned long n=strtoul(argv[1],&end,10);
        if (*end || n<7u || n>65536u) return 2;
        seeds=(unsigned)n;
    }
    puts("seed,policy,shift,opening_ticks,start_till,signed_balance,drum,installation,repaired_till,house_cash,note_due,"
        "note_paid,home_gallery,red_lease,red_gallery,red_ready,city_arrival,project_ready,orders,refused,short_cash,closed,"
        "travel,wait,jobs,extracted,wages,rent,fares,glass_sales,glass_sold,batches,raw_used_from_stock,raw_held,rail_saved,"
        "common_capital,branch_capital,input_cost,maintenance,plots,wards,support,ward_fault,rail_quote,lease_quote,"
        "three_lease_quote,payback,raw_stock_offer,probe_status,probe_leases,probe_plots,probe_cost,probe_shifts,probe_receipts,"
        "home_delivered,home_drawn,home_gross,home_spent,home_till,home_bag,home_remit,home_stock,home_fault,"
        "red_delivered,red_drawn,red_gross,red_spent,red_till,red_bag,red_remit,red_stock,red_fault");
    if (trace) {
        for (unsigned h=0;h<sizeof horizons/sizeof *horizons;++h) run(replay,only,horizons[h]);
        return ferror(stdout);
    }
    for (unsigned i=0;i<seeds;++i) {
        uint16_t seed;
        if (seeds==65536u) seed=(uint16_t)i;
        else if (i<sizeof reference/sizeof *reference) seed=reference[i];
        else {
            static unsigned next;
            int duplicate;
            do {
                seed=(uint16_t)(0x51a7u+40503u*next++);
                duplicate=0;
                for (unsigned j=0;j<sizeof reference/sizeof *reference;++j) duplicate|=seed==reference[j];
            } while (duplicate);
        }
        for (unsigned p=0;p<POLICIES;++p)
            for (unsigned h=0;h<sizeof horizons/sizeof *horizons;++h) run(seed,p,horizons[h]);
    }
    return ferror(stdout);
}
