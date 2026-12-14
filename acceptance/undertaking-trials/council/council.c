/* ONO-166. Run native player orders and observe the receipts and signed books.
 * The acquisition route follows the strategy in the ONO-152 Chapel study. */
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "album.h"
#include "streets.h"

Album album;
int chapel_load_slots(const char *path);

enum { LIMIT_SHIFT=210, LIMIT_ORDERS=1600, CASH_GIFT=256, SALE_DAY=22 };
enum Policy { WARDEN, ESTATE, ACQUIRE, WARRANT, GUARDED };
enum Funding { LIQUIDATE, HOLD_RAW };
static const char *const policy_names[]={"warden","estate","acquire","warrant","guarded"};
static const uint16_t references[]={0x51a7,0xec1c,0xfd10,0x0045,0x66d5,0x0000,0xffff};

typedef struct {
    unsigned seed, policy, rules, gift, funding, trace;
    unsigned arrival, opening_cash, opening_receipts, opening_outlay, opening_work;
    unsigned leases, blocks, catalog, full, land_stop, work, waits_cash, waits_stock, waits_access;
    unsigned sales, raw_sold, first_sale_shift, first_sale_cash, lowest_cash, research, repairs, repair_cost, block_cost;
    unsigned tonics_bought, tonic_spend, tonics_used, offers, chapel_trips, chapel_turns, tonic_initial;
    unsigned cash_refused, stock_refused, tonic_cash, tonic_stock, tonic_refusal, chapel_stockout;
    unsigned shelf_closed, rejected_deeds, election, election_cash, election_clock, bond, summit, answers;
    unsigned orders, last_sale_check, clock_fallback, mine_fault_disagreement;
    unsigned unreported_failures, audit_delays, max_book_age, signed_working, live_working, pit_pending;
    unsigned warrant, actual_surety, stand_cash_refused;
    uint32_t signature;
    const char *stop, *deadline_blocker;
} Run;
static Run run;

typedef struct {
    unsigned shift, cash, receipts, outlay, clock, awake, owned, tonic, shelf, wards;
} Before;

static unsigned holdings(void)
{
    unsigned n=campaign_count(N_WARDS);
    for (unsigned w=0;w<WARDS;++w) n+=R.city_data[w];
    return n;
}

static unsigned catalog(void)
{
    const uint8_t stage=R.city_stage;
    unsigned n=0;
    R.city_stage=2; /* Query the mature map. Restore the live stage before any order. */
    for (unsigned c=0;c<STREET_CELLS;++c) {
        StreetQuote quote;
        street_quote(c,&quote);
        n+=quote.cost || quote.tile.id<WARDS;
    }
    R.city_stage=stage;
    return n;
}

static Before before(void)
{
    return (Before){R.turn,R.cash,R.receipts,R.expenses,R.clock,R.crisis,holdings(),
                    R.inventory[TONIC],R.supply[TONIC],campaign_count(N_WARDS)};
}

static void books(void)
{
    unsigned signed_working=0, actual_working=0, pending=0, differs=0, unreported=0;
    for (unsigned i=0;i<PITS;++i) {
        const Holding *h=&R.site[i];
        if (!h->owned) continue;
        signed_working+=h->known.fault==CLEAR;
        actual_working+=h->fault==CLEAR;
        differs+=h->fault!=h->known.fault;
        unreported+=h->fault!=CLEAR && h->known.fault==CLEAR;
        pending+=h->bag+h->remitted;
        assert(h->known.tick<=R.turn);
        if (h->due) assert(h->known.tick<=h->letter.tick && h->letter.tick<=R.turn);
        unsigned age=R.turn-h->known.tick;
        if (age>run.max_book_age) run.max_book_age=age;
    }
    run.mine_fault_disagreement+=differs!=0;
    run.unreported_failures+=unreported!=0;
    run.audit_delays+=pending!=0;
    run.signed_working=signed_working;
    run.live_working=actual_working;
    run.pit_pending=pending;
}

