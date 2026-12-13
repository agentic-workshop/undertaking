/* ONO-152. Player orders against the pinned R8 host model. */
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "album.h"
#include "streets.h"

Album album;

enum Policy { NO_CHAPEL, REPEAT, TWO, ESCALATING };
static const char *const policies[]={"none","repeat","two","escalating"};
static const uint16_t references[]={0x51a7,0xec1c,0xfd10,0x0045,0x66d5,0x0000,0xffff};
enum { SHIFT_LIMIT=210, ORDER_LIMIT=1200, PREPARED_CASH=256 };
static const char *stop;

static struct {
    unsigned policy, gift, rent_percent, trace, started;
    unsigned arrival, opening_cash, opening_receipts, opening_outlay, opening_work;
    unsigned catalog, owned, full_shift, half_shift;
    unsigned town_work, cash_refused, stock_refused, tonic_cash, tonic_stock;
    unsigned waits_finance, waits_stock, waits_access, works_price, land_price, market_other, study;
    unsigned repairs, repair_price, canvasses, canvass_price, closed_ward_observations;
    unsigned mine_receipts, rent_due, rent_received, rent_carry, min_cash, peak_rent;
    unsigned tonic_bought, tonic_price, tonic_used, chapel_gifts, chapel_trips, chapel_travel;
    unsigned peak_clock, election, election_clock, bond, summit, orders, hashes;
    unsigned offerings, resolve_start, left_turn;
} run;

#ifdef CHAPEL_RENT_HOOK
/* Called only at delivery. The percentage changes only spendable ward
 * envelopes. Written reports, market stock and the ward engine stay native. */
void chapel_receipt(uint8_t id,uint16_t amount)
{
    if (run.started && id<PITS) run.mine_receipts+=amount;
    if (run.started && id>=DISTRICT) {
        run.rent_due+=amount;
        unsigned share=amount*run.rent_percent+run.rent_carry;
        run.rent_carry=share%100u;
        amount=share/100u;
        run.rent_received+=amount;
    }
    campaign_gain(amount);
}
#endif

#ifdef CHAPEL_ARCHIVE
int chapel_load_slots(const char *path);
#endif

static unsigned holdings(void)
{
    unsigned n=campaign_count(N_WARDS);
    for (unsigned w=0;w<WARDS;++w) n+=R.city_data[w];
    return n;
}

static unsigned maturity(void)
{
    const uint8_t stage=R.city_stage;
    unsigned count=0;
    R.city_stage=2; /* Read mature prices, then restore the live map. */
    for (unsigned i=0;i<STREET_CELLS;++i) {
        StreetQuote q;
        street_quote(i,&q);
        if (q.cost || q.tile.id<WARDS) ++count;
    }
    R.city_stage=stage;
    return count;
}

