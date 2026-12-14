#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "face.h"
#include "socket.h"
#include "streets.h"

#ifndef TRIAL_UPKEEP_CAP
#define TRIAL_UPKEEP_CAP 3
#endif

Album album;
enum { WARD=0, ID=DISTRICT+WARD };

static void open_ward(uint16_t seed,uint8_t rules)
{
    campaign_start(seed);
    R.ready=1;
    R.where=CITY;
    R.home=R.posts[CITY];
    R.cash=3000;
    R.city_stage=2;
    R.trial_rules=rules;
    assert(campaign_act(ACT_BUY,ID)==OKAY);
    R.site[ID].timer=200;
}

/* Keep political draws out of this shift so the quote can be compared
 * with the same support that the transaction uses. */
static void quiet_shift(void)
{
    R.month=(6u-(R.turn%6u))%6u;
}

static void buy_block(uint8_t cell)
{
    Holding *h=&R.site[ID];
    StreetQuote q;
    street_quote(cell,&q);
    uint16_t cash=R.cash,receipts=R.receipts,expenses=R.expenses;
    uint16_t earned=h->earned,spent=h->spent,turn=R.turn;
    quiet_shift();
    assert(campaign_act(ACT_BLOCK,cell)==OKAY && R.turn==turn+1u);
    uint8_t base=2u+(R.votes[WARD]>1u);
    uint16_t gross=base+q.after+q.after_upkeep;
    assert(street_rent(WARD)==q.after && street_sane());
    assert(h->gross==gross && h->known.gross==gross && h->earned==earned+gross);
    assert(h->cost==q.after_upkeep && h->known.cost==q.after_upkeep);
    assert(h->spent==spent+q.cost+q.after_upkeep && h->known.stock==h->spent);
    assert(R.cash==cash-q.cost+base+q.after && R.expenses==expenses+q.cost);
    assert(R.receipts==receipts+base+q.after && !R.debt && !h->due);
}

static void grow(uint8_t blocks)
{
    while (R.city_data[WARD]<blocks) buy_block(street_next(WARD));
}

static void fees(void)
{
    R.trial_rules=T_ESTATE;
    for (uint8_t blocks=0;blocks<40u;++blocks) {
        uint8_t fee=blocks>3u ? (blocks-2u)/2u : 0;
        if (fee>TRIAL_UPKEEP_CAP) fee=TRIAL_UPKEEP_CAP;
        assert(trial_upkeep(blocks,10,0)==fee);
        assert(!trial_upkeep(blocks,0,0) && !trial_upkeep(blocks,10,1));
        assert(!trial_upkeep(blocks,10,2));
        assert(trial_upkeep(blocks,1,0)==(fee!=0));
    }
    R.trial_rules=T_MARKET|T_CHAPEL;
    assert(!trial_upkeep(10,10,0));
}

static void wait_shift(void)
{
    quiet_shift();
    assert(campaign_act(ACT_WAIT,1)==OKAY);
}

static void local_shift(uint16_t gross,uint16_t cost,uint16_t net,uint8_t units)
{
    Holding *h=&R.site[ID];
    uint16_t cash=R.cash,expenses=R.expenses,receipts=R.receipts;
    uint16_t earned=h->earned,spent=h->spent;
    uint8_t toll=units!=0;
    wait_shift();
    assert(h->units==units && h->known.units==units);
    assert(h->gross==gross && h->known.gross==gross && h->earned==earned+gross);
    assert(h->cost==cost && h->known.cost==cost && h->spent==spent+cost);
    assert(h->known.stock==h->spent && h->known.till==h->earned);
    assert(!h->remitted && !h->due && !h->bag && !R.debt);
    assert(R.cash==cash+net-toll && R.expenses==expenses+toll && R.receipts==receipts+net);
}