static unsigned order(unsigned code,unsigned arg)
{
    Before b=before();
    unsigned ward_price=code==ACT_WARD ? trial_ward_price() : 0;
    unsigned permit=R.trial_permit[RED_PIT];
    unsigned surety=code==ACT_STAND ? campaign_surety() : 0;
    assert(!R.ending && ++run.orders<LIMIT_ORDERS);
    unsigned result=campaign_act(code,arg);
    run.signature=(run.signature*UINT32_C(16777619))^
                  ((uint32_t)(code+1)<<24)^((uint32_t)(arg+1)<<16)^(result<<8)^R.turn;
    assert(R.cash+R.expenses+b.receipts==b.cash+b.outlay+R.receipts);
    if (run.trace) {
        fprintf(stderr,"%04X mask %u t%u>%u order %u/%u reply %u cash %u>%u "
                "clock %u>%u owned %u tonic %u>%u ending %u\n",
                R.seed,run.rules,b.shift,R.turn,code,arg,result,b.cash,R.cash,
                b.clock,R.clock,holdings(),b.tonic,R.inventory[TONIC],R.ending);
    }
    if (result!=OKAY) {
        assert(R.turn==b.shift && R.cash==b.cash && R.receipts==b.receipts &&
               R.expenses==b.outlay && R.clock==b.clock && holdings()==b.owned &&
               R.inventory[TONIC]==b.tonic && R.supply[TONIC]==b.shelf);
        if (run.arrival) {
            run.cash_refused+=result==SHORT_CASH;
            run.stock_refused+=result==NO_STOCK;
            run.tonic_cash+=code==ACT_BUY_GOOD && arg==TONIC && result==SHORT_CASH;
            run.tonic_stock+=code==ACT_BUY_GOOD && arg==TONIC && result==NO_STOCK;
            run.tonic_refusal+=code==ACT_WARD && result==NEED_GOODS;
            run.rejected_deeds+=code==ACT_BLOCK;
            run.stand_cash_refused+=code==ACT_STAND && result==SHORT_CASH;
        }
        return result;
    }
    if (code==ACT_WARD) {
        assert(R.where==CHAPEL && b.awake && b.clock<=28u && R.clock==b.clock+5u);
        assert(R.turn==b.shift && R.inventory[TONIC]+ward_price==b.tonic && R.expenses==b.outlay);
        ++run.offers;
        run.tonics_used+=ward_price;
    } else if (b.awake) {
        assert(R.clock+R.turn-b.shift==b.clock);
    }
    if (!b.awake && R.crisis) assert(R.clock+R.turn-R.wake_turn==28u);
    assert(R.clock<=33u);
    if (!run.arrival) {
        run.opening_work+=code==ACT_WORK;
        return result;
    }

    if (R.turn!=b.shift) books();
    if (permit!=PERMIT_DONE && R.trial_permit[RED_PIT]==PERMIT_DONE)
        assert(R.expenses-b.outlay>=23u);
    if (R.cash<run.lowest_cash) run.lowest_cash=R.cash;
    if (R.expenses-b.outlay<=b.cash && b.cash-(R.expenses-b.outlay)<run.lowest_cash)
        run.lowest_cash=b.cash-(R.expenses-b.outlay);
    if (code==ACT_WORK) ++run.work;
    if (code==ACT_BUY && arg>=DISTRICT) {
        assert(campaign_count(N_WARDS)==b.wards+1u && R.turn==b.shift);
        ++run.leases;
    }
    if (code==ACT_BLOCK) {
        assert(holdings()==b.owned+1u && street_held(arg) && R.turn==b.shift+1u);
        ++run.blocks;
        run.block_cost+=R.act_cost;
    }
    if (holdings()==run.catalog && !run.full) run.full=R.turn;
    if (code==ACT_BUY_GOOD && arg==TONIC) {
        assert(R.inventory[TONIC]==b.tonic+1u && R.supply[TONIC]+1u==b.shelf);
        ++run.tonics_bought;
        run.tonic_spend+=R.expenses-b.outlay;
    }
    if (code==ACT_REPAIR && arg>=DISTRICT) {
        ++run.repairs;
        run.repair_cost+=R.act_cost;
    }
    if (code==ACT_STUDY) run.research+=R.act_cost;
    if (code==ACT_STAND) {
        assert(R.victory && R.inventory[SEAL] && R.turn==b.shift);
        run.election=R.turn;
        run.election_cash=R.cash;
        run.election_clock=R.clock;
        run.bond=R.expenses-b.outlay;
        assert(run.bond==surety);
        run.actual_surety=(2u-run.live_working)*campaign_surety_rate();
    }
    if (code==ACT_ADVANCE) ++run.answers;
    return result;
}

