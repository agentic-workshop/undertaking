/* ONO-066. Host economics, not an emulator replay or a player forecast.
 * Use the linked model and real opening. The accounting checks create
 * their own journals. The economic careers start from new games.
 * Run without arguments for JSON or pass seed, note, strategy, credit, rite
 * to replay one career with a per-order trace on stderr. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "album.h"

Album album; /* country.c also links its presentation functions. */

enum { SEEDS=65536, NOTES=4, CLIMATES=3, PER_CELL=12,
       CELLS=CHARTS*SPIRITS*2*CLIMATES, SAMPLE=CELLS*PER_CELL };
static uint16_t sample[CELLS][PER_CELL];
static unsigned population[CELLS];
static const char *const terms[]={"none","repair","growth","club","tithe"};

static void open_house(uint16_t seed,uint8_t note)
{
    sim_init(seed);
    house_reset();
    house_act(UI_A);
    for (unsigned i=0;i<H_FIRST_BREAK+16u && house.page==H_TOWN;++i) house_tick();
    assert(house.page==H_DISPATCH && !mine_sim.lift.hp);
    house_act(UI_A);
    if (note!=TITHES) house_act(UI_UP);
    if (note>=CLUB_NOTE) house_act(house.ward&1u ? UI_LEFT : UI_RIGHT);
    house_act(UI_A);
    if (note==GROWTH_NOTE) house_act(UI_DOWN);
    house_act(UI_A);
    assert(house.page==H_OFFER && house.offer==note);
    house_act(UI_A);
    house_act(UI_A);
    uint8_t fit=sim_repair(SHAFT_X,WORLD_SURFACE_Y);
    assert(fit==P_OK && house.loan==note && R.ready);
    house_enter();
    assert(!R.looking && R.seed==seed && R.where==HOME_PIT);
}

static void order(uint8_t code,uint8_t arg)
{
    uint8_t result=campaign_act(code,arg);
    if (result!=OKAY) {
        fprintf(stderr,"opening seed %04x note %u shift %u order %u/%u returned %u\n",
                R.seed,house.loan,R.turn,code,arg,result);
        exit(1);
    }
}

enum { IDLE, EAST, SHAW, PATROL, STARTS };
static const char *const starts[]={"neglected","east","east_shaw","east_shaw_patrol"};
typedef struct {
    unsigned funds, immediate, jobs, early_ore, ore, gross, expense, paid, due;
    unsigned balance, idle, first_fault, audit, died, restored, rescue_jobs, rescue_bill, stalled;
} Start;

static void opening(Start *s,unsigned style)
{
    order(ACT_WITHDRAW,0);
    s->funds+=R.cash;
    s->immediate+=R.cash>=23;
    /* Fixed basket in order of priority. Fund each item from the House,
     * taking a $6 public work shift only when necessary. */
    unsigned jobs=0;
    for (unsigned i=0;i<style;++i) {
        unsigned cost=i==0 ? 23 : i==1 ? R.officer[0].cost : 12;
        while (R.cash<cost && R.turn<6) { order(ACT_WORK,0); ++jobs; }
        if (R.cash<cost) { ++s->stalled; return; }
        if (!i) order(ACT_LOCAL_BUILD,0);
        else if (i==1) { order(ACT_HIRE,0); order(ACT_ASSIGN,1); }
        else order(ACT_GUARD,0);
    }
    while (R.turn<6) order(ACT_WAIT,1);
    s->early_ore+=R.extracted;
    const Holding *pit=&R.site[0];
    while (R.turn<12) {
        order(ACT_WAIT,1);
        if (pit->fault && !pit->since) s->first_fault+=R.turn;
    }
    s->jobs+=jobs;
    s->ore+=R.extracted;
    s->gross+=pit->earned;
    s->expense+=pit->spent;
    s->paid+=house.paid;
    s->due+=house.balance;
    s->balance+=R.cash;
    s->audit+=house.inspected==AUDIT_CALLED;
    s->died+=R.officer[0].dead!=ALIVE;
    if (pit->fault) {
        ++s->idle;
        unsigned fee=campaign_bill(0);
        for (unsigned i=0;R.cash<fee && i<6;++i) {
            order(ACT_WORK,0);
            ++s->rescue_jobs;
        }
        if (R.cash>=fee && campaign_act(ACT_REPAIR,0)==OKAY) {
            s->rescue_bill+=fee;
            unsigned ore=R.extracted;
            order(ACT_WAIT,1);
            s->restored+=R.extracted>ore;
        }
    }
}

