/* ONO-153. Link the original host model and reuse the established fresh
 * opening and capital policies from ONO-143. Only the audit adds orders. */
#define main undertaking_returns_main
#include "../returns/returns.c"
#undef main
#include "tenders.h"

enum { FIRST=22, MID=24, END=42 };
enum { KEEP, LIQUIDATE, CITY_WORK, BARE_CITY_WORK, MANUFACTURE, STAGGER, MARKET_POLICIES };
static const char *const names[]={"hold","liquidate","wage","bare_work","maker","stagger"};

#if MARKET_SHIFT
uint16_t market_lot_value(uint8_t ware,uint8_t shelf,uint8_t count);
#else
static uint16_t market_lot_value(uint8_t ware,uint8_t shelf,uint8_t count)
{
    (void)shelf;
    return (uint16_t)campaign_offer(ware)*count;
}
#endif

static void do_order(uint8_t code,uint8_t arg)
{
    unsigned result=campaign_act(code,arg);
    if (result!=OKAY)
        fprintf(stderr,"%04X shift %u order %u/%u returned %u\n",R.seed,R.turn,code,arg,result);
    assert(result==OKAY);
}

static unsigned do_sale(uint8_t good,uint8_t count)
{
    unsigned before=R.cash, received=R.receipts, turn=R.turn;
    assert(count && campaign_lot_check(ACT_SELL_GOOD,good,count)==OKAY);
    unsigned proceeds=market_lot_value(good,R.supply[good],count);
    assert(campaign_lot(ACT_SELL_GOOD,good,count)==OKAY);
    unsigned total=received+proceeds;
    assert(R.cash==before+proceeds && R.receipts==(total>65535u ? 65535u : total) && R.turn==turn);
    return proceeds;
}

static unsigned goods_held(void)
{
    unsigned n=0;
    for (uint8_t g=0;g<RAW;++g) n+=R.inventory[g];
    return n;
}

typedef struct {
    unsigned raw_sales, raw_sold, ware_sales, batches, retained_inputs;
    unsigned input_cash, input_opportunity, capital_cash, maintenance_cash, wages;
} Strategy;

static void liquidate(Strategy *s,int prefer_full_bid)
{
    for (uint8_t g=0;g<RAW;++g) {
        uint8_t n=campaign_lot_limit(ACT_SELL_GOOD,g);
        if (prefer_full_bid) {
            unsigned base=campaign_offer(g);
            while (n && market_lot_value(g,R.supply[g],n)<base*n) --n;
        }
        if (!n) continue;
        s->raw_sales+=do_sale(g,n);
        s->raw_sold+=n;
    }
}

static void manufacture(Strategy *s,uint8_t ward)
{
    uint8_t good=GLASS+ward,id=DISTRICT+ward,fit=ward ? TWIN_PHIAL : TWIN_MOULD;
    const uint8_t ingredients[]={campaign_supplies(good,0),campaign_supplies(good,1)};
    if (!R.site[id].owned) {
        /* Keep enough cash to fit the mould as well as lease the works. */
        unsigned bill=campaign_price(id)+R.price[GLASS]+(ward ? 18u : 16u);
        if (!R.supply[GLASS] || R.cash<bill) return;
        unsigned before=R.cash;
        do_order(ACT_BUY,id);
        do_order(ACT_BUY_GOOD,GLASS);
        do_order(ACT_FIT,fit);
        s->capital_cash+=before-R.cash;
    }
    if (R.site[id].fault) {
        if (R.cash<campaign_bill(id)) return;
        unsigned before=R.cash;
        do_order(ACT_REPAIR,id);
        s->maintenance_cash+=before-R.cash;
    }
    uint8_t output=socket_output(ward);
    if (R.supply[good]+output>99u) return;
    unsigned inputs=0, held_value=0;
    for (unsigned i=0;i<2;++i) {
        uint8_t material=ingredients[i];
        if (R.inventory[material]) {
            if (R.supply[material]<99u)
                held_value+=market_lot_value(material,R.supply[material],1);
        } else {
            if (!R.supply[material]) return;
            inputs+=R.price[material];
        }
    }
    if (R.cash<inputs || market_lot_value(good,R.supply[good],output)<=inputs+held_value) return;
    for (unsigned i=0;i<2;++i) {
        uint8_t material=ingredients[i];
        if (R.inventory[material]) ++s->retained_inputs;
        else do_order(ACT_BUY_GOOD,material);
    }
    s->input_cash+=inputs;
    s->input_opportunity+=held_value;
    do_order(ACT_MAKE,ward);
    assert(R.inventory[good]==output);
    s->ware_sales+=do_sale(good,output);
    ++s->batches;
}