static void production(void)
{
    /* Choose a real printer and take the approach deeds to its door. */
    StreetRoute route;
    uint8_t printer=NONE;
    for (uint16_t seed=0;seed<16u && printer==NONE;++seed) {
        open_ward(seed,T_ESTATE);
        for (uint8_t cell=0;cell<STREET_CELLS;++cell) {
            if (street_ward(cell)!=WARD || street_kind(cell)!=ST_GUILD) continue;
            street_approach(cell,&route);
            if (route.count && route.count<=8u) { printer=cell; break; }
        }
    }
    assert(printer!=NONE);
    for (uint8_t i=0;i<route.count;++i) buy_block(route.lots[i]);
    grow(8);
    R.inventory[GLASS]=1;
    assert(campaign_act(ACT_IMPROVE,printer)==OKAY);
    assert(street_sane() && street_held(printer));
    assert(campaign_act(ACT_HIRE,0)==OKAY);
    assert(campaign_act(ACT_ASSIGN,ID*8u+1u)==OKAY);
    assert(campaign_act(ACT_AUTOMATE,WARD)==OKAY);
    assert(R.votes[WARD]==3u);

    /* A checked box, a manual batch and a blocked order all remain idle. */
    R.inventory[CINDER]=1;
    R.inventory[SALT]=1;
    assert(campaign_act(ACT_MAKE,WARD)==OKAY);
    local_shift(7,TRIAL_UPKEEP_CAP,7-TRIAL_UPKEEP_CAP,0);
    R.inventory[CINDER]=R.inventory[SALT]=2;
    R.inventory[GLASS]=99;
    local_shift(7,TRIAL_UPKEEP_CAP,7-TRIAL_UPKEEP_CAP,0);
    assert(R.inventory[CINDER]==2 && R.inventory[SALT]==2);

    R.inventory[GLASS]=0;
    R.cash=0;
    local_shift(7,TRIAL_UPKEEP_CAP,7-TRIAL_UPKEEP_CAP,0);
    R.press=1u<<TWIN_MOULD;
    local_shift(11,1,11,2); /* One automated batch earns the printer bonus once. */
    assert(R.inventory[GLASS]==2);
    R.officer[0].dead=DEAD;
    local_shift(7,TRIAL_UPKEEP_CAP,7-TRIAL_UPKEEP_CAP,0);

    R.votes[WARD]=1;
    local_shift(4,TRIAL_UPKEEP_CAP<2 ? TRIAL_UPKEEP_CAP : 2,
                4-(TRIAL_UPKEEP_CAP<2 ? TRIAL_UPKEEP_CAP : 2),0);
    R.votes[WARD]=0;
    local_shift(2,0,2,0);
    assert(!street_rent(WARD));
    R.votes[WARD]=3;
    R.site[ID].fault=RUIN;
    local_shift(0,0,0,0);
    assert(!street_rent(WARD) && street_held(printer));
}

static void postal(void)
{
    open_ward(0x51a7,T_ESTATE);
    grow(8);
    Holding *h=&R.site[ID];
    uint16_t cash=R.cash=0,expenses=R.expenses,receipts=R.receipts;
    uint16_t earned=h->earned,spent=h->spent,tick=h->known.tick;
    R.where=HOME_PIT;
    R.home=R.posts[HOME_PIT];
    uint8_t delay=campaign_delay(ID),net=7-TRIAL_UPKEEP_CAP;
    assert(delay>1u);
    wait_shift();
    assert(h->due==delay && h->bag==net && h->letter.cost==TRIAL_UPKEEP_CAP);
    assert(h->letter.gross==7 && h->known.tick==tick && R.cash==cash);
    for (uint8_t i=1;i<delay;++i) {
        wait_shift();
        assert(h->due==delay-i && h->bag==net && R.cash==cash);
        assert(h->remitted==i*net && h->known.tick==tick);
    }
    wait_shift();
    assert(R.cash==cash+net && h->known.tick==tick+1u && h->known.cost==TRIAL_UPKEEP_CAP);
    assert(h->due==delay && h->bag==delay*net && !h->remitted);
    assert(h->earned==earned+(delay+1u)*7u && h->spent==spent+(delay+1u)*TRIAL_UPKEEP_CAP);
    assert(!R.debt && R.expenses==expenses);
    campaign_report(ID,1);
    assert(!h->due && !h->bag && R.cash==cash+(delay+1u)*net);
    assert(R.receipts==receipts+(delay+1u)*net);
    campaign_report(ID,1);
    assert(R.receipts==receipts+(delay+1u)*net);
}

