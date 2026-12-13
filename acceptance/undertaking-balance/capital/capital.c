/* ONO-146. Fresh deeds and the same orders used by the R8 House and Exchange. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "album.h"

Album album;

enum { WORK, BANK_CREDIT, CLUB_CREDIT, MARQUIS_CREDIT, SELL, WAIT, POLICIES };
enum { GALLERY=23, FUND_LIMIT=55, ACCOUNT_SHIFTS=24, MATCHED_SHIFT=42 };
static const uint16_t refs[]={0x51a7,0xec1c,0xfd10,0x0045,0x66d5,0x0000,0xffff};
static const unsigned principal[]={0,48,90,70};
static const unsigned due[]={0,56,126,84};
static const unsigned term[]={0,16,19,12};
static const char *const policies[]={"work","bank","club","marquis","sell","wait"};
static unsigned trace;
static const char *scenario;

typedef struct {
    unsigned fuel, pit_at_wreck, field_tick, report_tick, drum, fitting;
    unsigned advance, opening_due, repaired_till, draw, market;
    unsigned wages, jobs, waits, ride, borrowed, service, breaches, fees, sale, sales, bought;
    unsigned investment, refused, short_cash, refused_note, refused_sale, refused_stock, forfeits;
    unsigned transfers, deposits, retired, lent, recovered, closed_notes, min_cash, heat_peak, assets_at_credit;
} Book;
static Book b;

static const SimState *pit(unsigned id)
{
    return id==R.active ? &mine_sim : &K[id].sim;
}

static unsigned inventory(void)
{
    unsigned total=0;
    for (unsigned i=0;i<GOODS;++i) total+=R.inventory[i];
    return total;
}

static unsigned notes(void)
{
    unsigned total=0;
    for (unsigned i=0;i<WARDS;++i) total+=R.claim[i];
    return total;
}

static unsigned support(void)
{
    unsigned total=0;
    for (unsigned i=0;i<WARDS;++i) total+=R.votes[i];
    return total;
}

static void start(uint16_t seed,unsigned note,const char *mode)
{
    scenario=mode;
    memset(&b,0,sizeof b);
    sim_init(seed);
    house_reset();
    house_act(UI_A);
    for (unsigned i=0;i<H_FIRST_BREAK+16u && house.page==H_TOWN;++i) house_tick();
    assert(house.page==H_DISPATCH && house.incident==H_FIRST_BREAK && !mine_sim.lift.hp);
    assert(!mine_sim.sold && !mine_sim.debt);
    b.fuel=mine_sim.fuel_paid;
    b.pit_at_wreck=mine_sim.cash;
    b.field_tick=house.incident;
    b.report_tick=house.report;
    b.drum=house.drum;
    b.market=house.market;
    house_act(UI_A);
    if (note!=TITHES) house_act(UI_UP);
    if (note>=CLUB_NOTE) house_act(house.ward&1u ? UI_LEFT : UI_RIGHT);
    house_act(UI_A);
    if (note==GROWTH_NOTE) house_act(UI_DOWN);
    house_act(UI_A);
    assert(house.page==H_OFFER && house.offer==note);
    house_act(UI_A);
    assert(house.page==H_SIGNED && house.loan==note);
    b.advance=house_principal(note);
    b.opening_due=house.balance;
    assert(mine_sim.cash==b.pit_at_wreck+b.advance-b.drum);
    house_act(UI_A);
    b.fitting=sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y);
    assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y)==P_OK && R.ready && R.looking);
    b.repaired_till=mine_sim.cash;
    assert(b.repaired_till==b.pit_at_wreck+b.advance-b.drum-b.fitting);
    house_enter();
    assert(R.ready && !R.looking && R.seed==seed && !R.turn && !R.cash && R.where==HOME_PIT);
}

static unsigned order(unsigned code,unsigned arg,unsigned count)
{
    unsigned cash=R.cash, receipts=R.receipts, expenses=R.expenses, turn=R.turn;
    unsigned debt=R.debt, heat=R.heat, creditor=R.creditor, deadline=R.deadline;
    unsigned pending=notes(), store=inventory(), old_leverage=R.leverage;
    unsigned seller=R.where, old_support=support();
    uint8_t supply[GOODS];
    memcpy(supply,R.supply,sizeof supply);
    unsigned result=count ? campaign_lot(code,arg,count) : campaign_act(code,arg);
    unsigned paid=R.expenses-expenses, gained=R.receipts-receipts, days=R.turn-turn;
    if (trace)
        fprintf(stderr,"%04X,%s,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",
            R.seed,scenario,house.loan,turn,R.turn,seller,code,arg,count,result,cash,R.cash,paid,gained,
            debt,R.debt,deadline,R.deadline,heat,R.heat,store,inventory(),R.site[0].bag,R.site[1].bag);
    assert((int)R.cash==(int)cash+(int)gained-(int)paid);
    if (result!=OKAY) {
        assert(!days && !paid && !gained && cash==R.cash && debt==R.debt && pending==notes());
        assert(store==inventory() && !memcmp(supply,R.supply,sizeof supply));
        ++b.refused;
        b.short_cash+=result==SHORT_CASH;
        b.refused_note+=result==WAIT_DUE;
        b.refused_sale+=code==ACT_SELL_GOOD;
        b.refused_stock+=result==NO_STOCK;
        return result;
    }
    assert(!R.ending && !R.fine);
    if (code==ACT_CREDIT) {
        assert(!days && !debt && gained==principal[arg] && R.debt==due[arg] && R.deadline==term[arg]);
        b.borrowed+=gained;
        b.min_cash=R.cash;
        b.assets_at_credit=cash;
    } else if (code==ACT_BUY_GOOD) {
        unsigned quantity=count ? count : 1;
        assert(!days && paid==quantity*R.act_cost && gained==0);
        assert(R.supply[arg]+quantity==supply[arg] && inventory()==store+quantity);
        b.bought+=paid;
    } else if (code==ACT_SELL_GOOD) {
        unsigned quantity=count ? count : 1;
        assert(!days && gained==quantity*R.act_value && paid==0);
        assert(R.supply[arg]==supply[arg]+quantity && inventory()+quantity==store);
        b.sale+=gained;
        b.sales+=quantity;
    } else if (code==ACT_LEND) {
        assert(!days && paid==26 && R.maturity[arg]==4 && gained==0);
        assert(notes()==pending+R.claim[arg]);
        b.lent+=paid;
    } else if (code==ACT_WITHDRAW) {
        assert(!days && !paid && pit(arg)->cash==SIM_CASH_RESERVE);
        b.transfers+=gained;
    } else if (code==ACT_DEPOSIT) {
        assert(!days && paid==24);
        b.deposits+=paid;
    } else if (code==ACT_SETTLE) {
        assert(!days && paid==debt && !R.debt);
        b.service+=paid;
    } else if (code==ACT_RETIRE) {
        assert(!days && !house.balance && paid==R.act_cost);
        b.retired+=paid;
    } else if (code==ACT_WORK || code==ACT_TRAVEL || code==ACT_WAIT || code==ACT_CANVASS) {
        unsigned explicit=code==ACT_CANVASS ? R.act_cost : 0;
        assert(paid>=explicit);
        b.investment+=explicit;
        b.service+=paid-explicit;
        if (days==1 && debt) {
            if (R.debt>debt) {
                assert(!paid || paid==explicit);
                assert(R.debt==debt+5 && R.deadline==3);
                ++b.breaches;
                b.fees+=5;
            } else if (creditor==MARQUIS_CREDIT && !R.debt && paid==explicit) {
                assert(old_support>support());
                ++b.forfeits;
            } else assert(debt-R.debt==paid-explicit);
        }
        if (code==ACT_WORK) {
            assert(days==1 && R.act_value==(seller==CITY ? 9u : 6u) && gained>=R.act_value);
            b.wages+=R.act_value;
            ++b.jobs;
        } else if (code==ACT_WAIT) b.waits+=days;
        else if (code==ACT_TRAVEL) b.ride+=days;
        if (old_leverage<R.leverage) {
            assert(days==1 && gained>=pending-notes());
            b.recovered+=pending-notes();
            b.closed_notes+=R.leverage-old_leverage;
        }
    } else {
        assert(!days && paid==R.act_cost);
        b.investment+=paid;
    }
    if (b.borrowed && R.cash<b.min_cash) b.min_cash=R.cash;
    if (R.heat>b.heat_peak) b.heat_peak=R.heat;
    return result;
}

static void act(unsigned code,unsigned arg)
{
    assert(order(code,arg,0)==OKAY);
}

static void ride(unsigned place)
{
    unsigned days=campaign_turns(R.home,R.posts[place]), before=R.turn;
    act(ACT_TRAVEL,R.posts[place]);
    assert(R.turn==before+days && R.where==place);
}

static void open_draw(uint16_t seed,unsigned note,const char *mode)
{
    start(seed,note,mode);
    act(ACT_WITHDRAW,HOME_PIT);
    b.draw=R.cash;
    assert(b.draw+SIM_CASH_RESERVE==b.repaired_till);
    assert(order(ACT_WITHDRAW,HOME_PIT,0)==NO_TRANSFER);
}

/* Spend no time on a refused order. During the wait-only comparison apply
 * urgent wages after the initial deadline, so eventual recovery is visible. */
