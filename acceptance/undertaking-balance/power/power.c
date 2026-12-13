/* ONO-144. Replay R8's actual orders with a prepared purse at city arrival.
 * The optional receipt counterfactual is confined to host-side letters.c. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "album.h"
#include "streets.h"

Album album;

enum { LAND, RENT, OFFICE, CRAFT, JOINT, PROBE };
static const char *const policies[]={"land","rent","office","craft","joint","probe"};
static const uint16_t reference[]={0x51a7,0xec1c,0xfd10,0x0045,0x66d5,0x0000,0xffff};
enum { MAX_SHIFT=130, MAX_ORDERS=900 };
typedef struct {
    unsigned policy, end, windfall, cut, trace, orders, order_hash;
    unsigned arrival, purse, foundation_receipts, foundation_expenses, before_mine;
    unsigned foundation_work, denied_cash, city_work, stock_wait, quiet_wait;
    unsigned first_lot, lot_cost, lot_receipts, works_cost, works_receipts;
    unsigned votes_lost, poll_cost, loans, lev_used, goods_cost, research_cost, works_fix;
    unsigned election, election_cash, election_wake, bond, elected_reports_bad;
    unsigned ascent, trial_resolve, trial_goods, trial_favour, trial_defy;
    unsigned mine_money, discarded, city_money, rent_peak;
    unsigned cover_at_24, cover_at_48, cover_at_72, half_city_turn, half_eligible_turn;
    unsigned eligible, reachable, min_purse, proof_gift, start;
} Run;
static Run run;

static unsigned holdings(void)
{
    unsigned count=campaign_count(N_WARDS);
    for (unsigned w=0;w<WARDS;++w) count+=R.city_data[w];
    return count;
}

static unsigned votes(void)
{
    unsigned count=0;
    for (unsigned w=0;w<WARDS;++w) count+=R.votes[w];
    return count;
}

void power_report_money(uint8_t id,uint16_t amount)
{
    if (id<PITS && run.cut && run.start) {
        run.discarded+=amount;
        return;
    }
    if (id<PITS) run.mine_money+=amount;
    if (id>=DISTRICT) run.city_money+=amount;
    campaign_gain(amount);
}

static void snapshot(void)
{
    unsigned n=holdings(), rent=0;
    if (n*2>STREET_CELLS && !run.half_city_turn) run.half_city_turn=R.turn;
    if (n*2>run.eligible && !run.half_eligible_turn) run.half_eligible_turn=R.turn;
    if (R.turn<=24) run.cover_at_24=n;
    if (R.turn<=48) run.cover_at_48=n;
    if (R.turn<=72) run.cover_at_72=n;
    for (unsigned w=0;w<WARDS;++w) rent+=street_rent(w);
    if (rent>run.rent_peak) run.rent_peak=rent;
}

static unsigned order(uint8_t code,uint8_t arg)
{
    unsigned turn=R.turn,cash=R.cash,receipts=R.receipts,expenses=R.expenses;
    unsigned support=votes(), expected=0, limits=0, clock=R.clock;
    if (code==ACT_BLOCK) {
        StreetQuote q;
        street_quote(arg,&q);
        expected=q.support;
        limits=q.cost;
    }
    if (code==ACT_BUY && arg>=DISTRICT) expected=1;
    if (code==ACT_CANVASS) expected=1;
    if (code==ACT_MERCY) expected=R.votes[arg]==4 ? 1 : 2;
    if (code==ACT_TRAVEL) limits=campaign_turns(R.home,arg);
    assert(++run.orders<MAX_ORDERS);
    unsigned result=campaign_act(code,arg);
    run.order_hash=(run.order_hash*16777619u)^((code+1u)<<24)^((arg+1u)<<16)^(result<<8)^R.turn;
    assert(R.cash+R.expenses+receipts==cash+expenses+R.receipts);
    if (run.trace) {
        fprintf(stderr,"%04X t=%u->%u order=%u/%u result=%u cost=%u cash=%u->%u "
                "receipts=%u votes=%u ward_seats=%u blocks=%u clock=%u end=%u\n",
                R.seed,turn,R.turn,code,arg,result,R.act_cost,cash,R.cash,
                R.receipts-receipts,votes(),campaign_count(N_VOTES),holdings(),R.clock,R.ending);
    }
    if (result!=OKAY) {
        assert(R.turn==turn && R.cash==cash && R.receipts==receipts && R.expenses==expenses);
        if (run.start && result==SHORT_CASH) ++run.denied_cash;
        return result;
    }
    if (run.start && cash>=R.expenses-expenses && cash-(R.expenses-expenses)<run.min_purse)
        run.min_purse=cash-(R.expenses-expenses);
    if (run.start) {
        assert(support+expected>=votes());
        run.votes_lost+=support+expected-votes();
        if (clock && code!=ACT_WARD && !R.ending) assert(R.clock+R.turn-turn==clock);
        if (code==ACT_WORK) ++run.city_work;
        if (code==ACT_BUY && arg>=DISTRICT) {
            run.works_cost+=R.act_cost;
            ++run.works_receipts;
            assert(R.turn==turn && R.votes[arg-DISTRICT]==1);
        }
        if (code==ACT_BLOCK) {
            assert(R.turn==turn+1 && street_held(arg) && R.act_cost==limits);
            if (!run.lot_receipts) run.first_lot=R.turn;
            run.lot_cost+=R.act_cost;
            ++run.lot_receipts;
        }
        if (code==ACT_STUDY) run.research_cost+=R.act_cost;
        if (code==ACT_LEND) { ++run.loans; run.poll_cost+=R.act_cost; }
        if (code==ACT_MERCY) ++run.lev_used;
        if (code==ACT_CANVASS) run.poll_cost+=R.act_cost;
        if (code==ACT_BUY_GOOD || code==ACT_MAKE) run.goods_cost+=R.act_cost;
        if (code==ACT_REPAIR && arg>=DISTRICT) run.works_fix+=R.act_cost;
        if (code==ACT_STAND) {
            assert(R.victory && !R.ending && R.turn==turn && R.inventory[SEAL]);
            run.election=R.turn;
            run.election_cash=R.cash;
            run.election_wake=R.clock;
            run.bond=R.act_cost;
            for (unsigned i=0;i<2;++i) run.elected_reports_bad+=R.site[i].known.fault!=CLEAR;
        }
        if (code==ACT_ADVANCE) {
            run.trial_goods+=arg==0;
            run.trial_favour+=arg==1;
            run.trial_defy+=arg==2;
        }
        snapshot();
    } else if (code==ACT_WORK) ++run.foundation_work;
    if (code==ACT_TRAVEL) {
        assert(R.turn-turn<=limits && (R.ending || R.turn-turn==limits));
    }
    return result;
}

static void must(uint8_t code,uint8_t arg)
{
    unsigned result=order(code,arg);
    if (result!=OKAY) {
        fprintf(stderr,"%04X policy %s shift %u cash %u clock %u: order %u/%u returned %u\n",
                R.seed,policies[run.policy],R.turn,R.cash,R.clock,code,arg,result);
        exit(1);
    }
}

static int live(void)
{
    return !R.ending && R.turn<MAX_SHIFT;
}

static void raise_cash(void)
{
    unsigned rent=run.start && run.policy==RENT;
    if (rent) ++run.quiet_wait;
    must(rent ? ACT_WAIT : ACT_WORK,rent);
}

static int do_order(uint8_t code,uint8_t arg)
{
    while (live()) {
        unsigned result=order(code,arg);
        if (result==OKAY) return live();
        if (result!=SHORT_CASH) {
            fprintf(stderr,"%04X policy %s shift %u cash %u: order %u/%u returned %u\n",
                    R.seed,policies[run.policy],R.turn,R.cash,code,arg,result);
            exit(1);
        }
        raise_cash();
    }
    return 0;
}

static void go(uint8_t place)
{
    must(ACT_TRAVEL,R.posts[place]);
    assert(R.where==place);
}

/* Real opening and actual production remain active. Cash comparisons begin
 * after these same founding decisions and the same travel for each deed. */