static void openings(void)
{
    Start book[NOTES][STARTS]={0};
    /* Odd stride visits each 16-bit seed exactly once. Within each cell
     * take the first twelve in permutation order, without replacement. */
    for (unsigned i=0;i<SEEDS;++i) {
        uint16_t seed=(uint16_t)(0x51a7u+i*40503u);
        for (unsigned n=0;n<NOTES;++n) {
            for (unsigned p=0;p<STARTS;++p) {
                open_house(seed,n+1);
                opening(&book[n][p],p);
            }
        }
        unsigned cell=((R.map*SPIRITS+R.sleeper)*2u+(seed&1u))*CLIMATES+house.market;
        assert(cell<CELLS);
        if (population[cell]<PER_CELL) sample[cell][population[cell]]=seed;
        ++population[cell];
    }
    unsigned lo=SEEDS,hi=0;
    for (unsigned i=0;i<CELLS;++i) {
        if (population[i]<lo) lo=population[i];
        if (population[i]>hi) hi=population[i];
    }
    assert(lo>=PER_CELL);
    printf("{\n\"seed_count\":%u,\"strata\":%u,\"per_stratum\":%u,\"smallest_stratum\":%u,"
           "\"largest_stratum\":%u,\"career_seeds\":%u,\n\"openings\":[\n",SEEDS,CELLS,PER_CELL,lo,hi,SAMPLE);
    for (unsigned n=0;n<NOTES;++n) for (unsigned p=0;p<STARTS;++p) {
        const Start *s=&book[n][p];
        double k=s->stalled<SEEDS ? 1.0/(SEEDS-s->stalled) : 0;
        printf("%s{\"note\":\"%s\",\"investment\":\"%s\",\"mean_draw\":%.2f,\"east_affordable_now\":%u,"
           "\"mean_jobs\":%.2f,\"mean_ore_6\":%.2f,\"mean_ore_12\":%.2f,\"mean_gross\":%.2f,"
           "\"mean_pit_expense\":%.2f,\"mean_creditor_paid\":%.2f,\"mean_due\":%.2f,"
           "\"mean_house_cash\":%.2f,\"mean_cash_ex_jobs\":%.2f,\"audit_penalties\":%u,"
           "\"stopped\":%u,\"mean_fault_shift_if_stopped\":%.2f,\"deaths\":%u,\"reopened_and_sold\":%u,\"repair_fees_total\":%u,"
           "\"rescue_jobs_total\":%u,\"setup_stalls\":%u}",
           n||p ? ",\n" : "",terms[n+1],starts[p],s->funds/(double)SEEDS,s->immediate,
           s->jobs*k,s->early_ore*k,s->ore*k,s->gross*k,s->expense*k,s->paid*k,s->due*k,
           s->balance*k,(s->balance-6.0*s->jobs)*k,s->audit,s->idle,
           s->idle ? s->first_fault/(double)s->idle : 0.0,s->died,
           s->restored,s->rescue_bill,s->rescue_jobs,s->stalled);
    }
    printf("\n]");
    fflush(stdout);
}

/* Careers matched on seed, opening, city note and proposed ending.
 * All except CRAFT buy the Seal after one study, working until it is
 * stocked. CRAFT buys raw materials and uses the four workshops. */
enum { MARKET, NEGLECT, STAFFED, CRAFT, THEFT, VISIT, RUSH, LATE, WARD, PLANS };
static const char *const plan[]={"market","delayed_market","staffed_market",
    "staffed_craft","theft_market","repair_trip","rush","late_pact","late_pact_tonic"};
enum { WIN, TIMEOUT, EXHAUSTED, REFUSED, BUDGET, RESULTS };
enum { LAUNCH, CITY_BUILD, GOODS_RUN, RETURN, ELECTION, CLIMB };
typedef struct {
    unsigned seed,note,style,credit,path,phase,orders,jobs,rides,repairs,bond;
    unsigned turn,cash,debt,dead,heat,crafted,early,defied,closed,home_due,fees;
    unsigned end,code,arg,reason;
} Trial;

static Trial run;
static int trace;

