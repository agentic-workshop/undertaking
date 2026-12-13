/* ONO-156. Play only the public R8 orders. The shared opening is ONO-143. */
#define main undertaking_returns_main
#include "../returns/returns.c"
#undef main

enum { FIRST=22, END=42, TONIC_WARD=1, PHYSIC=DISTRICT+TONIC_WARD, WINDOWS=7 };
enum { HOLD, RAW_SALES, RAW_WORK, GUEST, HAND, STAFFED, STOCKED, ROUTES };
enum { READY, FAULTED, VACANT, NO_SALT, NO_ICHOR, NO_INPUTS, NO_TOLL, NO_SPACE, STOPS };
static const char *const route_name[]={"hold","raw","raw_work","guest","hand","standing","stocked"};
static const char *const stop_name[]={"made","stop_fault","stop_officer","stop_salt","stop_ichor",
    "stop_both_inputs","stop_toll","stop_space"};

typedef struct {
    unsigned bought[GOODS], sold[GOODS], posted[GOODS], generated[GOODS], goods_in[GOODS];
    unsigned initial[GOODS], pending[GOODS], sold_cash[GOODS];
    unsigned lease, fitting, fitting_part, hire, inputs, toll, repairs, self_repairs;
    unsigned rent, mine_cash, wages, batches, productive_orders, waiting_orders, wage_orders;
    unsigned before_sale_cash, before_sale_tonic, start_cash, start_mine_mail, first_made;
    unsigned stops[STOPS], initial_note, merchant_visits, ichor_change[2][3];
} Flow;

static Flow flow;
static Realm checkpoints[WINDOWS];
static int face_checkpoints[WINDOWS][PITS];
static unsigned reference_stock_trace;

static unsigned in_transit(unsigned id)
{
    const Holding *h=&R.site[id];
    return h->cargo+(h->due ? h->letter.cargo : 0u);
}

static unsigned incoming(unsigned good)
{
    unsigned sum=0;
    for (unsigned id=0;id<TITLES;++id)
        if (R.site[id].owned && R.site[id].product==good) sum+=in_transit(id);
    return sum;
}

static unsigned mine_mail(void)
{
    unsigned total=0;
    for (unsigned id=0;id<PITS;++id) total+=R.site[id].bag+R.site[id].remitted;
    return total;
}

static void record_start(void)
{
    flow=(Flow){.start_cash=R.cash,.start_mine_mail=mine_mail(),.first_made=NONE,.initial_note=house.balance};
    assert(!R.debt && !R.creditor && !R.fine && !R.hearing && !rail_income());
    for (unsigned g=0;g<GOODS;++g) {
        flow.initial[g]=R.inventory[g];
        flow.pending[g]=incoming(g);
    }
}

static void transact(uint8_t code,uint8_t arg,unsigned cost)
{
    unsigned cash=R.cash,received=R.receipts,spent=R.expenses,turn=R.turn;
    unsigned salt=R.inventory[SALT],ichor=R.inventory[ICHOR],tonic=R.inventory[TONIC],glass=R.inventory[GLASS];
    unsigned crafted=R.crafted;
    unsigned make=code==ACT_MAKE, fit=code==ACT_FIT;
    unsigned output=make ? socket_output(TONIC_WARD) : 0;
    unsigned result=campaign_act(code,arg);
    if (result!=OKAY)
        fprintf(stderr,"%04X shift %u order %u/%u returned %u\n",R.seed,turn,code,arg,result);
    assert(result==OKAY && R.act_cost==cost && !R.act_value && R.turn==turn);
    assert(R.act_good==(make ? TONIC : fit ? GLASS : NONE));
    assert(R.cash+cost==cash && R.receipts==received && R.expenses==spent+cost);
    assert(R.inventory[SALT]+make==salt && R.inventory[ICHOR]+make==ichor);
    assert(R.inventory[TONIC]==tonic+output && R.crafted==crafted+output);
    assert(R.inventory[GLASS]+fit==glass);
    ++flow.productive_orders;
    if (make) {
        flow.toll+=cost;
        flow.posted[TONIC]+=output;
        ++flow.batches;
        if (flow.first_made==NONE) flow.first_made=turn;
    }
}