static void found_house(uint16_t seed)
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
}

static void geometry(void)
{
    unsigned passable[STREET_CELLS],seen[STREET_CELLS];
    uint8_t stage=R.city_stage;
    /* Read-only catalog and frontage basin. For the mature catalog only,
     * lend the quote helper its stage-2 map and immediately restore it. */
    R.city_stage=2;
    for (unsigned c=0;c<STREET_CELLS;++c) {
        StreetQuote q;
        street_quote(c,&q);
        passable[c]=q.cost!=0 || q.tile.id<WARDS;
        seen[c]=q.tile.id<WARDS;
        run.eligible+=passable[c];
    }
    R.city_stage=stage;
    for (unsigned count=0;count<STREET_CELLS;++count) {
        unsigned added=0;
        for (unsigned c=0;c<STREET_CELLS;++c) {
            if (seen[c] || !passable[c]) continue;
            if ((c%13 && seen[c-1]) || (c%13<12 && seen[c+1]) ||
                (c>=13 && seen[c-13]) || (c<130 && seen[c+13])) {
                seen[c]=1;
                ++added;
            }
        }
        if (!added) break;
    }
    for (unsigned c=0;c<STREET_CELLS;++c) run.reachable+=seen[c];
}

static void begin(uint16_t seed,unsigned policy,unsigned end,unsigned windfall,unsigned cut,unsigned trace)
{
    run=(Run){.policy=policy,.end=end,.windfall=windfall,.cut=cut,.trace=trace};
    found_house(seed);
    must(ACT_WITHDRAW,HOME_PIT);
    assert(do_order(ACT_LOCAL_BUILD,HOME_PIT));
    go(RED_PIT);
    assert(do_order(ACT_BUY,RED_PIT));
    assert(do_order(ACT_LOCAL_BUILD,RED_PIT));
    go(CITY);
    run.arrival=R.turn;
    run.purse=R.cash;
    run.foundation_receipts=R.receipts;
    run.foundation_expenses=R.expenses;
    run.before_mine=run.mine_money;
    run.mine_money=0;
    assert(R.cash+windfall<65535u);
    R.cash+=windfall;
    run.min_purse=R.cash;
    run.start=1;
    geometry();
    snapshot();
}