static void must(unsigned code,unsigned arg)
{
    unsigned result=order(code,arg);
    if (result==OKAY) return;
    fprintf(stderr,"%04X mask %u policy %s t%u clock %u cash %u: order %u/%u refused %u\n",
            run.seed,run.rules,policy_names[run.policy],R.turn,R.clock,R.cash,code,arg,result);
    abort();
}

static int live(void)
{
    return !R.ending && R.turn<LIMIT_SHIFT;
}

static unsigned travel_quote(unsigned from,unsigned to)
{
    return campaign_turns(R.posts[from],R.posts[to]);
}

static void travel(unsigned place)
{
    unsigned expected=campaign_turns(R.home,R.posts[place]), start=R.turn;
    must(ACT_TRAVEL,R.posts[place]);
    assert(R.turn-start<=expected);
    if (!R.ending) assert(R.where==place && R.turn-start==expected);
}

static void opening_order(unsigned code,unsigned arg)
{
    for (unsigned attempts=0;attempts<30;++attempts) {
        unsigned result=order(code,arg);
        if (result==OKAY) return;
        assert(result==SHORT_CASH);
        must(ACT_WORK,0);
    }
    abort();
}

static void found(unsigned seed)
{
    sim_init(seed);
    house_reset();
    R.trial_rules=run.rules;
    assert(house.page==H_DEED && !R.ready);
    house_act(UI_A);
    for (unsigned i=0;i<H_FIRST_BREAK+16u && house.page==H_TOWN;++i) house_tick();
    assert(house.page==H_DISPATCH && !mine_sim.lift.hp && !R.ready);
    house_act(UI_A);
    house_act(UI_UP);
    house_act(UI_A);
    house_act(UI_DOWN);
    house_act(UI_A);
    assert(house.page==H_OFFER && house.offer==GROWTH_NOTE);
    house_act(UI_A);
    house_act(UI_A);
    assert(house.loan==GROWTH_NOTE && sim_repair(SHAFT_X,WORLD_SURFACE_Y)==P_OK);
    house_enter();
    assert(house.page==H_CAMPAIGN && R.ready && !R.looking && R.trial_rules==run.rules);
    must(ACT_WITHDRAW,HOME_PIT);
    opening_order(ACT_LOCAL_BUILD,HOME_PIT);
    travel(RED_PIT);
    opening_order(ACT_BUY,RED_PIT);
    if (run.policy==WARRANT) {
        unsigned officer=0;
        for (unsigned i=1;i<STAFF;++i)
            if (!R.officer[i].hired && !R.officer[i].dead &&
                campaign_ability(i,RED_PIT)>campaign_ability(officer,RED_PIT)) officer=i;
        if (!R.officer[officer].hired) opening_order(ACT_HIRE,officer);
        must(ACT_ASSIGN,RED_PIT*8u+officer+1u);
        if (TRIAL_ON(T_STEWARD)) {
            opening_order(ACT_WARRANT,RED_PIT);
            run.warrant=1;
        } else opening_order(ACT_LOCAL_BUILD,RED_PIT);
    } else opening_order(ACT_LOCAL_BUILD,RED_PIT);
}

