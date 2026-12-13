/* ONO-139. Paired Glassworks purchases against the R8 campaign model. */
#include "album.h"
#include "streets.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>

Album album;
enum { W=0, WORKS=DISTRICT+W, CONTROL=256, LIMITED=48 };
typedef struct {
    unsigned cost, rent, support, income, done, cash, offices, bids, discounts;
    uint8_t path[ST_ROUTE_MAX], prices[ST_ROUTE_MAX];
    const char *status;
} Run;

static void setup(unsigned seed, unsigned budget, int hazards)
{
    campaign_start(seed);
    R.ready=1;
    R.where=CITY;
    R.home=R.focus=R.posts[CITY];
    R.cash=budget+campaign_price(WORKS);
    int result=campaign_act(ACT_BUY,WORKS);
    assert(result==OKAY && R.cash==budget && R.turn==0 && R.votes[W]==1);
    R.city_stage=2;
    if (!hazards) {
        R.site[WORKS].timer=200;
        R.month=0;
    }
}

static unsigned destination(unsigned *steps)
{
    unsigned best=NONE;
    *steps=0;
    for (unsigned c=0;c<STREET_CELLS;c++) {
        if (street_ward(c)!=W) continue;
        StreetRoute route;
        street_approach(c,&route);
        if (route.count>*steps) {
            *steps=route.count;
            best=c;
        }
    }
    return best;
}

/* In this one-lease fixture the only additional gates are closure and
 * cash. Asking for the minimum also lets ACT_BLOCK confirm affordability. */
static unsigned cheapest(void)
{
    unsigned best=NONE, price=NONE;
    for (unsigned c=0;c<STREET_CELLS;c++) {
        if (street_ward(c)!=W) continue;
        StreetQuote q;
        street_quote(c,&q);
        if (q.tile.held || !q.sides || !q.cost || q.cost>=price) continue;
        best=c;
        price=q.cost;
    }
    return best;
}

static Run play(unsigned seed,unsigned budget,int hazards,unsigned goal,unsigned steps,int local)
{
    setup(seed,budget,hazards);
    Run out={.status="ok"};
    Holding *h=&R.site[WORKS];
    if (!steps) out.status="no_goal";
    for (unsigned n=0;n<steps;n++) {
        if (h->fault || !R.votes[W]) {
            out.status=h->fault ? "fault" : "support";
            break;
        }
        unsigned cell;
        if (local) cell=cheapest();
        else {
            StreetRoute route;
            street_approach(goal,&route);
            cell=route.count ? route.lots[0] : NONE;
            if (route.count) assert(route.count==steps-n);
        }
        if (cell==NONE) {
            out.status="no_route";
            break;
        }
        StreetQuote q;
        street_quote(cell,&q);
        assert(q.tile.ward==W && q.cost && q.sides && !q.tile.held);
        assert(q.rent==street_rent(W));
        unsigned before=R.cash;
        int result=campaign_act(ACT_BLOCK,cell);
        if (result!=OKAY) {
            out.status=result==SHORT_CASH ? "cash" : "refused";
            assert(R.turn==n && R.cash==before && !street_held(cell));
            break;
        }
        assert(R.turn==n+1 && R.act_cost==q.cost && street_held(cell));
        assert(R.city_data[W]==n+1 && street_sane());
        assert(before+h->gross==R.cash+q.cost && h->known.gross==h->gross);
        out.cost+=q.cost;
        out.income+=street_rent(W);
        out.bids+=q.tile.contested;
        out.discounts+=q.sides>1;
        out.path[n]=cell;
        out.prices[n]=q.cost;
        out.done++;
    }
    assert(h->spent==out.cost && R.cash+out.cost==budget+h->earned);
    if (!local && steps && out.done==steps) assert(street_held(goal));
    out.rent=street_rent(W);
    out.support=R.votes[W];
    out.cash=R.cash;
    /* Count office addresses where two working sides are secured. A
     * concession would still need funding before the privilege applies. */
    for (unsigned id=ST_EXCHANGE;id<=ST_CLUB;id++)
        out.offices+=(street_progress(id)&ST_SIDES)>=2;
    return out;
}

static void sequence(const uint8_t *items, unsigned n)
{
    putchar(',');
    for (unsigned i=0;i<n;i++) printf("%s%u",i ? "." : "",(unsigned)items[i]);
}

static void row(FILE *f,Run a,Run b)
{
    fprintf(f,",%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%s,%s",
        a.cost,a.rent,b.cost,b.rent,a.support,b.support,a.income,b.income,
        a.done,b.done,a.cash,b.cash,a.status,b.status);
}

int main(int argc,char **argv)
{
    if (argc!=2) return 2;
    FILE *stress=fopen(argv[1],"w");
    if (!stress) { perror(argv[1]); return 1; }
    const char *pairs="cost,rent,altcost,altrent,support,altsupport,income,altincome,"
        "done,altdone,cash,altcash,status,altstatus";
    printf("seed,base,goal,steps,%s,offices,altoffices,bids,altbids,discounts,altdiscounts,"
        "path,altpath,prices,altprices\n",pairs);
    fprintf(stress,"seed,steps,%s\n",pairs);
    for (unsigned seed=0;seed<65536;seed++) {
        setup(seed,CONTROL,0);
        unsigned base=street_address(W),steps,goal=destination(&steps);
        Run a=play(seed,CONTROL,0,goal,steps,0), b=play(seed,CONTROL,0,goal,steps,1);
        printf("%u,%u,%u,%u",seed,base,goal,steps);
        row(stdout,a,b);
        printf(",%u,%u,%u,%u,%u,%u",a.offices,b.offices,a.bids,b.bids,a.discounts,b.discounts);
        sequence(a.path,a.done);
        sequence(b.path,b.done);
        sequence(a.prices,a.done);
        sequence(b.prices,b.done);
        putchar('\n');
        Run c=play(seed,LIMITED,1,goal,steps,0), d=play(seed,LIMITED,1,goal,steps,1);
        fprintf(stress,"%u,%u",seed,steps);
        row(stress,c,d);
        fputc('\n',stress);
    }
    return ferror(stdout) || ferror(stress) || fclose(stress) || fclose(stdout);
}