static unsigned repair(unsigned w)
{
    return !R.site[DISTRICT+w].fault || do_order(ACT_REPAIR,DISTRICT+w);
}

static unsigned buy_good(unsigned good,unsigned count)
{
    while (live() && R.inventory[good]<count) {
        unsigned result=order(ACT_BUY_GOOD,good);
        if (result==OKAY) continue;
        assert(result==NO_STOCK || result==SHORT_CASH);
        if (result==NO_STOCK) ++run.stock_wait;
        must(result==NO_STOCK ? ACT_WAIT : ACT_WORK,result==NO_STOCK);
    }
    return live();
}

static unsigned make_good(unsigned good)
{
    if (R.inventory[good]) return 1;
    if (good<RAW) return buy_good(good,1);
    unsigned ward=good-GLASS, required=campaign_need(good);
    while (R.research<required)
        if (!do_order(ACT_STUDY,0)) return 0;
    if (!make_good(campaign_supplies(good,0)) || !make_good(campaign_supplies(good,1))) return 0;
    while (live()) {
        if (!repair(ward)) return 0;
        unsigned result=order(ACT_MAKE,ward);
        if (result==OKAY) return 1;
        assert(result==SHORT_CASH);
        must(ACT_WORK,0);
    }
    return 0;
}

static unsigned support(unsigned needed)
{
    while (live() && campaign_count(N_VOTES)<needed) {
        unsigned pick=NONE;
        for (unsigned w=0;w<WARDS;++w) {
            if (!R.site[DISTRICT+w].owned || (R.votes[w]>=3 && !R.site[DISTRICT+w].fault)) continue;
            if (pick==NONE || R.votes[w]>R.votes[pick]) pick=w;
        }
        assert(pick!=NONE);
        if (!repair(pick)) return 0;
        if (R.votes[pick]>=3) continue;
        if (R.leverage && R.votes[pick]<=1) must(ACT_MERCY,pick);
        else {
            while (live() && !R.site[DISTRICT+pick].fault && R.votes[pick]<3) {
                unsigned result=order(ACT_CANVASS,pick);
                if (result==OKAY) continue;
                assert(result==SHORT_CASH);
                must(ACT_WORK,0);
            }
        }
    }
    return live();
}