static unsigned fund(unsigned code,unsigned arg,unsigned price,unsigned policy)
{
    unsigned response=order(code,arg,0);
    if (response!=SHORT_CASH) return response;
    while (R.cash<price && R.turn<FUND_LIMIT) {
        if (policy==WAIT && R.turn<30) act(ACT_WAIT,1);
        else act(ACT_WORK,0);
    }
    return R.cash<price ? SHORT_CASH : order(code,arg,0);
}

static unsigned steward(void)
{
    unsigned best=1;
    for (unsigned i=2;i<STAFF;++i) {
        unsigned rating=campaign_ability(i,RED_PIT), current=campaign_ability(best,RED_PIT);
        if (rating>current || (rating==current && R.officer[i].cost<R.officer[best].cost)) best=i;
    }
    return best;
}

static void sell_receipts(void)
{
    for (unsigned good=0;good<RAW;++good) {
        unsigned qty=campaign_lot_limit(ACT_SELL_GOOD,good);
        if (qty) assert(order(ACT_SELL_GOOD,good,qty)==OKAY);
    }
}

static void state(const char *key)
{
    int equity=R.cash-R.debt-(house.loan==TITHES ? 0 : house.balance);
    printf(",\"%s\":{\"shift\":%u,\"cash\":%u,\"home_balance\":%u,\"home_paid\":%u,"
           "\"city_balance\":%u,\"city_due_in\":%u,\"heat\":%u,\"equity\":%d,"
           "\"ore_sold\":%u,\"receipts\":%u,\"expenses\":%u,\"lev\":%u,\"goods\":[",
           key,R.turn,R.cash,house.balance,house.paid,R.debt,R.deadline,R.heat,equity,
           R.extracted,R.receipts,R.expenses,R.leverage);
    for (unsigned i=0;i<GOODS;++i) printf("%s%u",i ? "," : "",R.inventory[i]);
    printf("],\"pits\":[");
    for (unsigned i=0;i<2;++i) {
        const Holding *h=&R.site[i];
        const SimState *s=pit(i);
        printf("%s{\"till\":%u,\"arrears\":%u,\"gross\":%u,\"service\":%u,\"remitted\":%u,"
               "\"mail_cash\":%u,\"mail_cargo\":%u,\"mail_due_in\":%u,\"pending_cargo\":%u,"
               "\"fault\":%u,\"reported_at\":%u,\"reported_units\":%u,\"reported_fault\":%u}",
               i ? "," : "",h->owned ? s->cash : 0,h->owned ? s->debt : 0,h->earned,h->spent,h->remitted,
               h->bag,h->due ? h->letter.cargo : 0,h->due,h->cargo,
               h->fault,h->known.tick,h->known.units,h->known.fault);
    }
    printf("]}");
}