static void trade(uint8_t code,uint8_t good,uint8_t count)
{
    assert(count && campaign_lot_check(code,good,count)==OKAY);
    unsigned cash=R.cash,received=R.receipts,spent=R.expenses,turn=R.turn;
    unsigned held=R.inventory[good],shelf=R.supply[good];
    unsigned buy=code==ACT_BUY_GOOD,unit=buy ? R.price[good] : campaign_offer(good);
    unsigned amount=unit*count;
    assert(campaign_lot(code,good,count)==OKAY && R.turn==turn && R.act_good==good);
    if (buy) {
        assert(R.act_cost==unit && !R.act_value && R.cash+amount==cash);
        assert(R.receipts==received && R.expenses==spent+amount);
        assert(R.inventory[good]==held+count && R.supply[good]+count==shelf);
        flow.bought[good]+=count;
        if (good==GLASS) flow.fitting_part+=amount;
        else flow.inputs+=amount;
    } else {
        assert(R.act_value==unit && !R.act_cost && R.cash==cash+amount);
        assert(R.receipts==received+amount && R.expenses==spent);
        assert(R.inventory[good]+count==held && R.supply[good]==shelf+count);
        flow.sold[good]+=count;
        flow.sold_cash[good]+=amount;
    }
    ++flow.productive_orders;
}

static void sell(uint8_t good)
{
    uint8_t count=campaign_lot_limit(ACT_SELL_GOOD,good);
    if (count) trade(ACT_SELL_GOOD,good,count);
}

static void choose_staff(void)
{
    unsigned best=NONE;
    for (unsigned i=0;i<STAFF;++i) {
        if (R.officer[i].hired || R.officer[i].dead) continue;
        if (best==NONE || campaign_ability(i,PHYSIC)>campaign_ability(best,PHYSIC) ||
            (campaign_ability(i,PHYSIC)==campaign_ability(best,PHYSIC) &&
             R.officer[i].cost<R.officer[best].cost)) best=i;
    }
    assert(best!=NONE);
    flow.hire+=R.officer[best].cost;
    transact(ACT_HIRE,best,R.officer[best].cost);
    transact(ACT_ASSIGN,(PHYSIC<<3)|(best+1),0);
    assert(R.site[PHYSIC].officer==best+1);
}

static void setup_shop(unsigned policy)
{
    if (policy<HAND) return;
    flow.lease=campaign_price(PHYSIC);
    transact(ACT_BUY,PHYSIC,flow.lease);
    trade(ACT_BUY_GOOD,GLASS,1);
    flow.fitting=18;
    transact(ACT_FIT,TWIN_PHIAL,flow.fitting);
    if (policy>=STAFFED) {
        choose_staff();
        transact(ACT_AUTOMATE,TONIC_WARD,0);
        assert(R.site[PHYSIC].autonomous);
    }
}

static void top_up(uint8_t good,unsigned target)
{
    if (R.inventory[good]>=target) return;
    unsigned gap=target-R.inventory[good],available=campaign_lot_limit(ACT_BUY_GOOD,good);
    unsigned count=gap<available ? gap : available;
    if (count) trade(ACT_BUY_GOOD,good,count);
}

static int guest_batch(void)
{
    static const uint8_t recipe[]={SALT,ICHOR};
    unsigned cash_cost=4, worth=4;
    for (unsigned i=0;i<sizeof recipe/sizeof *recipe;++i) {
        uint8_t good=recipe[i];
        if (R.inventory[good]) {
            if (R.supply[good]<99u) worth+=campaign_offer(good);
        } else {
            if (!R.supply[good]) return 0;
            cash_cost+=R.price[good];
            worth+=R.price[good];
        }
    }
    if (R.cash<cash_cost || campaign_offer(TONIC)<=worth || R.supply[TONIC]+R.inventory[TONIC]>=99u)
        return 0;
    for (unsigned i=0;i<sizeof recipe/sizeof *recipe;++i) top_up(recipe[i],1);
    transact(ACT_MAKE,TONIC_WARD,4);
    return 1;
}