static unsigned action(unsigned code,unsigned arg)
{
    unsigned turn=R.turn,cash=R.cash,income=R.receipts,outlay=R.expenses;
    unsigned clock=R.clock,wake=R.crisis, tonic=R.inventory[TONIC], supply=R.supply[TONIC];
    unsigned owned=holdings();
    assert(!R.ending && ++run.orders<ORDER_LIMIT);
    unsigned result=campaign_act(code,arg);
    run.hashes=run.hashes*16777619u^((code+1u)<<24)^((arg+1u)<<16)^(result<<8)^R.turn;
    assert(R.cash+R.expenses+income==cash+outlay+R.receipts);
    if (run.trace) {
        fprintf(stderr,"%04X t%u>%u %u/%u result %u cash %u>%u earned %u spent %u "
                "clock %u>%u parcels %u tonic %u>%u of %u end %u\n",
                R.seed,turn,R.turn,code,arg,result,cash,R.cash,R.receipts-income,R.expenses-outlay,
                clock,R.clock,holdings(),tonic,R.inventory[TONIC],supply,R.ending);
    }
    if (result!=OKAY) {
        assert(R.turn==turn && R.clock==clock && R.cash==cash && R.receipts==income &&
               R.expenses==outlay && holdings()==owned && R.inventory[TONIC]==tonic &&
               R.supply[TONIC]==supply);
        if (run.started) {
            run.cash_refused+=result==SHORT_CASH;
            run.stock_refused+=result==NO_STOCK;
            if (code==ACT_BUY_GOOD && arg==TONIC) {
                run.tonic_cash+=result==SHORT_CASH;
                run.tonic_stock+=result==NO_STOCK;
            }
        }
        return result;
    }
    if (wake && code!=ACT_WARD)
        assert(R.clock+R.turn-turn==clock);
    if (!wake && R.crisis) assert(R.clock+R.turn-R.wake_turn==28u);
    if (R.clock>run.peak_clock) run.peak_clock=R.clock;
    assert(R.clock<=33u);
    if (!run.started) {
        run.opening_work+=code==ACT_WORK;
        return result;
    }
    if (R.cash<run.min_cash) run.min_cash=R.cash;
    if (R.expenses-outlay<=cash && cash-(R.expenses-outlay)<run.min_cash)
        run.min_cash=cash-(R.expenses-outlay);
    unsigned rent=0;
    for (unsigned w=0;w<WARDS;++w) {
        if (R.site[DISTRICT+w].owned && R.site[DISTRICT+w].fault && R.turn>turn)
            ++run.closed_ward_observations;
        rent+=street_rent(w);
    }
    if (rent>run.peak_rent) run.peak_rent=rent;
    unsigned cost=R.expenses-outlay;
    if (code==ACT_BLOCK) {
        assert(R.turn==turn+1u && holdings()==owned+1u && street_held(arg));
        run.land_price+=cost;
    }
    if (code==ACT_BUY) {
        assert(arg>=DISTRICT && R.turn==turn && holdings()==owned+1u);
        run.works_price+=cost;
    }
    if (code==ACT_REPAIR) {
        ++run.repairs;
        run.repair_price+=cost;
    }
    if (code==ACT_CANVASS) {
        ++run.canvasses;
        run.canvass_price+=cost;
    }
    if (code==ACT_STUDY) run.study+=cost;
    if (code==ACT_BUY_GOOD && arg!=TONIC) run.market_other+=cost;
    if (code==ACT_BUY_GOOD && arg==TONIC) {
        assert(R.turn==turn && R.inventory[TONIC]==tonic+1u && R.supply[TONIC]+1u==supply);
        run.tonic_price+=cost;
        ++run.tonic_bought;
    }
    if (code==ACT_WORK) ++run.town_work;
    if (code==ACT_STAND) {
        assert(R.victory && R.turn==turn && R.inventory[SEAL]);
        run.election=R.turn;
        run.election_clock=R.clock;
        run.bond=cost;
    }
    if (code==ACT_WARD) {
        assert(R.where==CHAPEL && wake && clock<=28u && R.clock==clock+5u &&
               R.turn==turn && R.inventory[TONIC]+1u==tonic && !cost);
        ++run.chapel_gifts;
        ++run.tonic_used;
    }
    if (code==ACT_ADVANCE && arg==0) ++run.offerings;
    if (holdings()>run.catalog/2u && !run.half_shift) run.half_shift=R.turn;
    if (holdings()==run.catalog && !run.full_shift) run.full_shift=R.turn;
    return result;
}

static void must(unsigned code,unsigned arg)
{
    unsigned result=action(code,arg);
    if (result==OKAY) return;
    fprintf(stderr,"%04X shift %u cash %u clock %u order %u/%u refused %u\n",
            R.seed,R.turn,R.cash,R.clock,code,arg,result);
    abort();
}

static int live(void)
{
    return !R.ending && R.turn<SHIFT_LIMIT;
}

static unsigned turns(unsigned from,unsigned to)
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
    for (unsigned i=0;i<30u;++i) {
        unsigned result=action(code,arg);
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
    assert(house.page==H_CAMPAIGN && R.ready && !R.looking);
    must(ACT_WITHDRAW,HOME_PIT);
    opening_order(ACT_LOCAL_BUILD,HOME_PIT);
    travel(RED_PIT);
    opening_order(ACT_BUY,RED_PIT);
    opening_order(ACT_LOCAL_BUILD,RED_PIT);
}

static void start(unsigned seed,const char *save,unsigned policy,unsigned gift,unsigned rent,unsigned trace)
{
    stop="purchase";
    memset(&run,0,sizeof run);
    run.policy=policy;
    run.gift=gift;
    run.rent_percent=rent;
    run.trace=trace;
    if (save) {
#ifdef CHAPEL_ARCHIVE
        assert(chapel_load_slots(save));
        assert(campaign_restore()==OKAY && campaign_saved_turn()==11u);
        assert(R.seed==0x51a7 && R.turn==11u && R.cash==277u && R.where==RED_PIT);
        assert(R.site[0].known.fault==CLEAR && R.site[1].known.fault==CLEAR);
#else
        abort();
#endif
    } else found(seed);
    assert(campaign_count(N_PITS)==2u && holdings()==0u);
    travel(CITY);
    run.arrival=R.turn;
    run.opening_cash=R.cash;
    run.opening_receipts=R.receipts;
    run.opening_outlay=R.expenses;
    R.cash+=gift; /* Prepared purse only. Leave all campaign receipts native. */
    run.min_cash=R.cash;
    run.catalog=maturity();
    run.started=1;
}