static void accounts(void)
{
    unsigned named=b.wages+b.borrowed+b.sale+b.transfers+b.recovered;
    assert(R.receipts>=named);
    assert(R.expenses==b.bought+b.investment+b.lent+b.service+b.deposits+b.retired);
    printf(",\"account\":{\"wages\":%u,\"jobs\":%u,\"waits\":%u,\"ride\":%u,\"borrowed\":%u,"
           "\"city_service\":%u,\"breach_events\":%u,\"fees\":%u,\"forfeits\":%u,\"trade_cash\":%u,"
           "\"trade_units\":%u,\"goods_paid\":%u,\"invested\":%u,\"refused\":%u,\"short_cash\":%u,"
           "\"wait_due\":%u,\"sell_refused\":%u,\"empty_shelf\":%u,\"draws\":%u,\"lent\":%u,"
           "\"loan_receipts\":%u,\"matured\":%u,\"credit_cash_floor\":%u,\"cash_before_credit\":%u,"
           "\"heat_peak\":%u,\"mail_receipts\":%u,\"deposits\":%u,\"retired\":%u}",
           b.wages,b.jobs,b.waits,b.ride,b.borrowed,b.service,b.breaches,b.fees,b.forfeits,b.sale,b.sales,b.bought,
           b.investment,b.refused,b.short_cash,b.refused_note,b.refused_sale,b.refused_stock,b.transfers,b.lent,b.recovered,
           b.closed_notes,b.min_cash,b.assets_at_credit,b.heat_peak,R.receipts-named,b.deposits,b.retired);
}