static void manage(unsigned policy,unsigned n)
{
    if (policy==HOLD || (policy==STOCKED && R.turn!=FIRST)) return;
    if (policy<=RAW_WORK) {
        for (unsigned g=0;g<RAW;++g) sell(g);
        return;
    }
    if (policy!=STOCKED) sell(TONIC);
    if (!n) {
        for (unsigned g=0;g<RAW;++g) sell(g);
        return;
    }
    Holding *h=&R.site[PHYSIC];
    if (h->fault && policy!=STOCKED) {
        unsigned cost=campaign_bill(PHYSIC);
        if (R.cash<cost) return;
        transact(ACT_REPAIR,PHYSIC,cost);
        flow.repairs+=cost;
    }
    if (policy==STAFFED && !h->officer) choose_staff();
    if (policy==GUEST) {
        for (unsigned i=0;i<n && guest_batch();++i) {}
        sell(TONIC);
        return;
    }
    /* The parked route stocks one three-shift window and leaves every
     * delivered sample and bottle alone until the common final sale. */
    top_up(SALT,n);
    top_up(ICHOR,n);
    if (policy>=STAFFED) return;
    for (unsigned i=0;i<n;++i) {
        unsigned output=socket_output(TONIC_WARD);
        if (!R.inventory[SALT] || !R.inventory[ICHOR] || h->fault ||
            R.supply[TONIC]+R.inventory[TONIC]+output>99u) break;
        transact(ACT_MAKE,TONIC_WARD,0);
    }
    sell(TONIC);
}

static void refuse(uint8_t code,uint8_t arg,unsigned reason)
{
    Realm before=R;
    assert(campaign_act(code,arg)==reason);
    /* campaign_act clears the previous receipt scratch before validating. */
    before.act_value=before.act_cost=0;
    before.act_good=NONE;
    assert(!memcmp(&R,&before,sizeof R));
}

static unsigned blocked(unsigned rent)
{
    const Holding *h=&R.site[PHYSIC];
    if (h->fault) return FAULTED;
    if (!h->officer || R.officer[h->officer-1u].dead) return VACANT;
    if (!R.inventory[ICHOR] && !R.inventory[SALT]) return NO_INPUTS;
    if (!R.inventory[ICHOR]) return NO_ICHOR;
    if (!R.inventory[SALT]) return NO_SALT;
    if (R.inventory[TONIC]>=99u) return NO_SPACE;
    /* Ward rents post after the refinement attempt. */
    assert(R.cash==rent);
    return NO_TOLL;
}

static void one_shift(unsigned policy)
{
    Snapshot before=snapshot();
    unsigned old_pending[GOODS], old_sold[PITS], old_due=house.balance, old_paid=house.paid;
    for (unsigned g=0;g<GOODS;++g) old_pending[g]=incoming(g);
    for (unsigned id=0;id<PITS;++id) old_sold[id]=engine(id)->sold;
    unsigned crafted=R.crafted,elapsed=R.turn;
    unsigned work=policy==RAW_WORK;
    assert(campaign_act(work ? ACT_WORK : ACT_WAIT,work ? 0 : 1)==OKAY);
    Snapshot after=snapshot();
    assert(R.turn==elapsed+1u && R.where==CITY && campaign_delay(PHYSIC)==0);
    assert(!R.debt && !R.fine && !R.ending && house.balance+house.paid==old_due+old_paid);
    unsigned posted[GOODS]={0}, ore=0, mine_cash=0;
    for (unsigned id=0;id<PITS;++id) {
        const Holding *h=&R.site[id];
        if (!h->owned) continue;
        Account a=before.account[id],b=after.account[id];
        int delivered=b.earned-a.earned-(b.spent-a.spent)+a.till-b.till+
            a.letter-b.letter+a.remitted-b.remitted;
        assert(delivered>=0);
        mine_cash+=delivered;
        unsigned freight=engine(id)->sold-old_sold[id];
        assert((int)freight==a.ore-b.ore);
        ore+=freight;
        posted[h->product]+=(freight!=0)+(freight>=4u);
    }
    assert(ore==(unsigned)(after.extracted-before.extracted));
    unsigned output=R.crafted-crafted;
    assert(output<=2u && (!output || (policy>=STAFFED && output==2u)));
    const Holding *h=&R.site[PHYSIC];
    if (h->owned) {
        assert(h->known.tick==R.turn && !incoming(TONIC) && !h->bag && !h->remitted);
        assert(h->known.cargo==output && h->known.units==output);
    }
    unsigned batches=output!=0;
    posted[TONIC]=output;
    for (unsigned g=0;g<GOODS;++g) {
        int delivered=(int)posted[g]+(int)old_pending[g]-(int)incoming(g);
        assert(delivered>=0);
        unsigned used=batches && (g==SALT || g==ICHOR);
        assert((int)after.stock[g]+(int)used==(int)before.stock[g]+delivered);
        if (g<RAW) {
            flow.generated[g]+=posted[g];
            flow.goods_in[g]+=delivered;
        }
        flow.posted[g]+=g==TONIC ? delivered : 0;
    }
    unsigned rent=after.account[PHYSIC].earned-before.account[PHYSIC].earned;
    unsigned spend=after.account[PHYSIC].spent-before.account[PHYSIC].spent;
    assert(spend>=batches && (!h->owned || h->known.cost==spend));
    unsigned repair=spend-batches;
    assert(!repair || repair==3u+2u*h->strength);
    unsigned wage=work ? 9u : 0u;
    assert(R.act_cost==0 && R.act_value==wage);
    assert(R.expenses==before.expenses+spend && R.receipts==before.receipts+mine_cash+rent+wage);
    assert(R.cash+spend==before.cash+mine_cash+rent+wage);
    flow.rent+=rent;
    flow.toll+=batches;
    flow.self_repairs+=repair;
    flow.mine_cash+=mine_cash;
    flow.wages+=wage;
    flow.batches+=batches;
    if (batches && flow.first_made==NONE) flow.first_made=R.turn;
    if (policy>=STAFFED) ++flow.stops[batches ? READY : blocked(rent)];
}