static void fund_wait(unsigned *counter)
{
    ++*counter;
    must(ACT_WAIT,1);
}

static int priced(unsigned code,unsigned arg)
{
    unsigned result=action(code,arg);
    if (result==OKAY) return 1;
    assert(result==SHORT_CASH);
    fund_wait(&run.waits_finance);
    return 0;
}

static void claim_workshops(void)
{
    for (unsigned w=0;w<WARDS && live();++w) {
        while (live()) {
            unsigned result=action(ACT_BUY,DISTRICT+w);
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
        StreetQuote q;
        street_quote(c,&q);
        const unsigned w=q.tile.ward;
        if (q.tile.held || !q.sides || !q.cost || q.cost>=price ||
            !R.site[DISTRICT+w].owned || R.site[DISTRICT+w].fault || !R.votes[w]) continue;
        cell=c;
        price=q.cost;
    }
    return cell;
}

static void tonic_market(unsigned desired,unsigned reserve)
{
    while (R.inventory[TONIC]<desired) {
        if (reserve && R.supply[TONIC] && R.cash<R.price[TONIC]+reserve) break;
        unsigned result=action(ACT_BUY_GOOD,TONIC);
        if (result==OKAY) continue;
        assert(result==NO_STOCK || result==SHORT_CASH);
        break;
    }
}

static unsigned chapel_price(void)
{
    return run.policy==ESCALATING ? run.chapel_trips+1u : 1u;
}

static unsigned gifts_left(void)
{
    if (run.policy==NO_CHAPEL) return 0;
    if (run.policy==TWO) return 2u-run.chapel_gifts;
    return 8u;
}

static unsigned provisions(void)
{
    return R.inventory[SEAL] && R.inventory[COIL] && R.inventory[GLASS];
}

static void check_market(void)
{
    for (unsigned good=GLASS;good<=SEAL;++good) {
        if (good==TONIC || R.inventory[good]) continue;
        unsigned result=action(ACT_BUY_GOOD,good);
        assert(result==OKAY || result==NO_STOCK || result==SHORT_CASH);
    }
}

static void visit(void)
{
    unsigned price=chapel_price(), used=0, start=R.turn, left=gifts_left();
    travel(CHAPEL);
    assert(!R.ending && R.where==CHAPEL);
    while (R.clock<=28u && used<left && R.inventory[TONIC]>=price) {
        must(ACT_WARD,0);
        /* Counterfactual extra units are surrendered only on a successful
         * real offering. All units had to be bought before departure. */
        R.inventory[TONIC]-=price-1u;
        run.tonic_used+=price-1u;
        ++used;
    }
    assert(used && R.clock>turns(CHAPEL,CITY));
    travel(CITY);
    ++run.chapel_trips;
    run.chapel_travel+=R.turn-start;
}

static int respite(unsigned reserve)
{
    const unsigned left=gifts_left(), price=chapel_price();
    if (!left || !R.crisis || R.clock>reserve+4u) return 0;
    const unsigned outward=turns(CITY,CHAPEL), back=turns(CHAPEL,CITY);
    if (R.clock<=outward || R.turn+outward+back>=SHIFT_LIMIT) return 0;
    tonic_market((left<6u ? left : 6u)*price,0);
    const unsigned usable=R.inventory[TONIC]/price;
    if (!usable || R.clock+5u*(usable<left ? usable : left)<=outward+back+reserve)
        return 0;
    visit();
    return 1;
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
    claim_workshops();
    while (live()) {
        if (!R.research && !priced(ACT_STUDY,0)) continue;
        if (!live()) break;
        if (R.turn>=24 && !provisions()) check_market();
        if (holdings()==run.catalog) { stop="all_deeds"; break; }
        unsigned reserve=turns(CITY,PEAK)+6u, left=gifts_left();
        if (left && R.turn%8u==0u)
            tonic_market((left<6u ? left : 6u)*chapel_price(),50);
        if (respite(reserve)) continue;
        if (R.crisis && R.clock<=reserve) { stop="summit_window"; break; }
        if (restore_access()) continue;
        unsigned cell=cheapest();
        if (cell==NONE) fund_wait(&run.waits_access);
        else priced(ACT_BLOCK,cell);
    }
    run.left_turn=R.turn;
    run.owned=holdings();
}

static void finish(void)
{
    while (live()) {
        if (R.turn+turns(CITY,PEAK)+2u>SHIFT_LIMIT) {
            stop="study_cap";
            while (live()) must(ACT_WAIT,1);
            return;
        }
        if (R.crisis && R.clock<=turns(CITY,PEAK)+2u) {
            if (respite(turns(CITY,PEAK)+2u)) continue;
            stop="missed_summit";
            while (live()) must(ACT_WAIT,1);
            return;
        }
        if (!provisions()) {
            unsigned stock=run.stock_refused;
            check_market();
            if (!provisions()) {
                fund_wait(run.stock_refused>stock ? &run.waits_stock : &run.waits_finance);
                continue;
            }
        }
        if (campaign_count(N_VOTES)>=3) {
            if (!priced(ACT_STAND,0)) continue;
            break;
        }
        unsigned target=NONE;
        for (unsigned w=0;w<WARDS;++w) {
            if (!R.site[DISTRICT+w].owned || (!R.site[DISTRICT+w].fault && R.votes[w]>=3)) continue;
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
    run.resolve_start=R.strength;
    while (live()) must(ACT_ADVANCE,0);
}

static void header(void)
{
    puts("seed,group,policy,gift,rent_percent,arrival,arrival_cash,opening_work,town_work,catalog,"
         "owned,half_shift,full_shift,last_purchase_phase,final_shift,wake,clock,peak_clock,stop,ending,"
         "cash,minimum_cash,mine_receipts,ward_money_due,ward_money_received,ward_earned,peak_block_rent,"
         "post_arrival_receipts,post_arrival_outlay,workshop_price,land_price,repairs,repair_price,"
         "canvasses,canvass_price,ward_closure_observations,study,rite_stock_spend,bond,tonic_price,"
         "tonic_bought,tonic_used,tonic_held,market_tonic_left,chapel_gifts,chapel_trips,chapel_travel,"
         "cash_refused,stock_refused,tonic_cash_refused,tonic_stock_refused,wait_finance,wait_stock,wait_access,"
         "election,election_clock,summit,resolve_start,resolve_end,rite_offerings,orders,order_signature");
}

static void output(const char *group)
{
    unsigned earned=0;
    for (unsigned w=0;w<WARDS;++w) earned+=R.site[DISTRICT+w].earned;
    const unsigned receipts=R.receipts-run.opening_receipts, outlay=R.expenses-run.opening_outlay;
    assert(run.owned<=run.catalog && run.owned==holdings() && street_sane());
    assert(run.opening_cash+run.gift+receipts==R.cash+outlay);
    assert(R.inventory[TONIC]+run.tonic_used==run.tonic_bought);
    assert(outlay==run.works_price+run.land_price+run.repair_price+run.canvass_price+
                   run.study+run.market_other+run.bond+run.tonic_price);
    assert(run.rent_received==(run.rent_due*run.rent_percent)/100u);
    if (R.ending==DEVOURED && !R.clock)
        assert(R.turn==R.wake_turn+28u+5u*run.chapel_gifts);
    if (R.crisis) assert(R.turn+R.clock==R.wake_turn+28u+5u*run.chapel_gifts);
    if (R.ending==SEALED) assert(run.election && run.summit && R.strength && run.offerings==3);
    assert(run.policy!=NO_CHAPEL || !run.chapel_gifts);
    assert(run.policy!=TWO || run.chapel_gifts<=2u);
    assert(R.turn<=SHIFT_LIMIT);
    if (!R.ending) { assert(R.turn==SHIFT_LIMIT); stop="study_cap"; }
    printf("%04X,%s,%s,%u,%u,%u,%u,%u,%u,%u",R.seed,group,policies[run.policy],
           run.gift,run.rent_percent,run.arrival,run.opening_cash,run.opening_work,run.town_work,run.catalog);
    printf(",%u,%u,%u,%u,%u,%u,%u,%u,%s,%u",run.owned,run.half_shift,run.full_shift,
           run.left_turn,R.turn,R.wake_turn,R.clock,run.peak_clock,stop,R.ending);
    printf(",%u,%u,%u,%u,%u,%u,%u,%u,%u",R.cash,run.min_cash,run.mine_receipts,
           run.rent_due,run.rent_received,earned,run.peak_rent,receipts,outlay);
    printf(",%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u",run.works_price,run.land_price,run.repairs,
           run.repair_price,run.canvasses,run.canvass_price,run.closed_ward_observations,run.study,
           run.market_other,run.bond,run.tonic_price);
    printf(",%u,%u,%u,%u,%u,%u,%u",run.tonic_bought,run.tonic_used,R.inventory[TONIC],
           R.supply[TONIC],run.chapel_gifts,run.chapel_trips,run.chapel_travel);
    printf(",%u,%u,%u,%u,%u,%u,%u",run.cash_refused,run.stock_refused,run.tonic_cash,
           run.tonic_stock,run.waits_finance,run.waits_stock,run.waits_access);
    printf(",%u,%u,%u,%u,%u,%u,%u,%u\n",run.election,run.election_clock,run.summit,
           run.resolve_start,R.strength,run.offerings,run.orders,run.hashes);
}

static void play(unsigned seed,const char *save,const char *group,
                 unsigned policy,unsigned gift,unsigned rent,unsigned trace)
{
    start(seed,save,policy,gift,rent,trace);
    land();
    finish();
    output(group);
}

static void series(unsigned seed,const char *save,const char *group)
{
    for (unsigned gift=0;gift<=PREPARED_CASH;gift+=PREPARED_CASH) {
        for (unsigned policy=NO_CHAPEL;policy<=ESCALATING;++policy)
            play(seed,save,group,policy,gift,100,0);
#ifdef CHAPEL_RENT_HOOK
        play(seed,save,group,REPEAT,gift,75,0);
        play(seed,save,group,REPEAT,gift,50,0);
        play(seed,save,group,REPEAT,gift,0,0);
#endif
    }
}

static void gates(const char *save)
{
    start(0,save,REPEAT,0,100,0);
    assert(action(ACT_WARD,0)==NOT_READY);
    travel(CHAPEL);
    assert(action(ACT_WARD,0)==NOT_READY);
    travel(CITY);
    claim_workshops();
    while (!R.crisis) {
        assert(live());
        if (restore_access()) continue;
        unsigned target=cheapest();
        if (target!=NONE) priced(ACT_BLOCK,target);
        else fund_wait(&run.waits_access);
    }
    travel(CHAPEL);
    assert(action(ACT_WARD,0)==NEED_GOODS);
    const unsigned empty_clock=R.clock;
    travel(CITY);
    while (R.inventory[TONIC]<7) {
        tonic_market(7,0);
        if (R.inventory[TONIC]<7) {
            assert(R.clock>10);
            must(ACT_WAIT,1);
        }
    }
    travel(CHAPEL);
    while (R.clock<28) must(ACT_WARD,0);
    while (R.clock>28) must(ACT_WAIT,1);
    const unsigned before=R.turn, cash=R.cash, tonic=R.inventory[TONIC];
    must(ACT_WARD,0);
    assert(R.clock==33 && R.turn==before && R.cash==cash && R.inventory[TONIC]+1u==tonic);
    assert(R.inventory[TONIC] && action(ACT_WARD,0)==NOT_READY);
    while (!R.ending) must(ACT_WAIT,1);
    assert(R.ending==DEVOURED && R.clock==0 && R.turn==before+33);
    puts("seed,wrong_place,asleep,empty_clock,cap_input,cap_output,cap_refusal,expiration_shift");
    printf("%04X,%u,%u,%u,28,33,%u,%u\n",R.seed,NOT_READY,NOT_READY,empty_clock,NOT_READY,R.turn);
}

int main(int argc,char **argv)
{
    if (argc==3 && !strcmp(argv[1],"--gates")) {
        gates(argv[2]);
        return 0;
    }
    header();
    if (argc==6 && !strcmp(argv[1],"--trace")) {
        const char *save=argv[2][0]=='/' ? argv[2] : NULL;
        unsigned seed=save ? 0x51a7u : (unsigned)strtoul(argv[2],NULL,16);
        unsigned policy=0;
        while (policy<=ESCALATING && strcmp(argv[3],policies[policy])) ++policy;
        assert(policy<=ESCALATING);
        play(seed,save,"trace",policy,atoi(argv[4]),atoi(argv[5]),1);
        return 0;
    }
    assert(argc==2 || argc==3);
    if (argc==3) series(0x51a7,argv[2],"signed");
    for (unsigned i=0;i<sizeof references/sizeof *references;++i)
        series(references[i],NULL,"named");
    unsigned count=(unsigned)atoi(argv[1]);
    assert(count<=65536u-7u);
    for (unsigned n=0,i=0;n<count;++i) {
        uint16_t seed=(uint16_t)(0x9e37u+i*40503u);
        unsigned skip=0;
        for (unsigned k=0;k<sizeof references/sizeof *references;++k) skip|=references[k]==seed;
        if (!skip) {
            series(seed,NULL,"sample");
            ++n;
        }
    }
    return 0;
}