static int play(uint8_t code,uint8_t arg)
{
    /* A bot budget is a diagnostic. It does not prove a game lock. */
    if (++run.orders>384) { run.end=BUDGET; return 0; }
    unsigned turn=R.turn;
    run.code=code;
    run.arg=arg;
    run.reason=campaign_act(code,arg);
    if (trace)
        fprintf(stderr,"%04x t%u phase%u order %u/%u -> %u cash %u debt %u votes %u T%u end%u\n",
                R.seed,R.turn,run.phase,code,arg,run.reason,R.cash,R.debt,
                campaign_count(N_KNOWN_VOTES),R.clock,R.ending);
    if (run.reason!=OKAY) { run.end=REFUSED; return 0; }
    run.jobs+=code==ACT_WORK;
    if (code==ACT_TRAVEL) run.rides+=R.turn-turn;
    if (code==ACT_REPAIR) run.repairs+=R.act_cost;
    if (code==ACT_STAND) run.bond=R.act_cost;
    if (R.crisis && !R.victory) run.early=1;
    if (R.ending==DEVOURED) {
        run.end=R.clock ? EXHAUSTED : TIMEOUT;
        return 0;
    }
    return 1;
}

static int fund(unsigned price)
{
    while (R.cash<price) if (!play(ACT_WORK,0)) return 0;
    return 1;
}

static int travel(unsigned destination)
{
    return play(ACT_TRAVEL,R.posts[destination]);
}

static int mend(unsigned id)
{
    if (!R.site[id].fault) return 1;
    if (R.site[id].fault==DRY) return fund(23) && play(ACT_LOCAL_BUILD,id);
    return fund(campaign_bill(id)) && play(ACT_REPAIR,id);
}

static int acquire(unsigned good,unsigned count)
{
    while (R.inventory[good]<count) {
        if (good<RAW || run.style!=CRAFT) {
            while (!R.supply[good] || R.cash<R.price[good])
                if (!play(ACT_WORK,0)) return 0;
            if (!play(ACT_BUY_GOOD,good)) return 0;
        } else {
            unsigned ward=good-GLASS;
            if (!acquire(campaign_supplies(good,0),1) ||
                !acquire(campaign_supplies(good,1),1) ||
                !fund(4) || !mend(DISTRICT+ward) || !play(ACT_MAKE,ward)) return 0;
        }
    }
    return 1;
}

static int invest(void)
{
    if (!play(ACT_WITHDRAW,0)) return 0;
    if (run.style==NEGLECT)
        for (unsigned i=0;i<4;++i) if (!play(ACT_WAIT,3)) return 0;
    if (run.style==STAFFED || run.style==CRAFT) {
        if (!fund(23) || !play(ACT_LOCAL_BUILD,0) || !fund(R.officer[0].cost) ||
            !play(ACT_HIRE,0) || !play(ACT_ASSIGN,1) ||
            !fund(12) || !play(ACT_GUARD,0) ||
            !fund(campaign_cost(0)) || !play(ACT_UPGRADE,0)) return 0;
    }
    if (!travel(RED_PIT) || !fund(campaign_price(RED_PIT)) ||
        !play(ACT_BUY,RED_PIT) || !travel(CITY)) return 0;
    run.phase=CITY_BUILD;
    if (run.credit && !play(ACT_CREDIT,run.credit)) return 0;
    if (run.style==THEFT)
        for (unsigned i=0;i<3;++i) if (!play(ACT_TRADE,0)) return 0;
    for (unsigned w=0;w<3;++w)
        if (!fund(campaign_price(w+DISTRICT)) || !play(ACT_BUY,w+DISTRICT) ||
            !fund(26) || !play(ACT_LEND,w)) return 0;
    run.phase=GOODS_RUN;
    if (!fund(20) || !play(ACT_STUDY,0)) return 0;
    if (run.style==CRAFT && (!fund(35) || !play(ACT_STUDY,0))) return 0;
    if (!acquire(SEAL,1)) return 0;
    if (run.path==USURPED && !acquire(TONIC,run.style==RUSH ? 1 : 2)) return 0;
    if (run.path==SEALED && run.style!=RUSH &&
        (!acquire(COIL,1) || !acquire(GLASS,1))) return 0;
    /* The board knows only the latest reports. Travel may overturn one. */
    run.phase=RETURN;
    if (run.style==VISIT) {
        for (unsigned i=0;i<2;++i)
            if (R.site[i].known.fault && (!travel(i) || !mend(i))) return 0;
        if (R.where!=CITY && !travel(CITY)) return 0;
    }
    return 1;
}