static void opening(uint16_t seed)
{
    trial=(Trial){.limit=END,.policy=TWO_WAIT,.home_gallery=NONE,.red_lease=NONE,.red_gallery=NONE,
        .red_ready=NONE,.city_arrival=NONE,.project_ready=NONE,.payback=NONE};
    open_house(seed);
    setup(TWO_WAIT);
    assert(R.where==CITY && R.turn<=FIRST && R.site[RED_PIT].owned && trial.red_ready!=NONE);
    while (R.turn<FIRST) idle();
    assert(!trial.wages && R.receipts==R.cash+R.expenses);
    assert(campaign_supplies(TONIC,0)==SALT && campaign_supplies(TONIC,1)==ICHOR);
    record_start();
}

static void refusal_probe(void)
{
    opening(0x51a7);
    refuse(ACT_AUTOMATE,TONIC_WARD,NEED_TITLES);
    refuse(ACT_FIT,TWIN_PHIAL,NEED_TITLES);
    assert(!R.inventory[SALT]);
    refuse(ACT_MAKE,TONIC_WARD,NEED_GOODS);
    setup_shop(HAND);
    refuse(ACT_AUTOMATE,TONIC_WARD,NO_OFFICER);
    refuse(ACT_WAIT,0,BAD_SITE);
    refuse(ACT_WAIT,4,BAD_SITE);
    choose_staff();
    transact(ACT_AUTOMATE,TONIC_WARD,0);
    top_up(SALT,3);
    for (unsigned i=0;i<3;++i) one_shift(STOCKED);
    assert(!R.inventory[SALT] && R.inventory[TONIC]==6);
    refuse(ACT_MAKE,TONIC_WARD,NEED_GOODS);
    assert(R.cash+R.expenses==R.receipts);

    opening(0x51a7);
    setup_shop(HAND);
    top_up(SALT,1);
    while (!R.site[PHYSIC].fault && R.turn<FIRST+12u) one_shift(HAND);
    assert(R.site[PHYSIC].fault==RUIN && R.inventory[SALT] && R.inventory[ICHOR]);
    refuse(ACT_MAKE,TONIC_WARD,CLOSED);
}

static void stock_row(const char *name,unsigned n,Snapshot before,const Flow *previous,unsigned home_before)
{
    unsigned previous_batch=flow.batches-previous->batches;
    fprintf(stderr,"%s,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",
        name,n,before.turn,R.turn,before.stock[ICHOR],R.inventory[ICHOR],flow.goods_in[ICHOR]-previous->goods_in[ICHOR],
        before.stock[SALT],R.inventory[SALT],flow.goods_in[SALT]-previous->goods_in[SALT],
        before.stock[TONIC],R.inventory[TONIC],previous_batch,home_before,R.site[HOME_PIT].known.stock,
        before.extracted,R.extracted,incoming(ICHOR),R.site[PHYSIC].fault,R.site[PHYSIC].officer,R.cash);
}