static void line(const char *kind,const char *policy)
{
    printf("{\"case\":\"%s\",\"seed\":\"%04X\",\"note\":%u,\"policy\":\"%s\"",kind,R.seed,house.loan,policy);
}

static void opening_fields(void)
{
    printf(",\"opening\":{\"fuel\":%u,\"wreck_till\":%u,\"wreck_tick\":%u,\"report_tick\":%u,\"drum\":%u,"
           "\"advance\":%u,\"due\":%u,\"fitting\":%u,\"repaired_till\":%u,\"draw\":%u,\"market\":%u}",
           b.fuel,b.pit_at_wreck,b.field_tick,b.report_tick,b.drum,b.advance,b.opening_due,b.fitting,b.repaired_till,b.draw,b.market);
}

static void expansion(uint16_t seed,unsigned note,unsigned policy)
{
    open_draw(seed,note,policies[policy]);
    line("expansion",policies[policy]);
    opening_fields();
    assert(fund(ACT_LOCAL_BUILD,HOME_PIT,GALLERY,WORK)==OKAY);
    unsigned early=R.turn;
    assert(fund(ACT_HIRE,0,R.officer[0].cost,WORK)==OKAY);
    act(ACT_ASSIGN,1);
    ride(CITY);
    state("city_arrival");
    if (policy>=BANK_CREDIT && policy<=MARQUIS_CREDIT) {
        act(ACT_CREDIT,policy);
        assert(order(ACT_CREDIT,policy,0)==WAIT_DUE);
    } else if (policy==SELL) sell_receipts();
    ride(RED_PIT);
    unsigned lease=campaign_price(RED_PIT);
    unsigned bought=fund(ACT_BUY,RED_PIT,lease,policy);
    unsigned lease_turn=R.turn, gallery_turn=0, commissioned=0;
    if (bought==OKAY && fund(ACT_LOCAL_BUILD,RED_PIT,GALLERY,policy)==OKAY) {
        gallery_turn=R.turn;
        unsigned o=steward();
        if (fund(ACT_HIRE,o,R.officer[o].cost,policy)==OKAY) {
            act(ACT_ASSIGN,(RED_PIT<<3)|(o+1));
            commissioned=1;
        }
    }
    state("red_ready");
    unsigned launch_jobs=b.jobs, launch_wages=b.wages, launch_cost=b.investment;
    ride(CITY);
    unsigned post_arrival=R.turn;
    unsigned followup=post_arrival+ACCOUNT_SHIFTS;
    assert(post_arrival<MATCHED_SHIFT);
    while (R.turn<=followup || R.turn<=MATCHED_SHIFT) {
        if (policy==SELL) sell_receipts();
        if (R.turn==followup) {
            state("followup");
            accounts();
        }
        if (R.turn==MATCHED_SHIFT) state("shift_42");
        if (R.turn>=followup && R.turn>=MATCHED_SHIFT) break;
        act(ACT_WAIT,1);
    }
    printf(",\"home_gallery_shift\":%u,\"red_lease_price\":%u,\"red_lease_shift\":%u,"
           "\"red_gallery_shift\":%u,\"commissioned\":%u,\"launch_jobs\":%u,\"launch_wages\":%u,"
           "\"launch_cost\":%u,\"audit\":%u,\"home_sales\":%u",
           early,lease,lease_turn,gallery_turn,commissioned,launch_jobs,launch_wages,launch_cost,house.inspected,house.sales);
    if (house.balance && house.loan!=TITHES) {
        unsigned before=R.turn;
        ride(HOME_PIT);
        unsigned payoff=house.balance;
        unsigned response=order(ACT_RETIRE,0,0);
        assert(response==OKAY || response==CLOSED || response==SHORT_CASH);
        printf(",\"voluntary_retirement\":{\"travel_shifts\":%u,\"quoted\":%u,\"paid\":%u,\"response\":%u,"
               "\"cash_left\":%u,\"founding_balance_left\":%u}",
               R.turn-before,payoff,b.retired,response,R.cash,house.balance);
    }
    puts("}");
}