static void start(unsigned seed,const char *save,unsigned policy,unsigned rules,unsigned gift,
                  unsigned funding,unsigned trace)
{
    memset(&run,0,sizeof run);
    run.seed=seed;
    run.policy=policy;
    run.rules=rules;
    run.gift=gift;
    run.funding=funding;
    run.trace=trace;
    run.stop="play";
    run.deadline_blocker="none";
    if (save) {
        assert(chapel_load_slots(save));
        assert(campaign_restore()==OKAY && campaign_saved_turn()==11u);
        assert(R.seed==0x51a7 && R.turn==11u && R.cash==277u && R.where==RED_PIT);
        assert(!R.trial_rules && R.site[HOME_PIT].known.fault==CLEAR && R.site[RED_PIT].known.fault==CLEAR);
        R.trial_rules=run.rules;
    } else found(seed);
    assert(campaign_count(N_PITS)==2u && !holdings());
    travel(CITY);
    run.arrival=R.turn;
    run.opening_cash=R.cash;
    run.opening_receipts=R.receipts;
    run.opening_outlay=R.expenses;
    run.tonic_initial=R.inventory[TONIC];
    R.cash+=gift;
    run.lowest_cash=R.cash;
    run.catalog=catalog();
    books();
}

static void sell_raw(void)
{
    if (run.funding==HOLD_RAW || R.turn<SALE_DAY || run.last_sale_check==R.turn) return;
    run.last_sale_check=R.turn;
    for (unsigned ware=0;ware<RAW;++ware) {
        unsigned quantity=campaign_lot_limit(ACT_SELL_GOOD,ware);
        if (!quantity) {
            run.shelf_closed+=R.inventory[ware]>0;
            continue;
        }
        unsigned cash=R.cash, receipts=R.receipts, shelf=R.supply[ware], held=R.inventory[ware];
        unsigned turn=R.turn, outlay=R.expenses, clock=R.clock;
        assert(campaign_lot(ACT_SELL_GOOD,ware,quantity)==OKAY);
        assert(R.turn==turn && R.clock==clock && R.expenses==outlay && R.cash>=cash);
        assert(R.receipts-receipts==R.cash-cash && shelf+quantity==R.supply[ware]);
        assert(held==R.inventory[ware]+quantity && ++run.orders<LIMIT_ORDERS);
        run.signature=(run.signature*UINT32_C(16777619))^
                      (UINT32_C(0xfd000000)|ware<<16|quantity<<8)^R.turn;
        unsigned gain=R.cash-cash;
        if (!run.first_sale_shift) run.first_sale_shift=R.turn;
        if (R.turn==run.first_sale_shift) run.first_sale_cash+=gain;
        run.raw_sold+=quantity;
        run.sales+=gain;
        if (run.trace)
            fprintf(stderr,"%04X t%u sell %u of raw %u shelf %u cash +%u\n",
                    R.seed,R.turn,quantity,ware,shelf,gain);
    }
}

static void wait_one(unsigned *counter)
{
    ++*counter;
    must(ACT_WAIT,1);
}

static void cash_shift(void)
{
    if (run.policy==WARDEN) must(ACT_WORK,0);
    else wait_one(&run.waits_cash);
}

static int priced(unsigned code,unsigned arg)
{
    unsigned result=order(code,arg);
    if (result==OKAY) return 1;
    assert(result==SHORT_CASH);
    cash_shift();
    return 0;
}

static void claim_workshops(unsigned count)
{
    for (unsigned w=0;w<count && live();++w) {
        while (live()) {
            sell_raw();
            unsigned result=order(ACT_BUY,DISTRICT+w);
            if (result==OKAY) break;
            assert(result==SHORT_CASH);
            must(ACT_WORK,0);
        }
    }
}

static unsigned cheapest(void)
{
    unsigned cell=NONE, price=NONE;
    for (unsigned c=0;c<STREET_CELLS;++c) {
        StreetQuote quote;
        street_quote(c,&quote);
        unsigned ward=quote.tile.ward;
        if (quote.tile.held || !quote.sides || !quote.cost || quote.cost>=price ||
            !R.site[DISTRICT+ward].owned || R.site[DISTRICT+ward].fault || !R.votes[ward]) continue;
        cell=c;
        price=quote.cost;
    }
    return cell;
}