static unsigned provisions(void)
{
    if (run.end==SEALED) return buy_good(GLASS,1) && buy_good(COIL,1);
    if (run.end==USURPED) return buy_good(TONIC,2) && buy_good((R.sleeper+1u)%SPIRITS,1);
    assert(run.end==ASCENDED);
    return buy_good(R.sleeper,1) && buy_good(ICHOR,1+(R.sleeper==ICHOR));
}

static unsigned stand(void)
{
    while (support(3)) {
        unsigned result=order(ACT_STAND,0);
        if (result==OKAY) return 1;
        assert(result==SHORT_CASH);
        must(ACT_WORK,0);
    }
    return 0;
}

static void finish(unsigned prepared)
{
    if ((!prepared && !provisions()) || !live()) return;
    if (run.end==USURPED) {
        go(CHAPEL);
        if (!live()) return;
        assert(order(ACT_PACT,(R.sleeper+1u)%SPIRITS)==OKAY);
    }
    go(PEAK);
    if (!live()) return;
    must(ACT_RITE,run.end);
    run.ascent=R.turn;
    run.trial_resolve=R.strength;
    for (unsigned i=0;i<3 && !R.ending;++i) {
        unsigned good=campaign_toll(R.route,R.round);
        must(ACT_ADVANCE,R.inventory[good] ? 0 : R.leverage ? 1 : 2);
    }
    assert(R.ending==run.end || R.ending==DEVOURED);
}

static void office(void)
{
    for (unsigned w=0;w<3;++w) {
        if (!do_order(ACT_BUY,DISTRICT+w)) return;
        if (run.policy==OFFICE && !do_order(ACT_LEND,w)) return;
    }
    if (run.policy==CRAFT) {
        if (!make_good(SEAL)) return;
    } else {
        if (!do_order(ACT_STUDY,0) || !buy_good(SEAL,1)) return;
    }
    if (stand()) finish(0);
}

static unsigned cheapest(void)
{
    unsigned cell=NONE,price=NONE;
    for (unsigned c=0;c<STREET_CELLS;++c) {
        StreetQuote q;
        street_quote(c,&q);
        unsigned w=q.tile.ward;
        if (q.tile.held || !q.sides || !q.cost || q.cost>=price ||
            !R.site[DISTRICT+w].owned || R.site[DISTRICT+w].fault || !R.votes[w]) continue;
        price=q.cost;
        cell=c;
    }
    return cell;
}

static void land(void)
{
    for (unsigned w=0;w<WARDS;++w)
        if (!do_order(ACT_BUY,DISTRICT+w)) return;
    unsigned prepared=0;
    while (live() && holdings()<run.reachable) {
        /* Preserve the live crisis timer. Repair the polling position while
         * there is time to canvass, then leave space for the trip and rites. */
        unsigned summit=campaign_turns(R.home,R.posts[PEAK]);
        if (run.policy==JOINT) {
            if (!prepared && (R.turn>=24 || R.crisis)) {
                if (!do_order(ACT_STUDY,0) || !buy_good(SEAL,1) || !provisions()) return;
                prepared=1;
            }
            if (prepared && holdings()*2>STREET_CELLS) break;
            if (R.crisis && R.clock<=summit+11 && !support(3)) return;
            if (R.crisis && R.clock<=summit+4) break;
        }
        for (unsigned w=0;w<WARDS;++w) {
            while (live()) {
                if (!repair(w)) return;
                if (R.votes[w]) break;
                unsigned result=order(ACT_CANVASS,w);
                if (result==OKAY) break;
                assert(result==SHORT_CASH);
                raise_cash();
            }
            if (!live()) return;
        }
        unsigned c=cheapest();
        if (c==NONE) {
            ++run.quiet_wait;
            must(ACT_WAIT,1);
            continue;
        }
        /* Re-quote after a funding shift. Rival bids and support use the
         * current calendar, and a closure can invalidate previous frontage. */
        unsigned result=order(ACT_BLOCK,c);
        if (result==OKAY) continue;
        assert(result==SHORT_CASH);
        raise_cash();
    }
    if (run.policy==JOINT && live()) {
        if (!prepared && (!do_order(ACT_STUDY,0) || !buy_good(SEAL,1) || !provisions())) return;
        if (stand()) finish(1);
    }
}