static void audit_inspection(uint16_t seed)
{
    open_draw(seed,GROWTH_NOTE,"skip_gallery");
    while (house.sales<2 && R.turn<12) act(ACT_WAIT,1);
    assert(house.sales>=2 && house.inspected==((seed&1u) ? AUDIT_CALLED : AUDIT_NONE));
    line("growth_inspection","skip_gallery");
    opening_fields();
    printf(",\"audit\":%u,\"penalty\":%u",house.inspected,house.balance+house.paid-b.opening_due);
    state("after_second_sale");
    puts("}");
}

/* Legal but deliberate illiquidity. Wages, purchases and missed service
 * are earned or ordered through the same entry points as the expansion. */
static void delinquency(uint16_t seed,unsigned lender,unsigned pledge)
{
    open_draw(seed,GROWTH_NOTE,pledge ? "patron_pledge" : policies[lender]);
    while (R.turn<24) act(ACT_WAIT,1);
    ride(CITY);
    if (pledge) {
        unsigned ward=DISTRICT;
        assert(fund(ACT_BUY,ward,campaign_price(ward),WORK)==OKAY);
        for (unsigned i=0;i<3;++i)
            assert(fund(ACT_CANVASS,0,campaign_canvass_price(0),WORK)==OKAY);
        assert(R.votes[0]);
    }
    line("delinquency",scenario);
    state("before_credit");
    act(ACT_CREDIT,lender);
    assert(order(ACT_CREDIT,lender,0)==WAIT_DUE);
    for (unsigned ware=0;ware<GOODS;++ware) {
        unsigned quantity=campaign_lot_limit(ACT_BUY_GOOD,ware);
        if (quantity) assert(order(ACT_BUY_GOOD,ware,quantity)==OKAY);
    }
    state("after_stock_buy");
    for (unsigned i=0;i<term[lender]+3;++i) act(ACT_WAIT,1);
    state("after_deadline");
    unsigned short_settlement=order(ACT_SETTLE,0,0);
    /* An immediate full settlement is possible if signed cash arrives.
     * Otherwise take urgent city wages without liquidating the stock. */
    assert(short_settlement==SHORT_CASH || short_settlement==ALREADY || short_settlement==OKAY);
    unsigned before=b.jobs, missed=b.breaches, cash_deduct=b.service;
    while (R.debt && b.jobs<before+54u) act(ACT_WORK,0);
    state("recovered");
    printf(",\"wage_recovery_shifts\":%u,\"misses_before_recovery\":%u,\"service_before_recovery\":%u,"
           "\"settlement_response\":%u,\"support\":%u",b.jobs-before,missed,cash_deduct,short_settlement,support());
    accounts();
    puts("}");
}