static void market_campaign(uint16_t seed,unsigned policy)
{
    unsigned bare=policy==BARE_CITY_WORK;
    trial=(Trial){.limit=END,.policy=bare ? BARE_WORK : TWO_WAIT,.work=bare,
        .home_gallery=NONE,.red_lease=NONE,.red_gallery=NONE,.red_ready=NONE,.city_arrival=NONE,
        .project_ready=NONE,.payback=NONE};
    open_house(seed);
    setup(trial.policy);
    assert(R.where==CITY && R.turn<=FIRST && (bare || R.site[RED_PIT].owned));
    while (R.turn<FIRST) idle();

    unsigned first_cash=R.cash, first_stock=goods_held(), first_sales=0, mid_cash=0;
    uint8_t ward=R.inventory[ICHOR]>R.inventory[CINDER];
    Strategy s={.wages=trial.wages};
    for (;;) {
        if (policy==LIQUIDATE || policy==STAGGER)
            liquidate(&s,policy==STAGGER && R.turn<END);
        if (policy==MANUFACTURE && R.turn<END) manufacture(&s,ward);
        if (R.turn==FIRST) first_sales=s.raw_sales;
        if (R.turn==MID) mid_cash=R.cash;
        if (R.turn==END) break;
        if (policy==CITY_WORK || bare) {
            do_order(ACT_WORK,0);
            assert(R.act_value==9);
            s.wages+=R.act_value;
        } else do_order(ACT_WAIT,1);
    }
    assert(R.turn==END && R.receipts==R.cash+R.expenses);
    printf("%04X,%s,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%d,%u\n",
        seed,names[policy],first_cash,first_stock,first_sales,mid_cash,R.cash,goods_held(),
        s.raw_sales,s.raw_sold,s.ware_sales,s.batches,s.retained_inputs,s.input_cash,s.input_opportunity,
        s.capital_cash,(int)s.ware_sales-(int)(s.input_cash+s.capital_cash+s.maintenance_cash),s.wages);
}

static void city_fixture(uint16_t seed,uint8_t turn)
{
    campaign_start(seed);
    R.ready=1;
    R.where=CITY;
    R.home=R.posts[CITY];
    R.cash=R.receipts=1000;
    R.turn=turn;
    campaign_market();
}

/* Price expectation walks each individual shelf address directly so it
 * does not share the bounded-run arithmetic in the candidate. */
static unsigned expected_bid(uint8_t good,unsigned shelf)
{
    unsigned base=campaign_offer(good);
#if MARKET_SHIFT
    unsigned public_stock[]={8,8,8,3,3,2,1};
    if (R.industry<RAW) public_stock[R.industry]=11;
    unsigned width=1u<<(good<RAW ? MARKET_SHIFT : MARKET_MADE_SHIFT), anchor=public_stock[good];
    if (shelf>=anchor+3u*width) return base<4u ? !!base : base/4u;
    if (shelf>=anchor+2u*width) return base<2u ? !!base : base/2u;
    if (shelf>=anchor+width) return base-base/4u;
#else
    (void)shelf;
#endif
    return base;
}

static unsigned expected_total(uint8_t good,unsigned shelf,unsigned count)
{
    unsigned total=0;
    for (unsigned i=0;i<count;++i) total+=expected_bid(good,shelf+i);
    return total;
}

static void refuses(uint8_t good,uint8_t n,uint8_t reason)
{
    Realm before=R;
    assert(campaign_lot_check(ACT_SELL_GOOD,good,n)==reason);
    assert(!memcmp(&R,&before,sizeof R));
    assert(campaign_lot(ACT_SELL_GOOD,good,n)==reason);
    assert(!memcmp(&R,&before,sizeof R));
}