static void header(void)
{
    puts("seed,group,policy,route,windfall,mine_cut,arrival,arrival_cash,pre_city_mine,pre_city_work,"
         "legal,reachable,turn,wake,clock,office,office_cash,office_clock,bond,idle_reports,cash,"
         "works,lots,first_lot,at24,at48,at72,majority_all,majority_legal,support,seats,votes_lost,"
         "lot_cost,works_cost,poll_cost,loans,favours,repair_cost,goods_cost,research_cost,"
         "mine_money,mine_cut_amount,city_rent_received,city_rent_earned,street_rent_now,street_rent_peak,receipts,expenses,"
         "cash_refusals,work,stock_wait,rent_wait,lowest_purse,route_minimum_gift,ascent,resolve_start,resolve_end,"
         "goods_paid,favour_paid,defied,ending,orders,order_hash");
}

static void output(const char *group)
{
    unsigned city_rent=0,street_now=0;
    for (unsigned w=0;w<WARDS;++w) {
        city_rent+=R.site[DISTRICT+w].earned;
        street_now+=street_rent(w);
    }
    assert(street_sane() && holdings()==run.works_receipts+run.lot_receipts);
    assert(run.reachable<=run.eligible && holdings()<=run.reachable);
    assert(R.receipts-run.foundation_receipts+run.purse+run.windfall==
           R.expenses-run.foundation_expenses+R.cash);
#ifndef POWER_NATIVE
    if (R.where==CITY && !R.travelling)
        assert(run.city_money==city_rent || R.ending);
    assert(!run.cut || !run.mine_money);
#endif
    if (R.victory) assert(run.election && run.elected_reports_bad<=2);
    if (R.ending==DEVOURED && R.clock==0) assert(R.turn==R.wake_turn+28u);
    printf("%04X,%s,%s,%u,%u,%u,%u,%u,%u,%u",R.seed,group,policies[run.policy],
           run.end,run.windfall,run.cut,run.arrival,run.purse,run.before_mine,run.foundation_work);
    printf(",%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u",run.eligible,run.reachable,R.turn,R.wake_turn,
           R.clock,run.election,run.election_cash,run.election_wake,run.bond,run.elected_reports_bad,R.cash);
    printf(",%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u",run.works_receipts,run.lot_receipts,run.first_lot,
           run.cover_at_24,run.cover_at_48,run.cover_at_72,run.half_city_turn,run.half_eligible_turn,
           votes(),campaign_count(N_VOTES),run.votes_lost);
    printf(",%u,%u,%u,%u,%u,%u,%u,%u",run.lot_cost,run.works_cost,run.poll_cost,
           run.loans,run.lev_used,run.works_fix,run.goods_cost,run.research_cost);
    printf(",%u,%u,%u,%u,%u,%u,%u,%u",run.mine_money,run.discarded,run.city_money,city_rent,street_now,
           run.rent_peak,R.receipts-run.foundation_receipts,R.expenses-run.foundation_expenses);
    printf(",%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",run.denied_cash,run.city_work,run.stock_wait,
           run.quiet_wait,run.min_purse,run.proof_gift,run.ascent,run.trial_resolve,R.strength,run.trial_goods,
           run.trial_favour,run.trial_defy,R.ending,run.orders,run.order_hash);
}

static void replay(uint16_t seed,const char *group,unsigned policy,unsigned end,
                   unsigned windfall,unsigned cut,unsigned trace)
{
    begin(seed,policy,end,windfall,cut,trace);
    if (policy==OFFICE || policy==CRAFT) office();
    else land();
    if (!run.denied_cash && windfall>run.min_purse)
        run.proof_gift=windfall-run.min_purse;
    output(group);
}