static int elect(void)
{
    run.phase=ELECTION;
    while (campaign_count(N_VOTES)<3 || R.cash<campaign_surety()) {
        if (R.cash<campaign_surety() && !fund(campaign_surety())) return 0;
        for (unsigned w=0;w<3;++w) {
            unsigned id=DISTRICT+w;
            if (!mend(id)) return 0;
            if (R.votes[w]>=3) continue;
            if (R.leverage) {
                if (!play(ACT_MERCY,w)) return 0;
            } else {
                if (!fund(10+2*R.votes[w])) return 0;
                if (!R.site[id].fault && !play(ACT_CANVASS,w)) return 0;
            }
        }
    }
    for (unsigned i=0;i<2;++i) run.closed+=!!R.site[i].known.fault;
    return play(ACT_STAND,0);
}

static int finish(void)
{
    run.phase=CLIMB;
    /* Learn the Sleeper from the awakening before choosing a rival or
     * purchasing the mountain's ore. Reserve two Ichor if it asks twice. */
    if (run.path==USURPED) {
        unsigned patron=(R.sleeper+1u)%SPIRITS;
        if (run.style!=RUSH && !acquire(patron,1)) return 0;
        /* Deliberate deadline stress, only for the pact. A third tonic
         * pays for five more shifts at the chapel. */
        if (run.style==LATE || run.style==WARD) {
            if (run.style==WARD && !acquire(TONIC,3)) return 0;
            while (R.clock>6) if (!play(ACT_WAIT,1)) return 0;
        }
        if (!travel(CHAPEL) || !play(ACT_PACT,patron)) return 0;
        if (run.style==WARD && !play(ACT_WARD,0)) return 0;
    } else if (run.path==ASCENDED && run.style!=RUSH) {
        if (!acquire(R.sleeper,1) || !acquire(ICHOR,1u+(R.sleeper==ICHOR))) return 0;
    }
    if (!travel(PEAK) || !play(ACT_RITE,run.path)) return 0;
    for (unsigned i=0;i<3;++i) {
        unsigned ware=campaign_toll(run.path,i);
        unsigned answer=R.inventory[ware] ? 0 : R.leverage ? 1 : 2;
        run.defied+=answer==2;
        if (!play(ACT_ADVANCE,answer)) return 0;
    }
    assert(R.ending==run.path && R.victory);
    return 1;
}

static Trial career(uint16_t seed,unsigned note,unsigned style,unsigned credit,unsigned path)
{
    run=(Trial){.seed=seed,.note=note,.style=style,.credit=credit,.path=path};
    open_house(seed,note);
    int won=invest() && elect() && finish();
    assert(won==(run.end==WIN));
    run.turn=R.turn;
    run.cash=R.cash;
    run.debt=R.debt+R.fine;
    run.home_due=house.loan==TITHES ? 0 : house.balance;
    run.fees=house.inspected==AUDIT_CALLED;
    run.heat=R.heat;
    run.crafted=R.crafted;
    run.dead=R.officer[0].dead!=ALIVE;
    return run;
}
/* Solvency stress. Ignore the first pit for twelve shifts, borrow in
 * town without a ward to forfeit, tie cash up in stock and skip through
 * a missed due date. No sale of those goods, theft or refinancing in
 * recovery. Can ordinary paid work clear the debt and restart freight? */
typedef struct {
    unsigned n,halted,penalty,debt,jobs,worst,seed,note,recovered;
} Rescue;

static void pressure(Rescue *a,unsigned seed,unsigned note,unsigned credit)
{
    run=(Trial){.seed=seed,.note=note,.credit=credit};
    open_house(seed,note);
    ++a->n;
    if (!play(ACT_WITHDRAW,0)) return;
    for (unsigned i=0;i<4;++i) if (!play(ACT_WAIT,3)) return;
    a->halted+=!!R.site[0].fault;
    if (!travel(CITY) || !play(ACT_CREDIT,credit)) return;
    unsigned due=R.deadline;
    for (unsigned i=0;i<GOODS;++i)
        while (R.supply[i] && R.cash>=R.price[i])
            if (!play(ACT_BUY_GOOD,i)) return;
    for (unsigned i=0;i<due+3;++i) {
        unsigned prior=R.debt;
        if (!play(ACT_WAIT,1)) return;
        if (R.debt>prior) ++a->penalty;
    }
    a->debt+=R.debt;
    while (R.debt) if (!play(ACT_WORK,0)) return;
    if (!travel(HOME_PIT) || !mend(HOME_PIT)) return;
    unsigned ore=R.extracted;
    if (play(ACT_WAIT,1) && R.extracted>ore) ++a->recovered;
    a->jobs+=run.jobs;
    if (run.jobs>a->worst) {
        a->seed=seed;
        a->note=note;
        a->worst=run.jobs;
    }
}