static void check_lots(void)
{
    city_fixture(0x51a7,FIRST);
    for (uint8_t good=0;good<GOODS;++good) {
        for (unsigned shelf=0;shelf<100;++shelf) {
            R.inventory[good]=99;
            R.supply[good]=shelf;
            Realm before=R, singles=R;
            for (unsigned n=1;n+shelf<=99;++n) {
                R=singles;
                do_order(ACT_SELL_GOOD,good);
                singles=R;
                R=before;
                assert(do_sale(good,n)==expected_total(good,shelf,n));
                assert(!memcmp(&R,&singles,sizeof R));
            }
            refuses(good,1,shelf ? FULL : NEED_GOODS);
            R=before;
            if (shelf) {
                unsigned cost=R.price[good];
                unsigned cash=R.cash;
                --R.inventory[good];
                do_order(ACT_BUY_GOOD,good);
                assert(do_sale(good,1)<cost && R.cash<cash && R.supply[good]==shelf);
            }
            R=before;
        }
    }

    /* All warehouse and shelf pairs with a varying purse limit. The
     * independent oracle advances one marginal unit up to the first refusal. */
    uint8_t good=R.industry<RAW ? R.industry : SALT;
    for (unsigned held=0;held<100;++held) {
        for (unsigned shelf=0;shelf<100;++shelf) {
            unsigned room=(held*17u+shelf*29u)%135u;
            unsigned fill=0, total=0;
            R.inventory[good]=held;
            R.supply[good]=shelf;
            R.cash=65535u-room;
            while (fill<held && shelf+fill<99u) {
                unsigned next=expected_bid(good,shelf+fill);
                if (total+next>room) break;
                total+=next;
                ++fill;
            }
            Realm before=R;
            assert(campaign_lot_limit(ACT_SELL_GOOD,good)==fill);
            if (fill<99u) refuses(good,fill+1u,fill==held ? NEED_GOODS : FULL);
            assert(!memcmp(&R,&before,sizeof R));
            if (fill) assert(do_sale(good,fill)==total);
        }
    }
    city_fixture(0x51a7,FIRST);
    R.inventory[SEAL]=99;
    R.supply[SEAL]=0;
    R.price[SEAL]=255;
    unsigned price=expected_total(SEAL,0,99);
    R.cash=65535u-price;
    R.receipts=65534u;
    assert(campaign_lot(ACT_SELL_GOOD,SEAL,99)==OKAY && R.cash==65535u && R.receipts==65535u);
    R.price[SEAL]=2;
    refuses(SEAL,1,CLOSED);
    refuses(SEAL,0,BAD_SITE);
    refuses(SEAL,100,BAD_SITE);
}

static void probes(void)
{
    puts("case,shift,before,sold,proceeds,after,shelf_after,shelf_six_later,last_bid");
    check_lots();
    city_fixture(0x51a7,FIRST);
    R.heat=0;
    R.cash=323;
    R.receipts=739;
    R.expenses=416;
    R.inventory[ICHOR]=21;
    R.supply[ICHOR]=8;
    R.price[ICHOR]=21;
    unsigned exact=do_sale(ICHOR,21);
    unsigned last=R.act_value;
    assert(last==expected_bid(ICHOR,28));
    assert(R.turn==FIRST && R.supply[ICHOR]==29 && R.receipts==R.cash+R.expenses);
    unsigned after=R.cash;
    for (unsigned n=0;n<6;++n) {
        unsigned shelf=R.supply[ICHOR];
        do_order(ACT_WAIT,1);
        assert(R.supply[ICHOR]+(R.turn%3u==0 && R.trade==ICHOR)==shelf);
    }
    printf("recorded_lot,22,323,21,%u,%u,29,%u,%u\n",exact,after,R.supply[ICHOR],last);

    city_fixture(0x51a7,FIRST);
    R.inventory[CINDER]=99;
    R.supply[CINDER]=8;
    R.price[CINDER]=11;
    unsigned full=campaign_lot_limit(ACT_SELL_GOOD,CINDER);
    assert(full==91);
    refuses(CINDER,full+1u,FULL);
    unsigned proceeds=do_sale(CINDER,full);
    last=R.act_value;
    after=R.cash;
    refuses(CINDER,1,FULL);
    for (unsigned n=0;n<6;++n) {
        unsigned shelf=R.supply[CINDER];
        do_order(ACT_WAIT,1);
        assert(R.supply[CINDER]+(R.turn%3u==0 && R.trade==CINDER)==shelf);
    }
    printf("prepared_capacity,22,1000,91,%u,%u,99,%u,%u\n",proceeds,after,R.supply[CINDER],last);

    /* Between sixth bells the trade draw stays fixed. Verify both a
     * real drawdown and the independent raw and finished restock cadence. */
    city_fixture(0x51a7,25);
    R.trade=ICHOR;
    R.supply[ICHOR]=29;
    R.supply[CINDER]=R.supply[GLASS]=0;
    do_order(ACT_WAIT,1);
    assert(R.turn==26 && R.supply[ICHOR]==29 && R.supply[CINDER]==1 && R.supply[GLASS]==1);
    do_order(ACT_WAIT,1);
    assert(R.turn==27 && R.supply[ICHOR]==28 && R.supply[CINDER]==2 && R.supply[GLASS]==1);
    do_order(ACT_WAIT,1);
    assert(R.turn==28 && R.supply[ICHOR]==28 && R.supply[CINDER]==3 && R.supply[GLASS]==2);
}