static void tonic_market(unsigned desired,unsigned reserve)
{
    while (R.inventory[TONIC]<desired) {
        if (reserve && R.supply[TONIC] && R.cash<R.price[TONIC]+reserve) break;
        unsigned result=order(ACT_BUY_GOOD,TONIC);
        if (result==OKAY) continue;
        assert(result==NO_STOCK || result==SHORT_CASH);
        break;
    }
}

static int provisions(void)
{
    return R.inventory[SEAL] && R.inventory[COIL] && R.inventory[GLASS];
}

static void check_market(void)
{
    static const unsigned goods[]={GLASS,COIL,SEAL};
    for (unsigned i=0;i<sizeof goods/sizeof *goods;++i) {
        if (R.inventory[goods[i]]) continue;
        unsigned result=order(ACT_BUY_GOOD,goods[i]);
        assert(result==OKAY || result==NO_STOCK || result==SHORT_CASH);
    }
}

static int respite(unsigned reserve)
{
    if (run.policy==WARDEN || !R.crisis || R.clock>reserve+4u) return 0;
    unsigned outward=travel_quote(CITY,CHAPEL), back=travel_quote(CHAPEL,CITY);
    if (R.clock<=outward || R.turn+outward+back>=LIMIT_SHIFT) return 0;
    unsigned price=trial_next_ward_price();
    tonic_market(6u*price,0);
    unsigned usable=R.inventory[TONIC]/price;
    if (!usable || R.clock+5u*usable<=outward+back+reserve) {
        ++run.chapel_stockout;
        return 0;
    }
    unsigned start=R.turn, offers=run.offers;
    travel(CHAPEL);
    assert(!R.ending && trial_ward_price()==price);
    while (R.clock<=28u && R.inventory[TONIC]>=price && run.offers-offers<8u)
        must(ACT_WARD,0);
    assert(run.offers>offers && R.clock>back);
    travel(CITY);
    ++run.chapel_trips;
    run.chapel_turns+=R.turn-start;
    return 1;
}

static void record_deadline_blocker(void)
{
    static const unsigned required[]={GLASS,COIL,SEAL};
    for (unsigned i=0;i<sizeof required/sizeof *required;++i) {
        unsigned good=required[i];
        if (!R.inventory[good] && !R.supply[good]) {
            run.deadline_blocker="rite_stock";
            return;
        }
    }
    if (!R.victory && campaign_count(N_VOTES)<3u) run.deadline_blocker="votes";
    else if (!R.victory && R.cash<campaign_surety()) run.deadline_blocker="surety_cash";
    else if (!provisions()) run.deadline_blocker="rite_cash";
    else run.deadline_blocker="travel";
}

static int restore_access(void)
{
    for (unsigned w=0;w<WARDS;++w) {
        if (R.site[DISTRICT+w].fault) {
            priced(ACT_REPAIR,DISTRICT+w);
            return 1;
        }
        if (!R.votes[w]) {
            priced(ACT_CANVASS,w);
            return 1;
        }
    }
    return 0;
}

static void land(void)
{
    claim_workshops(WARDS);
    while (live()) {
        sell_raw();
        if (!R.research && !priced(ACT_STUDY,0)) continue;
        if (!live()) break;
        if (run.policy!=ACQUIRE && R.turn>=24 && !provisions()) check_market();
        if (holdings()==run.catalog) {
            run.stop="all_deeds";
            break;
        }
        if (run.policy==GUARDED && R.crisis && !R.victory && provisions() &&
            campaign_count(N_VOTES)>=3u) {
            unsigned result=order(ACT_STAND,0);
            assert(result==OKAY || result==SHORT_CASH);
        }
        unsigned reserve=run.policy==ACQUIRE ? 0 : travel_quote(CITY,PEAK)+(R.victory ? 2u : 6u);
        if (R.turn%8u==0u) tonic_market(6u*trial_next_ward_price(),50);
        if (respite(reserve)) continue;
        if (R.crisis && R.clock<=reserve) {
            run.stop="summit_window";
            ++run.clock_fallback;
            break;
        }
        if (restore_access()) continue;
        unsigned cell=cheapest();
        if (cell==NONE) wait_one(&run.waits_access);
        else priced(ACT_BLOCK,cell);
    }
    run.land_stop=R.turn;
}