static void exchange(uint16_t seed,unsigned stress)
{
    open_draw(seed,GROWTH_NOTE,stress ? "earned_stock" : "round_trip");
    assert(fund(ACT_LOCAL_BUILD,HOME_PIT,GALLERY,WORK)==OKAY);
    ride(CITY);
    unsigned good=CINDER;
    line("exchange",scenario);
    state("arrival");
    while (R.cash<R.price[good]) act(ACT_WORK,0);
    unsigned start_cash=R.cash, buy=R.price[good], bid=campaign_offer(good), clock=R.turn;
    act(ACT_BUY_GOOD,good);
    act(ACT_SELL_GOOD,good);
    assert(R.turn==clock && R.cash==start_cash-buy+bid && bid<buy);
    printf(",\"same_shift_ask\":%u,\"same_shift_bid\":%u",buy,bid);
    if (stress) {
        /* Set aside the actual mineral delivered by mail. Cinder is
         * acquired through the market until the House warehouse is full. */
        unsigned bought=0, refill_checks=0, min_bid=255, max_bid=0;
        unsigned days=R.turn;
        while (R.inventory[good]<99 && R.turn<days+300u) {
            unsigned n=campaign_lot_limit(ACT_BUY_GOOD,good);
            if (n) {
                assert(order(ACT_BUY_GOOD,good,n)==OKAY);
                bought+=n;
            }
            if (!R.supply[good] && R.inventory[good]<99 && !refill_checks) {
                assert(order(ACT_BUY_GOOD,good,0)==NO_STOCK);
                ++refill_checks;
            }
            if (R.inventory[good]<99) act(ACT_WORK,0);
            if (campaign_offer(good)<min_bid) min_bid=campaign_offer(good);
            if (campaign_offer(good)>max_bid) max_bid=campaign_offer(good);
        }
        assert(R.inventory[good]==99);
        act(ACT_WORK,0);
        while (R.supply[good]<3) act(ACT_WORK,0);
        unsigned shelf=R.supply[good], quantity=campaign_lot_limit(ACT_SELL_GOOD,good);
        unsigned fixed=campaign_offer(good), phase=R.turn, prior=b.sale;
        assert(quantity+shelf==99 && quantity>1);
        assert(order(ACT_SELL_GOOD,good,1)==OKAY && campaign_offer(good)==fixed);
        assert(order(ACT_SELL_GOOD,good,quantity-1)==OKAY);
        assert(R.supply[good]==99 && campaign_offer(good)==fixed && R.turn==phase);
        assert(order(ACT_SELL_GOOD,good,0)==FULL && R.inventory[good]==shelf);
        unsigned sale=b.sale-prior;
        for (unsigned i=0;i<6;++i) act(ACT_WAIT,1);
        printf(",\"stock_bought\":%u,\"stocking_shifts\":%u,\"market_shelf_before\":%u,\"market_shelf_6_later\":%u,"
               "\"full_lot_units\":%u,\"flat_bid\":%u,\"full_lot_cash\":%u,\"minimum_observed_bid\":%u,"
               "\"maximum_observed_bid\":%u",bought,phase-days,shelf,R.supply[good],quantity,fixed,sale,min_bid,max_bid);
    }
    state("end");
    accounts();
    puts("}");
}

/* The lender and the idle control take the same note and the same 24
 * shifts. Offer every $26 advance that the actual signing cash can cover.
 */