static void show_rescue(const Rescue *a,unsigned credit)
{
    printf("{\"city_credit\":%u,\"runs\":%u,\"halted\":%u,\"penalty_events\":%u,"
           "\"mean_city_debt_before_work\":%.2f,\"debt_cleared_and_pit_restarted\":%u,"
           "\"mean_work_shifts\":%.2f,\"max_work_shifts\":%u,\"max_args\":\"0x%04x %u %u\"}",
           credit,a->n,a->halted,a->penalty,a->debt/(double)a->n,a->recovered,
           a->jobs/(double)a->n,a->worst,a->seed,a->note,credit);
}

static void solvency(void)
{
    printf(",\n\"debt_stress\":[\n");
    for (unsigned credit=1;credit<=3;++credit) {
        Rescue a={0};
        for (unsigned i=0;i<CELLS;++i) for (unsigned j=0;j<PER_CELL;++j)
            for (unsigned n=1;n<=NOTES;++n) pressure(&a,sample[i][j],n,credit);
        if (credit>1) puts(",");
        show_rescue(&a,credit);
    }
    printf("\n]");
}

/* Metrics describe completed attempts, losses included. A refused command
 * and an exhausted policy budget are counted separately from game losses.
 * Report each strategy overall and split by both lenders and by ritual. */
typedef struct {
    unsigned n,outcomes[RESULTS],turns[256],elapsed,funds,debt,note,fees,work,travel;
    unsigned repairs,bonds,deaths,both,crafted,heat,early,defy,beat,cash_lead,rescue;
    Trial first[RESULTS];
} Stats;
enum { GROUPS=1+NOTES+4+SPIRITS };
static Stats stats[PLANS][GROUPS];

static int net(const Trial *t)
{
    return (int)t->cash-(int)t->debt-(int)t->home_due;
}

static void record(Stats *s,const Trial *t,const Trial *reference)
{
    if (!s->outcomes[t->end]++) s->first[t->end]=*t;
    ++s->n;
    ++s->turns[t->turn<255 ? t->turn : 255];
    s->elapsed+=t->turn;
    s->funds+=t->cash;
    s->debt+=t->debt;
    s->note+=t->home_due;
    s->fees+=t->fees;
    s->work+=t->jobs;
    s->travel+=t->rides;
    s->repairs+=t->repairs;
    s->bonds+=t->bond;
    s->deaths+=t->dead;
    s->both+=t->closed==2;
    s->crafted+=t->crafted;
    s->heat+=t->heat;
    s->early+=t->early;
    s->defy+=t->defied>0;
    if (t->end==WIN && reference->end==WIN) {
        s->beat+=t->turn<reference->turn;
        s->cash_lead+=net(t)>net(reference);
    }
    s->rescue+=t->end!=WIN && reference->end==WIN;
}

static unsigned percentile(const Stats *s,unsigned percent)
{
    unsigned cumulative=0;
    for (unsigned i=0;i<256;++i) {
        cumulative+=s->turns[i];
        if (cumulative*100>=s->n*percent) return i;
    }
    return 255;
}