static void finish(void)
{
    while (live()) {
        sell_raw();
        unsigned summit=travel_quote(CITY,PEAK);
        if (R.turn+summit+2u>LIMIT_SHIFT) {
            run.stop="study_cap";
            while (live()) must(ACT_WAIT,1);
            return;
        }
        if (R.crisis && R.clock<=summit+2u) {
            if (respite(summit+2u)) continue;
            run.stop="missed_summit";
            record_deadline_blocker();
            while (live()) must(ACT_WAIT,1);
            return;
        }
        if (!R.research && !priced(ACT_STUDY,0)) continue;
        if (run.policy==WARDEN && campaign_count(N_VOTES)<3u) {
            unsigned target=NONE;
            for (unsigned w=0;w<WARDS;++w) {
                if (!R.site[DISTRICT+w].owned || (R.votes[w]>=3u && !R.site[DISTRICT+w].fault)) continue;
                if (target==NONE || R.votes[w]>R.votes[target]) target=w;
            }
            assert(target!=NONE);
            if (R.site[DISTRICT+target].fault) priced(ACT_REPAIR,DISTRICT+target);
            else priced(ACT_CANVASS,target);
            continue;
        }
        if (!provisions()) {
            unsigned stock=run.stock_refused;
            check_market();
            if (!provisions()) {
                if (run.stock_refused>stock) wait_one(&run.waits_stock);
                else cash_shift();
                continue;
            }
        }
        if (R.victory) break;
        if (campaign_count(N_VOTES)>=3u) {
            if (!priced(ACT_STAND,0)) continue;
            break;
        }
        unsigned target=NONE;
        for (unsigned w=0;w<WARDS;++w) {
            if (!R.site[DISTRICT+w].owned || (R.votes[w]>=3u && !R.site[DISTRICT+w].fault)) continue;
            if (target==NONE || R.votes[w]>R.votes[target]) target=w;
        }
        assert(target!=NONE);
        if (R.site[DISTRICT+target].fault) priced(ACT_REPAIR,DISTRICT+target);
        else priced(ACT_CANVASS,target);
    }
    if (!live()) return;
    travel(PEAK);
    if (!live()) return;
    must(ACT_RITE,SEALED);
    run.summit=R.turn;
    while (live()) must(ACT_ADVANCE,0);
}

static void header(void)
{
    puts("seed,group,policy,rules,gift,hold_raw,arrival,opening_cash,opening_work,"
         "leases,blocks,catalog,owned,full_shift,leave_land,final_shift,wake,clock,ending,stop,"
         "cash,min_cash,income,outlay,ward_gross,ward_pending,upkeep,ward_received,pit_received,"
         "raw_sale_cash,raw_sold,first_sale_shift,first_sale_cash,raw_shelf_denials,"
         "work,wait_cash,wait_stock,wait_frontage,repair_count,repair_cost,research,"
         "tonic_bought,tonic_cost,tonic_used,tonic_held,chapel_offers,chapel_trips,chapel_turns,"
         "cash_refused,stock_refused,tonic_cash_refused,tonic_stock_refused,tonic_offer_refused,"
         "tonic_short_window,rejected_deeds,clock_fallback,election,election_cash,election_clock,bond,"
         "summit,answers,resolve,orders,order_signature,pit_fault_lag,pit_failure_lag,pit_cash_lag,"
         "max_book_age,pits_signed_working,pits_actual_working,pit_pending,permit_signed,permit_state,"
         "deadline_blocker,stand_cash_refused,bond_actual");
}