static void family(uint16_t seed,unsigned shelf)
{
    city_fixture(seed,FIRST-1);
    uint8_t ward=1,good=TONIC;
    Tender quote;
    do_order(ACT_BUY,DISTRICT+ward);
    tender_quote(ward,0,&quote);
    assert(quote.cash_result==NOT_READY && !quote.train);
    unsigned expenses=R.expenses;
    do_order(ACT_CONNECT,rail_pair(CITY,quote.station));
    unsigned line_cost=R.expenses-expenses;
    assert(R.turn==FIRST);
    R.supply[good]=shelf;
    R.inventory[good]=2;
    tender_quote(ward,0,&quote);
    assert(quote.train==1 && quote.cash_result==OKAY && quote.support_result==OKAY);
    assert(quote.price==R.price[good] && quote.fee==quote.price+12u && quote.support==quote.price-6u);
    Realm prepared=R;

    unsigned retail=do_sale(good,1);
    do_order(ACT_WORK,0);
    assert(R.turn==FIRST+1 && R.act_value==9 && R.inventory[good]==1);
    unsigned retail_with_work=R.cash-prepared.cash;
    R=prepared;
    do_order(ACT_INVOICE,ward);
    assert(R.turn==FIRST+1 && R.inventory[good]==1 && R.act_value==quote.fee);
    unsigned invoice=R.cash-prepared.cash;
    tender_quote(ward,0,&quote);
    assert(quote.done && quote.cash_result==ALREADY && quote.support_result==ALREADY);
    assert(campaign_act(ACT_SPONSOR,ward)==ALREADY);
    do_order(ACT_WAIT,1);
    tender_quote(ward,0,&quote);
    assert(R.turn==MID && !quote.done && quote.cash_result==NOT_READY);

    R=prepared;
    do_order(ACT_SPONSOR,ward);
    assert(R.turn==FIRST+1 && R.inventory[good]==1);
    unsigned sponsored=R.cash-prepared.cash, votes=R.votes[ward];
    R=prepared;
    do_order(ACT_WAIT,1);
    unsigned ordinary=R.cash-prepared.cash, waiting_votes=R.votes[ward];
    assert(invoice>ordinary && sponsored>ordinary && retail_with_work==retail+9u+ordinary);
    printf("%04X,%u,%u,%u,%u,%u,%u,%d\n",seed,shelf,line_cost,retail,
        retail_with_work-ordinary,invoice-ordinary,sponsored-ordinary,(int)votes-(int)waiting_votes);
}

static void rows(uint16_t seed,int which)
{
    if (which) {
        family(seed,3);
        family(seed,19);
    } else {
        for (unsigned p=0;p<MARKET_POLICIES;++p) market_campaign(seed,p);
    }
}

int main(int argc,char **argv)
{
    if (argc!=3) return 2;
    if (!strcmp(argv[1],"probes")) {
        probes();
        return 0;
    }
    int freight=!strcmp(argv[1],"freight");
    if (!freight && strcmp(argv[1],"campaigns")) return 2;
    if (freight)
        puts("seed,shelf,line_cost,retail,retail_work,invoice,sponsor,sponsor_vote_net");
    else
        puts("seed,policy,cash_22_before,raw_22_before,first_spot_cash,cash_24,cash_42,raw_42,"
             "raw_sales,raw_sold,manufactured_sales,batches,retained_inputs,input_cash,retained_bid_value,"
             "manufacturer_capital,manufacturer_net_before_rent_and_input_value,wages");
    for (unsigned j=0;j<sizeof reference/sizeof *reference;++j) rows(reference[j],freight);
    unsigned wanted=strtoul(argv[2],NULL,10);
    for (unsigned i=1,count=0;count<wanted;++i) {
        uint16_t seed=(uint16_t)(0x51a7u+40503u*i);
        unsigned unique=1;
        for (unsigned j=0;j<sizeof reference/sizeof *reference;++j) unique&=seed!=reference[j];
        if (unique) {
            rows(seed,freight);
            ++count;
        }
    }
    return 0;
}