static void card(uint8_t page,uint8_t ref,uint8_t order)
{
    Realm before;
    memcpy(&before,&R,sizeof R);
    memset(&U,0,sizeof U);
    U.page=page;
    U.ref=U.arg=ref;
    U.code=order;
    if (page==PG_APPROACH) page_approach();
    else page_blocks();
    if (U.invalid) fprintf(stderr,"Page %u row %u clipped: %s\n",page,U.invalid-1u,U.line[U.invalid-1u]);
    assert(!U.invalid && U.choices<=12 && !memcmp(&before,&R,sizeof R));
    for (uint8_t y=U.start;y<18u;++y) {
        unsigned width=U.style[y]==4 ? 14 : y==17u ? 0 : 5;
        for (const char *p=U.line[y];*p;++p) {
            assert(*p>=32 && *p<=124);
            width+=advance[*p-32];
        }
        if (width>160u) fprintf(stderr,"Page %u row %u at %u px: %s\n",page,y,width,U.line[y]);
        assert(width<=160u);
    }
}

static void quotes(void)
{
    open_ward(0x51a7,T_ESTATE);
    grow(3);
    uint8_t cell=street_next(WARD);
    card(PG_BLOCK,cell,0);
    assert(!strcmp(U.line[9],"Idle net   $2 to $1   -$1 upkeep"));
    assert(strstr(U.line[13],"Auto batch"));
    card(PG_CONFIRM,cell,ACT_BLOCK);
    assert(!strcmp(U.line[10],"Idle net   $2 to $1   -$1 upkeep"));
    assert(strstr(U.line[16],"Auto batch"));
    card(PG_APPROACH,cell,0);
    assert(!strcmp(U.line[11],"Idle net   $2 to $1"));
    assert(strstr(U.line[13],"Upkeep $1"));
    buy_block(cell);
    card(PG_ADDRESSES,0,0);
    assert(strstr(U.line[4],"4 lots Net $1"));
    assert(strstr(U.line[8],"Auto batch"));
    card(PG_PRECINCT,WARD,0);
    assert(strstr(U.line[4],"Idle net $1") && strstr(U.line[5],"Upkeep $1"));
    assert(street_rent(WARD)==1u);

    /* A funded service keeps its full separately quoted payoff. */
    uint8_t project=NONE;
    for (uint8_t c=0;c<STREET_CELLS;++c) {
        StreetQuote q;
        street_quote(c,&q);
        if (q.tile.ward==WARD && q.tile.held && q.cost && q.service==ST_HOSPICE) {
            project=c;
            R.inventory[q.good]=1;
            assert(q.rent==1 && q.after==2 && q.after_upkeep==1);
            break;
        }
    }
    assert(project!=NONE);
    card(PG_CONFIRM,project,ACT_IMPROVE);
    assert(!strcmp(U.line[10],"Idle net   $1 to $2   -$1 upkeep"));
    assert(campaign_act(ACT_IMPROVE,project)==OKAY);
    local_shift(6,1,5,0);

    open_ward(0x51a7,0);
    grow(8);
    assert(street_rent(WARD)==4u);
    local_shift(7,0,7,0);
    card(PG_ADDRESSES,0,0);
    assert(!strstr(U.line[4],"Idle") && !*U.line[8]);
}

int main(void)
{
    fees();
    quotes();
    production();
    postal();
    printf("PASS estate trial with upkeep cap $%u\n",TRIAL_UPKEEP_CAP);
}