static void output(const char *group)
{
    unsigned ward_gross=0, ward_pending=0, ward_spent=0;
    for (unsigned w=0;w<WARDS;++w) {
        const Holding *h=&R.site[DISTRICT+w];
        ward_gross+=h->earned;
        ward_pending+=h->bag+h->remitted;
        ward_spent+=h->spent;
    }
    assert(ward_spent>=run.repair_cost+run.block_cost);
    unsigned upkeep=ward_spent-run.repair_cost-run.block_cost;
    assert(!upkeep || TRIAL_ON(T_ESTATE));
    assert(ward_gross>=ward_pending+upkeep);
    unsigned ward_received=ward_gross-ward_pending-upkeep;
    unsigned income=R.receipts-run.opening_receipts, outlay=R.expenses-run.opening_outlay;
    assert(income>=ward_received+run.sales+run.work*9u);
    unsigned pit_received=income-ward_received-run.sales-run.work*9u;
    unsigned owned=holdings();
    assert(owned<=run.catalog && owned==run.leases+run.blocks && street_sane());
    assert(run.opening_cash+run.gift+income==R.cash+outlay);
    assert(R.inventory[TONIC]+run.tonics_used==run.tonic_initial+run.tonics_bought);
    if (R.crisis) assert(R.turn+R.clock==R.wake_turn+28u+5u*run.offers);
    if (R.ending==SEALED) assert(run.election && run.summit && R.strength && run.answers==3u);
    if (run.policy==WARDEN) assert(!run.blocks && !run.chapel_trips && run.leases<=3u);
    assert(R.turn<=LIMIT_SHIFT);
    if (!R.ending && run.policy!=ACQUIRE) {
        assert(R.turn==LIMIT_SHIFT);
        run.stop="study_cap";
    } else if (run.policy==ACQUIRE && !strcmp(run.stop,"play")) {
        run.stop=R.ending==DEVOURED ? "clock" : "study_cap";
    }
    printf("%04X,%s,%s,%u,%u,%u,%u,%u,%u",R.seed,group,policy_names[run.policy],run.rules,run.gift,
           run.funding==HOLD_RAW,run.arrival,run.opening_cash,run.opening_work);
    printf(",%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%s",run.leases,run.blocks,run.catalog,owned,
           run.full,run.land_stop,R.turn,R.wake_turn,R.clock,R.ending,run.stop);
    printf(",%u,%u,%u,%u,%u,%u,%u,%u,%u",R.cash,run.lowest_cash,income,outlay,
           ward_gross,ward_pending,upkeep,ward_received,pit_received);
    printf(",%u,%u,%u,%u,%u",run.sales,run.raw_sold,run.first_sale_shift,run.first_sale_cash,run.shelf_closed);
    printf(",%u,%u,%u,%u,%u,%u,%u",run.work,run.waits_cash,run.waits_stock,run.waits_access,
           run.repairs,run.repair_cost,run.research);
    printf(",%u,%u,%u,%u,%u,%u,%u",run.tonics_bought,run.tonic_spend,run.tonics_used,
           R.inventory[TONIC],run.offers,run.chapel_trips,run.chapel_turns);
    printf(",%u,%u,%u,%u,%u,%u,%u,%u",run.cash_refused,run.stock_refused,run.tonic_cash,
           run.tonic_stock,run.tonic_refusal,run.chapel_stockout,run.rejected_deeds,run.clock_fallback);
    printf(",%u,%u,%u,%u,%u,%u,%u,%u,%" PRIu32,run.election,run.election_cash,run.election_clock,
           run.bond,run.summit,run.answers,R.strength,run.orders,run.signature);
    printf(",%u,%u,%u,%u,%u,%u,%u,%u,%u",run.mine_fault_disagreement,run.unreported_failures,
           run.audit_delays,run.max_book_age,run.signed_working,run.live_working,run.pit_pending,
           run.warrant,R.trial_permit[RED_PIT]);
    printf(",%s,%u,%u\n",run.deadline_blocker,run.stand_cash_refused,run.actual_surety);
}

static void play(unsigned seed,const char *save,const char *group,unsigned policy,unsigned rules,
                 unsigned gift,unsigned funding,unsigned trace)
{
    start(seed,save,policy,rules,gift,funding,trace);
    if (policy==WARDEN) claim_workshops(3);
    else land();
    if (policy!=ACQUIRE) finish();
    output(group);
}