static void verify_land_budget(uint16_t seed,unsigned cut)
{
    unsigned gift=run.proof_gift,signature=run.order_hash;
    assert(run.policy==LAND && run.windfall==256 && !run.denied_cash && run.cut==cut);
    begin(seed,LAND,0,gift,cut,0);
    land();
    assert(!run.denied_cash && run.order_hash==signature);
    if (gift) {
        begin(seed,LAND,0,gift-1u,cut,0);
        land();
        assert(run.denied_cash);
    }
}

static void coverage(uint16_t seed,const char *group)
{
    const unsigned ladder[]={0,64,128,256,512,1024,2048};
    for (unsigned i=0;i<sizeof ladder/sizeof *ladder;++i) {
        replay(seed,group,LAND,0,ladder[i],0,0);
        if (ladder[i]==256) verify_land_budget(seed,0);
    }
#ifndef POWER_NATIVE
    replay(seed,group,LAND,0,0,1,0);
    replay(seed,group,LAND,0,256,1,0);
    verify_land_budget(seed,1);
    replay(seed,group,LAND,0,512,1,0);
    replay(seed,group,RENT,0,0,1,0);
    replay(seed,group,RENT,0,64,1,0);
    replay(seed,group,RENT,0,128,1,0);
#endif
    replay(seed,group,OFFICE,SEALED,0,0,0);
    replay(seed,group,OFFICE,SEALED,256,0,0);
#ifndef POWER_NATIVE
    replay(seed,group,OFFICE,SEALED,0,1,0);
    replay(seed,group,OFFICE,SEALED,256,1,0);
#endif
    replay(seed,group,CRAFT,SEALED,0,0,0);
    replay(seed,group,CRAFT,SEALED,256,0,0);
    replay(seed,group,OFFICE,USURPED,256,0,0);
    replay(seed,group,OFFICE,ASCENDED,256,0,0);
    replay(seed,group,JOINT,SEALED,0,0,0);
    replay(seed,group,JOINT,SEALED,256,0,0);
    replay(seed,group,JOINT,SEALED,512,0,0);
    replay(seed,group,JOINT,SEALED,1024,0,0);
#ifndef POWER_NATIVE
    replay(seed,group,JOINT,SEALED,0,1,0);
    replay(seed,group,JOINT,SEALED,256,1,0);
#endif
}

static void refuse(uint8_t action,uint8_t arg,unsigned reason)
{
    unsigned result=order(action,arg);
    if (result!=reason) {
        fprintf(stderr,"probe %04X shift %u action %u/%u wanted %u received %u\n",
                R.seed,R.turn,action,arg,reason,result);
        exit(1);
    }
}