static void report(const Stats *s,unsigned style,unsigned group)
{
    static const char *const labels[GROUPS]={"all","open_repair","open_growth","open_club",
        "open_tithe","city_none","city_bank","city_club","city_marquis",
        "rite_seal","rite_pact","rite_ascend"};
    double k=1.0/s->n;
    printf("{\"policy\":\"%s\",\"group\":\"%s\",\"runs\":%u,\"won\":%u,\"timeout\":%u,"
       "\"no_resolve\":%u,\"refusals\":%u,\"budget_stalls\":%u,"
       "\"mean_shifts\":%.2f,\"shift_p10_p50_p90\":[%u,%u,%u],"
       "\"mean_jobs\":%.2f,\"mean_travel\":%.2f,\"mean_cash\":%.2f,"
       "\"mean_city_due\":%.2f,\"mean_first_note_due\":%.2f,\"mean_cash_less_debt\":%.2f,"
       "\"mean_repair_spend\":%.2f,\"mean_surety\":%.2f,\"mean_made\":%.2f,\"mean_heat\":%.2f,"
       "\"audit_penalties\":%u,\"both_reported_halted\":%u,\"lost_shaw\":%u,"
       "\"pre_election_wake\":%u,\"used_defiance\":%u,\"faster_than_market\":%u,"
       "\"more_cash_less_debt_than_market\":%u,\"losses_won_by_market\":%u",
       plan[style],labels[group],s->n,s->outcomes[WIN],s->outcomes[TIMEOUT],
       s->outcomes[EXHAUSTED],s->outcomes[REFUSED],s->outcomes[BUDGET],s->elapsed*k,
       percentile(s,10),percentile(s,50),percentile(s,90),s->work*k,s->travel*k,
       s->funds*k,s->debt*k,s->note*k,(s->funds-(double)s->debt-s->note)*k,
       s->repairs*k,s->bonds*k,s->crafted*k,s->heat*k,s->fees,s->both,s->deaths,
       s->early,s->defy,s->beat,s->cash_lead,s->rescue);
    if (!group) {
        printf(",\"first_examples\":[");
        int comma=0;
        for (unsigned i=0;i<RESULTS;++i) if (s->outcomes[i]) {
            const Trial *t=&s->first[i];
            printf("%s{\"ending_or_stop\":%u,\"args\":\"0x%04x %u %u %u %u\","
                   "\"shift\":%u,\"phase\":%u,\"last_order\":[%u,%u],\"response\":%u}",
                   comma++ ? "," : "",i,t->seed,t->note,t->style,t->credit,t->path,
                   t->turn,t->phase,t->code,t->arg,t->reason);
        }
        printf("]");
    }
    printf("}");
}

static void careers(void)
{
    unsigned rescued=0,attempts=0,stalls=0;
    for (unsigned i=0;i<CELLS;++i) for (unsigned j=0;j<PER_CELL;++j) {
        /* Three rites and four city lenders form all twelve pairs in
         * every cell. Repeat the same pair under all opening contracts. */
        unsigned credit=j%4,path=1+j%SPIRITS;
        for (unsigned n=1;n<=NOTES;++n) {
            Trial matched[PLANS];
            for (unsigned p=0;p<PLANS;++p) {
                if (p>=LATE && path!=USURPED) continue;
                matched[p]=career(sample[i][j],n,p,credit,path);
                const Trial *t=&matched[p];
                unsigned groups[]={0,n,NOTES+1+credit,NOTES+4+path};
                for (unsigned g=0;g<4;++g)
                    record(&stats[p][groups[g]],t,&matched[MARKET]);
                ++attempts;
                stalls+=t->end==REFUSED || t->end==BUDGET;
            }
            if (path==USURPED && matched[LATE].end==TIMEOUT && matched[WARD].end==WIN)
                ++rescued;
        }
    }
    printf(",\n\"attempts\":%u,\"late_timeouts_saved_by_tonic\":%u,"
           "\"policy_errors\":%u,\n\"careers\":[\n",attempts,rescued,stalls);
    for (unsigned p=0;p<PLANS;++p) for (unsigned g=0;g<GROUPS;++g) {
        if (!stats[p][g].n) continue;
        if (p || g) printf(",\n");
        report(&stats[p][g],p,g);
    }
    puts("\n]}");
}