static void play(uint16_t seed,unsigned policy,int packed)
{
    opening(seed);
    setup_shop(policy);
    unsigned index=0;
    unsigned attended=0;
    for (unsigned n=3;R.turn<END;++index) {
        if (R.turn+n>END) n=END-R.turn;
        manage(policy,n);
        flow.merchant_visits+=flow.productive_orders!=attended;
        attended=flow.productive_orders;
        if (!packed) {
            Snapshot before=snapshot();
            Flow previous=flow;
            unsigned home_before=R.site[HOME_PIT].known.stock;
            for (unsigned i=0;i<n;++i) {
                Snapshot one_before=snapshot();
                Flow one_previous=flow;
                unsigned one_home=R.site[HOME_PIT].known.stock;
                one_shift(policy);
                if (policy>=STAFFED && flow.batches>one_previous.batches) {
                    int change=(int)R.inventory[ICHOR]-(int)one_before.stock[ICHOR];
                    ++flow.ichor_change[0][1+(change>0)-(change<0)];
                }
                if (reference_stock_trace && policy==STOCKED)
                    stock_row("single",1,one_before,&one_previous,one_home);
            }
            if (policy>=STAFFED && n==3 && flow.batches>previous.batches) {
                int change=(int)R.inventory[ICHOR]-(int)before.stock[ICHOR];
                ++flow.ichor_change[1][1+(change>0)-(change<0)];
            }
            if (reference_stock_trace && policy==STOCKED)
                stock_row("group",n,before,&previous,home_before);
            checkpoints[index]=R;
            for (unsigned id=0;id<PITS;++id) face_checkpoints[index][id]=installed_stock(id);
        } else {
            if (policy==RAW_WORK) {
                for (unsigned i=0;i<n;++i) assert(campaign_act(ACT_WORK,0)==OKAY);
            } else assert(campaign_act(ACT_WAIT,n)==OKAY);
            assert(!memcmp(&R,&checkpoints[index],sizeof R));
            for (unsigned id=0;id<PITS;++id) assert(installed_stock(id)==face_checkpoints[index][id]);
        }
        flow.waiting_orders+=policy!=RAW_WORK;
        flow.wage_orders+=policy==RAW_WORK ? n : 0;
    }
    assert(index==WINDOWS);
    flow.before_sale_cash=R.cash;
    flow.before_sale_tonic=R.inventory[TONIC];
    if (policy==STOCKED) {
        sell(TONIC);
        for (unsigned g=0;g<RAW;++g) sell(g);
    } else manage(policy,0);
    flow.merchant_visits+=flow.productive_orders!=attended;
}

static void audit(void)
{
    unsigned used[GOODS]={0};
    used[GLASS]=flow.fitting!=0;
    used[SALT]=used[ICHOR]=flow.batches;
    for (unsigned g=0;g<GOODS;++g) {
        assert(flow.initial[g]+flow.bought[g]+flow.goods_in[g]+flow.posted[g]==
            R.inventory[g]+flow.sold[g]+used[g]);
        if (g<RAW)
            assert(flow.pending[g]+flow.generated[g]==incoming(g)+flow.goods_in[g]);
    }
    unsigned proceeds=0;
    for (unsigned g=0;g<GOODS;++g) proceeds+=flow.sold_cash[g];
    unsigned costs=flow.lease+flow.fitting+flow.fitting_part+flow.hire+flow.inputs+flow.toll+flow.repairs+flow.self_repairs;
    assert(R.cash+costs==flow.start_cash+flow.mine_cash+flow.rent+flow.wages+proceeds);
    assert(R.cash+R.expenses==R.receipts && R.turn==END && !R.site[PHYSIC].due);
}