static void gates(uint16_t seed)
{
    run=(Run){.policy=PROBE};
    found_house(seed);
    go(CITY);
    R.cash=10000;
    refuse(ACT_STAND,0,NEED_MINES);
    refuse(ACT_CANVASS,0,NEED_TITLES);
    go(PEAK);
    refuse(ACT_RITE,SEALED,NOT_READY);

    begin(seed,PROBE,SEALED,10000,0,0);
    refuse(ACT_STAND,0,NEED_VOTES);
    refuse(ACT_BUY_GOOD,SEAL,NO_STOCK);
    unsigned adjacent=NONE,remote=NONE,unlisted=NONE;
    must(ACT_BUY,DISTRICT);
    for (unsigned c=0;c<STREET_CELLS;++c) {
        StreetQuote q;
        street_quote(c,&q);
        if (!q.cost) unlisted=c;
        if (q.tile.ward!=0 || !q.cost || q.tile.held) continue;
        if (q.sides) adjacent=c; else remote=c;
    }
    assert(adjacent!=NONE && remote!=NONE && unlisted!=NONE);
    refuse(ACT_BLOCK,remote,BAD_SITE);
    refuse(ACT_BLOCK,unlisted,BAD_SITE);
    uint16_t purse=R.cash;
    R.cash=0;
    refuse(ACT_BLOCK,adjacent,SHORT_CASH);
    refuse(ACT_CANVASS,0,SHORT_CASH);
    R.cash=purse;
    must(ACT_BLOCK,adjacent);
    refuse(ACT_BLOCK,adjacent,ALREADY);

    for (unsigned w=1;w<3;++w) must(ACT_BUY,DISTRICT+w);
    while (R.turn<30) must(ACT_WAIT,1);
    assert(support(3));
    refuse(ACT_STAND,0,NEED_SEAL);
    assert(make_good(SEAL) && support(3));
    unsigned bond=campaign_surety();
    assert(bond>0 && bond<=36u);
    purse=R.cash;
    R.cash=bond-1u;
    refuse(ACT_STAND,0,SHORT_CASH);
    R.cash=purse;
    unsigned before=R.cash;
    must(ACT_STAND,0);
    assert(R.clock && R.victory && !R.ending && R.inventory[SEAL] && before-R.cash==bond);
    unsigned office=R.turn,clock=R.clock;
    go(PEAK);
    refuse(ACT_RITE,USURPED,NEED_PACT);
    must(ACT_RITE,SEALED);
    assert(!R.inventory[campaign_toll(SEALED,0)]);
    refuse(ACT_ADVANCE,0,NEED_GOODS);
    refuse(ACT_ADVANCE,1,NEED_BOOKS);
    while (!R.ending && R.round<3) must(ACT_ADVANCE,2);
    assert(R.ending==DEVOURED && R.clock>0 && R.victory);
    refuse(ACT_WAIT,1,CLOSED);
    unsigned fallen_round=R.round,fallen_clock=R.clock;

    begin(seed,PROBE,SEALED,600,0,0);
    for (unsigned w=0;w<3;++w) must(ACT_BUY,DISTRICT+w);
    assert(support(3));
    for (unsigned w=0;w<3;++w) must(ACT_LEND,w);
    must(ACT_HIRE,0);
    must(ACT_ASSIGN,(CITY_COUNCIL<<3)|1u);
    while (R.leverage<3) must(ACT_WAIT,1);
    assert(make_good(SEAL) && stand());
    must(ACT_SELL_GOOD,SEAL);
    assert(!R.inventory[GLASS] && !R.inventory[COIL] && !R.inventory[SEAL]);
    go(PEAK);
    must(ACT_RITE,SEALED);
    unsigned favoured_start=R.strength;
    for (unsigned r=0;r<3;++r) must(ACT_ADVANCE,1);
    assert(R.ending==SEALED && !R.inventory[SEAL] && run.trial_favour==3);
    printf("%04X,%u,%u,%u,%u,%u,%u,%u\n",R.seed,bond,office,clock,
           fallen_round,fallen_clock,favoured_start,R.strength);
}

int main(int argc,char **argv)
{
    if (argc==2 && !strcmp(argv[1],"--gates")) {
        puts("seed,bond,office_turn,office_clock,defiance_trials,defiance_clock_remaining,"
             "favours_resolve_start,favours_resolve_end");
        for (unsigned i=0;i<sizeof reference/sizeof *reference;++i) gates(reference[i]);
        return 0;
    }
    if (argc==7 && !strcmp(argv[1],"--trace")) {
        unsigned policy=0;
        while (policy<PROBE && strcmp(policies[policy],argv[3])) ++policy;
        if (policy==PROBE) return 2;
        header();
        replay((uint16_t)strtoul(argv[2],NULL,16),"trace",policy,
               (unsigned)strtoul(argv[4],NULL,10),(unsigned)strtoul(argv[5],NULL,10),
               (unsigned)strtoul(argv[6],NULL,10),1);
        return 0;
    }
    if (argc!=2) {
        fputs("power --gates | power sample-count | power --trace deed policy rite cash cut\n",stderr);
        return 2;
    }
    unsigned count=(unsigned)strtoul(argv[1],NULL,10);
    if (count>65536u) return 2;
    header();
    for (unsigned i=0;i<sizeof reference/sizeof *reference;++i) coverage(reference[i],"reference");
    for (unsigned i=0;i<count;++i) {
        uint16_t seed=(uint16_t)(0x9e37u+i*40503u);
        unsigned exclude=0;
        for (unsigned r=0;r<sizeof reference/sizeof *reference;++r) exclude|=seed==reference[r];
        if (!exclude) coverage(seed,"sample");
    }
    return ferror(stdout)!=0;
}