static void methods(void)
{
    printf(",\n\"method\":{\n"
        "\"model\":\"Linked host economy. All careers use crew shifts after fitting. No direct-command ticks.\",\n"
        "\"openings\":\"Every seed under every contract, measured at shift 12 before rescue. "
        "Withdraw all surplus. Add East, then Shaw, then two patrols cumulatively. Work when short. "
        "Pit expense includes payroll, fuel, opening payments and incident bills. House cash excludes pit tills. "
        "Cash ex jobs deducts public wages. Due for tithe is counted in loads.\",\n"
        "\"sampling\":\"Use 0x51A7 plus 40503 times index modulo 65536. First 12 per region, "
        "Sleeper, inspection parity and credit climate. Pair each city creditor and rite once per stratum. "
        "Repeat each pairing with every opening note. Compare policies on identical cases.\",\n"
        "\"debt_stress\":\"Wait 12 shifts, borrow in town with no wards, buy stock in warehouse order, "
        "wait through term plus 3 shifts. Work until debt clears, return, repair and check next sale.\",\n"
        "\"baseline\":\"Withdraw, ride to second pit and buy it. Work for shortages and out of stock goods. "
        "Take assigned city loan, lease first three workshops, lend to each, study once and buy the Seal. "
        "Mend and call in debts or canvass for votes. Stand, then finish with full provisions.\",\n"
        "\"variants\":\"Delayed waits 12 shifts before leaving. Staffed funds East, Shaw, patrols and one grade. "
        "Craft adds second study and refines from raw stock. Theft steals three times. Repair trip visits "
        "reported halted pits before standing. Rush buys only the Seal and oath tonic before relying on "
        "stock, leverage and defiance. Late pact leaves town with six shifts. Extra tonic buys five more.\",\n"
        "\"metrics\":\"All attempts included. Cash less debt subtracts outstanding monetary claims only. "
        "Paired faster and richer counts require two winning runs. Shift percentiles top-code at 255. "
        "Refusals and the 384-order bot limit are diagnostics, not proof of a lock.\",\n"
        "\"example_status\":[\"won\",\"clock\",\"resolve\",\"order refused\",\"bot limit\"],"
        "\"phase\":[\"launch\",\"city\",\"goods\",\"return\",\"election\",\"climb\"],\n"
        "\"note\":[\"none\",\"repair\",\"growth\",\"club\",\"tithe\"],"
        "\"credit\":[\"none\",\"bank\",\"club\",\"marquis\"],"
        "\"rite\":[\"none\",\"seal\",\"pact\",\"ascend\"],\n\"policy\":[");
    for (unsigned i=0;i<PLANS;++i) printf("%s\"%s\"",i ? "," : "",plan[i]);
    printf("]}");
}

/* Long, legal careers exercise each cumulative account without modifying
 * the model. Only the historical totals stop growing at the journal limit. */
static void accounting_limits(void)
{
    open_house(0x51a7,GROWTH_NOTE);
    order(ACT_WITHDRAW,0);
    unsigned cash=R.cash;
    for (unsigned i=1;i<=2732;++i) {
        order(ACT_DEPOSIT,0);
        order(ACT_WITHDRAW,0);
        assert(!R.turn && R.cash==cash && mine_sim.cash==SIM_CASH_RESERVE);
        assert(R.expenses==(24*i>65535 ? 65535 : 24*i));
        assert(R.receipts==(cash+24*i>65535 ? 65535 : cash+24*i));
    }
    order(ACT_TRAVEL,R.posts[CITY]);
    for (unsigned i=0;i<2000 && R.cash<12000;++i) order(ACT_WORK,0);
    cash=R.cash;
    for (unsigned i=0;i<1366;++i) {
        order(ACT_CREDIT,1);
        order(ACT_SETTLE,0);
    }
    assert(R.borrowed==65535 && R.cash==cash-8*1366 && !R.debt);
    order(ACT_BUY,DISTRICT);
    const Holding *h=&R.site[DISTRICT];
    unsigned rent=0,bills=0;
    for (unsigned i=0;i<61000;++i) {
        if (h->fault) {
            bills+=campaign_bill(DISTRICT);
            order(ACT_REPAIR,DISTRICT);
        }
        order(ACT_WORK,0);
        rent+=h->gross;
        assert(h->earned==(rent>65535 ? 65535 : rent));
        assert(h->spent==(bills>65535 ? 65535 : bills));
    }
    assert(rent>65535 && bills>65535 && R.cash==65535);
    assert(campaign_act(ACT_CREDIT,1)==FULL && !R.debt);
    assert(campaign_save()==OKAY);
    order(ACT_WORK,0);
    assert(campaign_restore()==OKAY);
    assert(R.expenses==65535 && R.receipts==65535 && R.borrowed==65535);
    assert(h->known.till==65535 && h->known.stock==65535);
}

/* Compare the same near-full pit under a crew and under direct command.
 * Gross freight must survive splitting between the till and the post. */