static void show(unsigned policy)
{
    printf("%04X,%s",R.seed,route_name[policy]);
    const unsigned values[]={flow.start_cash,flow.initial_note,flow.start_mine_mail,flow.initial[ICHOR],
        flow.initial[SALT],flow.before_sale_cash,flow.before_sale_tonic,R.cash,house.balance,mine_mail(),
        flow.mine_cash,flow.rent,flow.wages,flow.lease,flow.fitting,flow.fitting_part,flow.hire,flow.inputs,flow.toll,
        flow.repairs,flow.self_repairs,flow.batches,flow.first_made,flow.posted[TONIC],flow.goods_in[ICHOR],flow.goods_in[SALT],
        flow.bought[ICHOR],flow.bought[SALT],flow.sold[ICHOR],flow.sold[SALT],flow.sold[TONIC],flow.sold_cash[TONIC],
        flow.sold_cash[SALT]+flow.sold_cash[ICHOR]+flow.sold_cash[CINDER],R.inventory[ICHOR],R.inventory[SALT],
        R.inventory[TONIC],incoming(ICHOR),incoming(SALT),incoming(TONIC),flow.productive_orders,flow.waiting_orders,
        flow.wage_orders,flow.merchant_visits,R.site[PHYSIC].fault,R.site[PHYSIC].officer};
    for (unsigned j=0;j<sizeof values/sizeof *values;++j) printf(",%u",values[j]);
    for (unsigned j=0;j<STOPS;++j) printf(",%u",flow.stops[j]);
    for (unsigned j=0;j<2;++j)
        for (unsigned k=0;k<3;++k) printf(",%u",flow.ichor_change[j][k]);
    putchar('\n');
}

static void rows(uint16_t seed)
{
    for (unsigned p=0;p<ROUTES;++p) {
        play(seed,p,0);
        audit();
        Realm expected=R;
        Flow results=flow;
        play(seed,p,1);
        assert(!memcmp(&R,&expected,sizeof R));
        assert(flow.productive_orders==results.productive_orders);
        flow=results;
        show(p);
    }
}

int main(int argc,char **argv)
{
    if (argc<2 || argc>3) return 2;
    char *end;
    unsigned count=0, deed=0;
    if (argc==3 && !strcmp(argv[1],"--trace")) {
        deed=strtoul(argv[2],&end,16);
        if (*end || deed>65535u) return 2;
        reference_stock_trace=1;
        fputs("case,shifts,start,end,ichor_before,ichor_after,ichor_posted,salt_before,salt_after,salt_posted,"
              "tonic_before,tonic_after,batches,home_report_ore_before,home_report_ore_after,total_freight_before,"
              "total_freight_after,ichor_in_transit_after,physic_fault,physic_officer,cash_after\n",stderr);
    } else {
        if (argc!=2) return 2;
        count=strtoul(argv[1],&end,10);
        if (*end || count>65529u) return 2;
    }
    fputs("deed,route,start_cash,start_note,start_mine_mail,start_ichor,start_salt,before_sale_cash,before_sale_tonic,"
          "cash,note,mine_mail,mine_cash,rent,wages,lease,fitting,fitting_part,hire,inputs,toll,repairs,self_repairs,"
          "batches,first_made,tonic_posted,ichor_posted,salt_posted,ichor_bought,salt_bought,ichor_sold,salt_sold,"
          "tonic_sold,tonic_cash,raw_cash,ichor_held,salt_held,tonic_held,ichor_in_transit,salt_in_transit,"
          "tonic_in_transit,productive_orders,waiting_orders,wage_orders,merchant_visits,physic_fault,physic_officer",stdout);
    for (unsigned i=0;i<STOPS;++i) printf(",%s",stop_name[i]);
    puts(",ichor_down_1,ichor_flat_1,ichor_up_1,ichor_down_3,ichor_flat_3,ichor_up_3");
    refusal_probe();
    if (reference_stock_trace) rows(deed);
    else {
        for (unsigned i=0;i<sizeof reference/sizeof *reference;++i) rows(reference[i]);
        for (unsigned i=1,n=0;n<count;++i) {
            uint16_t seed=(uint16_t)(0x51a7u+40503u*i);
            unsigned unique=1;
            for (unsigned j=0;j<sizeof reference/sizeof *reference;++j) unique&=seed!=reference[j];
            if (unique) { rows(seed); ++n; }
        }
    }
    return ferror(stdout) || ferror(stderr);
}