static void lending(uint16_t seed,unsigned active,unsigned issue)
{
    const char *mode=active ? (issue ? "staff_lend" : "staff_idle") : (issue ? "bare_lend" : "bare_idle");
    open_draw(seed,GROWTH_NOTE,mode);
    if (active) {
        assert(fund(ACT_LOCAL_BUILD,HOME_PIT,GALLERY,WORK)==OKAY);
        assert(fund(ACT_HIRE,0,R.officer[0].cost,WORK)==OKAY);
        act(ACT_ASSIGN,1);
        assert(fund(ACT_GUARD,HOME_PIT,12,WORK)==OKAY);
    }
    ride(CITY);
    line("lending",mode);
    state("arrival");
    act(ACT_CREDIT,BANK_CREDIT);
    unsigned issued=0, full_renewals=0, patronage=0, stale=0;
    if (issue) assert(order(ACT_LEND,0,0)==OKAY);
    if (issue) assert(order(ACT_LEND,0,0)==WAIT_DUE);
    for (unsigned round=0;round<6;++round) {
        unsigned claims=0;
        for (unsigned ward=0;issue && ward<WARDS;++ward) {
            if (!round && !ward) { ++issued; ++claims; continue; }
            unsigned price=campaign_lending_quote(ward);
            unsigned renewed=(R.loan_terms>>ward)&1u;
            assert(price==(unsigned)(34+R.dynasty[ward]) || (renewed && price==22));
            unsigned result=order(ACT_LEND,ward,0);
            if (result==SHORT_CASH) continue;
            assert(result==OKAY && R.claim[ward]==price);
            ++claims;
            ++issued;
            patronage+=price==22;
            full_renewals+=renewed && price>26;
            stale+=renewed && price>26 && R.site[0].fault && !R.site[0].known.fault;
        }
        unsigned prior=R.leverage, payment=notes(), collected=b.recovered;
        for (unsigned i=0;i<3;++i) act(ACT_WAIT,1);
        assert(R.leverage==prior && notes()==payment);
        act(ACT_WAIT,1);
        assert(R.leverage==prior+claims && !notes() && b.recovered==collected+payment);
    }
    assert(issued==b.closed_notes);
    state("end");
    printf(",\"issued\":%u,\"full_renewals\":%u,\"patronage_renewals\":%u,\"renewed_on_stale_report\":%u,"
           "\"note_net\":%d",issued,full_renewals,patronage,stale,(int)b.recovered-(int)b.lent);
    accounts();
    puts("}");
}

static void reserve(uint16_t seed)
{
    open_draw(seed,GROWTH_NOTE,"draw_protection");
    line("reserve",scenario);
    state("drawn");
    assert(R.cash>=24);
    unsigned before=R.cash, till=pit(0)->cash;
    act(ACT_DEPOSIT,HOME_PIT);
    assert(R.cash+24==before && pit(0)->cash==till+24);
    act(ACT_WITHDRAW,HOME_PIT);
    assert(R.cash==before && pit(0)->cash==till);
    act(ACT_WAIT,1);
    assert(pit(0)->cash>=SIM_CASH_RESERVE && !pit(0)->debt && R.site[0].units);
    state("worked");
    accounts();
    puts("}");
}

static void sample(uint16_t seed,unsigned reference)
{
    for (unsigned n=REPAIR_NOTE;n<=TITHES;++n)
        for (unsigned p=0;p<POLICIES;++p) expansion(seed,n,p);
    audit_inspection(seed);
    for (unsigned i=1;i<=3;++i) delinquency(seed,i,0);
    if (reference) {
        delinquency(seed,MARQUIS_CREDIT,1);
        reserve(seed);
    }
    exchange(seed,reference);
    for (unsigned active=0;active<2;++active)
        for (unsigned issue=0;issue<2;++issue) lending(seed,active,issue);
}

int main(int argc,char **argv)
{
    if (argc==3 && !strcmp(argv[1],"--trace")) {
        char *end;
        unsigned long value=strtoul(argv[2],&end,16);
        if (*end || end==argv[2] || value>65535) return 2;
        trace=1;
        fprintf(stderr,"seed,scenario,note,from,to,place,action,arg,lot,result,cash_before,cash_after,paid,gained,debt_before,debt_after,deadline_before,deadline_after,heat_before,heat_after,stock_before,stock_after,home_mail,red_mail\n");
        sample((uint16_t)value,1);
    } else if (argc==2 && !strcmp(argv[1],"--verify-all")) {
        for (unsigned i=0;i<65536u;++i) sample((uint16_t)i,0);
    } else if (argc==1 || (argc==2 && !strcmp(argv[1],"--refs"))) {
        for (unsigned i=0;i<sizeof refs/sizeof *refs;++i) sample(refs[i],1);
        if (argc==1) {
            /* An odd stride avoids duplicates across the 16-bit seed space. */
            unsigned count=0;
            for (unsigned i=1;count<256;++i) {
                uint16_t seed=(uint16_t)(0x51a7u+40503u*i);
                unsigned unique=1;
                for (unsigned j=0;j<sizeof refs/sizeof *refs;++j) unique&=seed!=refs[j];
                if (unique) { sample(seed,0); ++count; }
            }
        }
    } else return 2;
    return 0;
}