static void full_till(void)
{
    open_house(0x51a7,GROWTH_NOTE);
    order(ACT_WITHDRAW,0);
    for (unsigned i=0;i<12000 && R.cash<65535;++i) order(ACT_WORK,0);
    if (R.site[0].fault) order(ACT_REPAIR,0);
    for (unsigned i=0;i<2729;++i) order(ACT_DEPOSIT,0);
    assert(campaign_act(ACT_DEPOSIT,0)==FULL);
    assert(mine_sim.cash==65524 && R.cash==30);
    assert(campaign_save()==OKAY);
    order(ACT_WAIT,1);
    assert(R.site[0].gross==15 && R.site[0].cost==7);
    assert(mine_sim.cash==SHIFT_RESERVE && R.cash==65534);
    assert(campaign_act(ACT_WITHDRAW,0)==FULL);
    assert(mine_sim.cash==SHIFT_RESERVE && R.cash==65534);

    assert(campaign_restore()==OKAY);
    assert(mine_sim.cash==65524 && R.cash==30);
    campaign_detail(0);
    unsigned money=R.cash+mine_sim.cash+mine_sim.wages_paid+mine_sim.fuel_paid+house.paid;
    unsigned sales=mine_sim.revenue;
    for (unsigned i=0;i<2*FIELD_TICKS && mine_sim.revenue==sales;++i) sim_tick();
    house_enter();
    assert(mine_sim.revenue>sales && mine_sim.cash>65000 && R.cash>30);
    assert(money+mine_sim.revenue-sales==R.cash+mine_sim.cash+
           mine_sim.wages_paid+mine_sim.fuel_paid+house.paid);
}

/* A second route to the ceiling uses the last drill after a dry shutdown.
 * The job fund for a replacement gallery must not overflow the pit either. */
static void full_gallery(void)
{
    open_house(0x51a7,REPAIR_NOTE);
    for (unsigned i=0;i<32 && world_ore_remaining(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y)>3;++i) {
        if (R.site[0].fault) order(ACT_REPAIR,0);
        order(ACT_WAIT,1);
    }
    if (R.site[0].fault) order(ACT_REPAIR,0);
    campaign_detail(0);
    for (unsigned i=0;i<FIELD_TICKS;++i) sim_tick();
    house_enter();
    assert(mine_sim.sold==48);
    order(ACT_WITHDRAW,0);
    for (unsigned i=0;i<12000 && R.cash<65535;++i) order(ACT_WORK,0);
    for (unsigned i=0;i<2729;++i) order(ACT_DEPOSIT,0);
    assert(mine_sim.cash==65520 && R.cash==39 && campaign_save()==OKAY);
    order(ACT_LOCAL_BUILD,0);
    assert(mine_sim.cash==65520 && R.cash==16 && campaign_east_drill());

    assert(campaign_restore()==OKAY);
    campaign_detail(0);
    assert(sim_build(9,WORLD_SURFACE_Y,B_CRANE)==P_OK);
    house_enter();
    order(ACT_DEPOSIT,0);
    assert(mine_sim.cash==65532 && R.cash==15);
    campaign_detail(0);
    assert(sim_retire_drill(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y)==P_OK);
    house_enter();
    assert(mine_sim.salvage==6 && mine_sim.cash==65535 && R.cash==18);
}

#include "lending_test.inc"
#include "opening_test.inc"

int main(int argc,char **argv)
{
    if (argc==2 && !strcmp(argv[1],"--opening")) return opening_test();
    if (argc==2 && !strcmp(argv[1],"--lending")) return lending();
    if (argc==1) {
        accounting_limits();
        full_till();
        full_gallery();
        openings();
        methods();
        solvency();
        careers();
        return 0;
    }
    if (argc==6 || argc==4) {
        unsigned long a[5];
        for (int i=0;i<argc-1;++i) {
            char *end;
            a[i]=strtoul(argv[i+1],&end,0);
            if (*end || end==argv[i+1]) return 2;
        }
        if (a[0]>65535 || a[1]<1 || a[1]>NOTES) return 2;
        trace=1;
        if (argc==4) {
            if (!a[2] || a[2]>3) return 2;
            Rescue stress={0};
            pressure(&stress,a[0],a[1],a[2]);
            show_rescue(&stress,a[2]);
            puts("");
            return 0;
        }
        if (a[2]>=PLANS ||
            a[3]>3 || a[4]<1 || a[4]>SPIRITS || (a[2]>=LATE && a[4]!=USURPED)) return 2;
        Trial t=career((uint16_t)a[0],a[1],a[2],a[3],a[4]);
        Stats one={0};
        record(&one,&t,&t);
        report(&one,t.style,0);
        puts("");
        return 0;
    }
    fprintf(stderr,"usage: %s [--opening | --lending | seed note [policy] city_credit [rite]]\n",argv[0]);
    return 2;
}