static void series(unsigned seed,const char *save,const char *group,unsigned focused_only)
{
    for (unsigned rules=0;rules<=T_ALL;++rules) {
        if (focused_only && rules!=0 && rules!=T_CHAPEL && rules!=T_ESTATE &&
            rules!=(T_CHAPEL|T_ESTATE) && rules!=(T_ALL^T_STEWARD) && rules!=T_ALL) continue;
        play(seed,save,group,WARDEN,rules,0,LIQUIDATE,0);
        play(seed,save,group,ESTATE,rules,0,LIQUIDATE,0);
    }
    static const unsigned focused[]={0,T_CHAPEL,T_ESTATE,T_ESTATE|T_CHAPEL,T_ALL};
    for (unsigned i=0;i<sizeof focused/sizeof *focused;++i) {
        unsigned rules=focused[i];
        play(seed,save,group,ACQUIRE,rules,0,LIQUIDATE,0);
        if (rules!=0 && rules!=T_ALL) continue;
        for (unsigned policy=WARDEN;policy<=ESTATE;++policy) {
            play(seed,save,group,policy,rules,CASH_GIFT,LIQUIDATE,0);
            play(seed,save,group,policy,rules,0,HOLD_RAW,0);
        }
    }
    play(seed,save,group,GUARDED,0,0,LIQUIDATE,0);
    play(seed,save,group,GUARDED,T_ALL,0,LIQUIDATE,0);
    play(seed,save,group,GUARDED,T_ALL,CASH_GIFT,LIQUIDATE,0);
    if (!save && !focused_only) {
        play(seed,NULL,group,WARRANT,0,0,LIQUIDATE,0);
        play(seed,NULL,group,WARRANT,T_STEWARD,0,LIQUIDATE,0);
        play(seed,NULL,group,WARRANT,T_ALL^T_STEWARD,0,LIQUIDATE,0);
        play(seed,NULL,group,WARRANT,T_ALL,0,LIQUIDATE,0);
    }
}

static int distinct_reference(unsigned seed)
{
    for (unsigned i=0;i<sizeof references/sizeof *references;++i)
        if (references[i]==seed) return 0;
    return 1;
}

int main(int argc,char **argv)
{
    header();
    if (argc==8 && !strcmp(argv[1],"--trace")) {
        const char *save=strcmp(argv[7],"-") ? argv[7] : NULL;
        unsigned seed=(unsigned)strtoul(argv[2],NULL,16);
        unsigned policy=0;
        while (policy<=GUARDED && strcmp(argv[3],policy_names[policy])) ++policy;
        assert(policy<=GUARDED && (!save || seed==0x51a7));
        unsigned rules=(unsigned)strtoul(argv[4],NULL,10);
        unsigned gift=(unsigned)strtoul(argv[5],NULL,10);
        unsigned funding=(unsigned)strtoul(argv[6],NULL,10);
        assert(rules<=T_ALL && (gift==0 || gift==CASH_GIFT) && funding<=HOLD_RAW);
        play(seed,save,"trace",policy,rules,gift,funding,1);
        return 0;
    }
    assert(argc==6);
    unsigned count=(unsigned)strtoul(argv[1],NULL,10), offset=(unsigned)strtoul(argv[2],NULL,10);
    unsigned named=(unsigned)strtoul(argv[3],NULL,10);
    unsigned focused_only=(unsigned)strtoul(argv[4],NULL,10);
    if (named) {
        series(0x51a7,argv[5],"signed",focused_only);
        for (unsigned i=0;i<sizeof references/sizeof *references;++i)
            series(references[i],NULL,"named",focused_only);
    }
    for (unsigned n=0,i=0;n<offset+count;++i) {
        uint16_t seed=(uint16_t)(0x9e37u+i*40503u);
        if (!distinct_reference(seed)) continue;
        if (n>=offset) series(seed,NULL,offset ? "holdout" : "sample",focused_only);
        ++n;
    }
    return 0;
}
