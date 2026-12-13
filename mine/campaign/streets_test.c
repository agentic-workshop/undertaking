/* ONO-109. Deed-by-deed checks of the real model and the solicitor's
 * cards. The controller replay separately plays a new deed on the ROM. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "album.h"
#include "streets.h"
#include "rail.h"
#include "face.h"

Album album;
static unsigned layouts,widest,refusals,claims_made,discounts,service_types;
static unsigned cheapest=255,dearest;
static uint64_t plans[65536];

/* Reach every developed block from its own workshop without crossing a
 * competing district, stepping diagonally or walking through an office. */
static void audit(uint8_t stage,StreetTile *prior)
{
    StreetTile plan[STREET_CELLS];
    unsigned valid[ST_AVENUE+1]={0}, civic[9]={0}, contested[4]={0};
    unsigned available[4]={0};
    uint8_t seen[STREET_CELLS]={0}, reached[STREET_CELLS];
    unsigned n=0,newly_open=0;
    uint64_t fingerprint=14695981039346656037ull;
    R.city_stage=stage;
    for (unsigned c=0;c<STREET_CELLS;++c) {
        StreetTile *t=plan+c;
        street_tile(c,t);
        assert(t->ward<WARDS && t->kind<=ST_AVENUE && t->variant<=3);
        assert(t->id==street_at(c) && t->ward==street_ward(c));
        assert(!t->stalled && !t->active);
        if (stage) {
            assert(prior[c].id==t->id && prior[c].ward==t->ward);
            assert(prior[c].roads==t->roads && prior[c].river==t->river);
            if (prior[c].kind!=t->kind) {
                assert(prior[c].kind==ST_MARSH);
                ++newly_open;
            }
        }
        prior[c]=*t;
        if (stage==2) {
            /* Count land use and destinations independently of the art
             * variant, market day, ownership and family bids. */
            uint32_t detail=t->id | t->ward<<8 | t->kind<<10 | t->roads<<14 | t->river<<18;
            fingerprint=(fingerprint^detail)*1099511628211ull;
        }
        if (t->contested) {
            assert(!t->held && t->id==NONE && t->kind!=ST_MARSH && t->kind!=ST_CANAL);
            ++contested[t->ward];
        }
        ++valid[t->kind];
        if (t->id!=NONE) {
            assert(t->id<9u && t->kind==ST_HALL);
            ++civic[t->id];
            assert(street_address(t->id)==c);
            if (t->id<WARDS) {
                assert(t->held && t->ward==t->id);
                reached[n++]=c;
                seen[c]=1;
            }
        } else if (t->kind!=ST_MARSH && t->kind!=ST_CANAL) ++available[t->ward];
        if (t->river) {
            if (t->roads) {
                assert(t->river==(ST_N|ST_S) && t->roads==(ST_E|ST_W));
                assert(t->kind==ST_BRIDGE || t->id==4u);
            } else assert(t->kind==ST_CANAL);
        } else assert(t->kind!=ST_BRIDGE && t->kind!=ST_CANAL);
        if (c%13u) {
            assert(((t-1)->roads&ST_E)*4==(t->roads&ST_W));
            assert(((t-1)->river&ST_E)*4==(t->river&ST_W));
        }
        if (c>=13u) {
            assert(((t-13)->roads&ST_S)==(t->roads&ST_N)*4);
            assert(((t-13)->river&ST_S)==(t->river&ST_N)*4);
        }
    }
    assert(valid[ST_HALL]==9 && valid[ST_BRIDGE]==2);
    assert(!stage || newly_open);
    if (stage==2) plans[R.seed]=fingerprint;
    assert((valid[ST_MARSH]>0)==(stage<2));
    for (unsigned k=0;k<=ST_AVENUE;++k) if (k!=ST_MARSH) assert(valid[k]);
    for (unsigned k=0;k<9;++k) assert(civic[k]==1);
    /* On every deed all five privileges can be earned before either
     * expansion. The Exchange always depends on both riverbanks. */
    for (uint8_t id=ST_EXCHANGE;id<=ST_CLUB;++id) {
        uint8_t at=street_address(id),sides=0;
        assert(at>=13 && at<130 && at%13 && at%13<12);
        const int steps[]={-13,1,13,-1};
        for (uint8_t d=0;d<4;++d) {
            uint8_t cell=at+steps[d];
            assert(street_office(cell)==id && plan[cell].id==NONE);
            if (plan[cell].kind!=ST_CANAL && plan[cell].kind!=ST_MARSH) ++sides;
        }
        assert(sides>=2 && !street_privilege(id));
        if (id==ST_EXCHANGE) assert(sides==2 && plan[at-1].ward!=plan[at+1].ward);
    }
    for (unsigned w=0;w<4;++w) assert(available[w]>=5 && contested[w]==1);
    for (unsigned k=0;k<n;++k) {
        uint8_t c=reached[k];
        int moves[]={c-13,c+13,c-1,c+1};
        for (unsigned i=0;i<4;++i) {
            int d=moves[i];
            if ((i==2 && !(c%13u)) || (i==3 && (c%13u)==12) ||
                d<0 || d>=143 || seen[d] || plan[c].ward!=plan[d].ward) continue;
            if (plan[d].kind==ST_CANAL || plan[d].kind==ST_HALL || plan[d].kind==ST_MARSH) continue;
            seen[d]=1;
            reached[n++]=(uint8_t)d;
        }
    }
    for (unsigned c=0;c<143;++c) {
        const StreetTile *t=plan+c;
        if (t->kind!=ST_MARSH && t->kind!=ST_CANAL && t->id==NONE) assert(seen[c]);
    }
}

static int compare(const void *p,const void *q)
{
    uint64_t a=*(const uint64_t *)p,b=*(const uint64_t *)q;
    return (a>b)-(a<b);
}

static void all_maps(void)
{
    uint32_t fnv=2166136261u;
    StreetTile prior[STREET_CELLS];
    for (unsigned seed=0;seed<65536u;++seed) {
        campaign_start((uint16_t)seed);
        uint16_t rng=R.rng;
        for (unsigned i=0;i<9;++i) fnv=(fnv^street_address(i))*16777619u;
        for (unsigned i=0;i<WARDS;++i) {
            R.site[DISTRICT+i].owned=1;
            R.votes[i]=1;
        }
        R.turn=seed>>7;
        for (uint8_t stage=0;stage<3;++stage) audit(stage,prior);
        assert(R.rng==rng && street_sane());
    }
    /* The independent Python itinerary must give the same address digest. */
    assert(fnv==0xbfaf9babu);
    qsort(plans,65536,sizeof *plans,compare);
    unsigned distinct=1;
    for (unsigned i=1;i<65536;++i) distinct+=plans[i]!=plans[i-1];
    printf("PASS %u distinct plans by district, purpose, route and office\n",distinct);
    assert(distinct==65536);
    printf("PASS 65536 deeds, 3 growth stages, 143 cells, 4 independent frontages, digest %08x\n",fnv);
}

static void card(uint8_t page,uint8_t cell,uint8_t code)
{
    Realm before;
    memcpy(&before,&R,sizeof R);
    memset(&U,0,sizeof U);
    U.page=page;
    U.overlay=R.turn&1u;
    U.arg=U.ref=U.city=cell;
    U.code=code;
    page_blocks();
    assert(!memcmp(&before,&R,sizeof R));
    ++layouts;
    assert(!U.invalid && U.choices<=12 && (U.choices || page==PG_TOWN));
    if (page==PG_PRIVILEGE && cell>=ST_EXCHANGE && cell<=ST_CLUB) {
        static const char *const sides[]={"North","East","South","West"};
        const int steps[]={-13,1,13,-1};
        uint8_t centre=street_address(cell);
        for (unsigned d=0;d<4;++d) {
            uint8_t where=centre+steps[d],kind=street_kind(where),selectable=0;
            unsigned line=5u+d*2u;
            assert(strstr(U.line[line],sides[d]));
            for (unsigned j=0;j<U.choices;++j) {
                if (U.row[j]==line) {
                    assert(U.opcode[j]==OP_LOCATE && U.param[j]==where);
                    ++selectable;
                }
            }
            assert(selectable==(kind!=ST_CANAL && kind!=ST_MARSH));
        }
    }
    for (unsigned i=0;i<U.choices;++i) {
        assert(U.row[i]>=U.start && U.row[i]<17 && (!i || U.row[i]>U.row[i-1]));
        assert(U.style[U.row[i]]==4 && *U.line[U.row[i]]);
        if (U.opcode[i]==OP_LOCATE) assert(U.param[i]<STREET_CELLS);
    }
    for (unsigned y=U.start;y<18;++y) {
        if (!U.line[y][0]) continue;
        unsigned width=U.style[y]==4 ? 14 : y==17 ? 0 : 5;
        for (const char *s=U.line[y];*s;++s) {
            assert(*s>=32 && *s<=124);
            width+=advance[*s-32];
        }
        if (--width>159) {
            fprintf(stderr,"Overflow %u cell %u row %u at %u px: %s\n",page,cell,y,width,U.line[y]);
            abort();
        }
        if (width>widest) widest=width;
    }
}

static void cards(void)
{
    for (unsigned i=0;i<24;++i) {
        campaign_start((uint16_t)(0x51a7u+40503u*i));
        R.where=CITY;
        R.turn=65535u-i;
        R.cash=i&1u ? 65535u : 0;
        R.crisis=1;
        R.clock=i&1u ? 1u : 33u;
        R.city_stage=i%3u;
        memset(R.inventory,i&2u ? 99 : 0,sizeof R.inventory);
        for (unsigned mode=0;mode<7u;++mode) {
            memset(R.blocks,0,sizeof R.blocks);
            for (uint8_t w=0;w<WARDS;++w) {
                Holding *h=R.site+DISTRICT+w;
                h->owned=mode!=0;
                h->fault=mode==4u ? RUIN : CLEAR;
                R.votes[w]=mode==5u ? 0 : mode==6u ? 5u : 1u;
                R.city_data[w]=mode==6u ? 38u : mode==3u ? 4u : mode==2u ? 1u : 0u;
                R.city_data[w+4u]=0;
                if (mode>=2u) {
                    uint8_t seat=street_next(w);
                    assert(seat!=NONE);
                    R.blocks[seat>>3]|=1u<<(seat&7u);
                    if (mode>=3u) R.city_data[w+4u]=seat+1u;
                }
                card(PG_PRECINCT,w,0);
            }
            card(PG_ADDRESSES,0,0);
            card(PG_PRIVILEGE,0,0);
            for (uint8_t id=ST_EXCHANGE;id<=ST_CLUB;++id) card(PG_PRIVILEGE,id,0);
            for (uint8_t cell=0;cell<143;++cell) {
                card(PG_TOWN,cell,0);
                if (street_at(cell)!=NONE) continue;
                card(PG_BLOCK,cell,0);
                if (street_kind(cell)==ST_CANAL || street_kind(cell)==ST_MARSH) continue;
                card(PG_CONFIRM,cell,ACT_BLOCK);
                uint8_t bit=1u<<(cell&7u),old=R.blocks[cell>>3];
                R.blocks[cell>>3]|=bit;
                card(PG_BLOCK,cell,0);
                card(PG_CONFIRM,cell,ACT_IMPROVE);
                R.blocks[cell>>3]=old;
            }
        }
    }
    printf("PASS %u city cards, right edge %u/160 pixels\n",layouts,widest);
}

/* Use normal House orders on an isolated workshop. No other lease can
 * contribute to the cash or the last statement in these comparisons. */
static Holding *opening(unsigned seed,unsigned w)
{
    campaign_start((uint16_t)seed);
    R.ready=1;
    R.where=CITY;
    R.home=R.posts[CITY];
    R.cash=3000;
    R.month=0;
    assert(campaign_act(ACT_BUY,DISTRICT+w)==OKAY);
    R.site[DISTRICT+w].timer=200;
    return &R.site[DISTRICT+w];
}

static void refused(uint8_t code,uint8_t cell,uint8_t reason)
{
    R.act_cost=R.act_value=0;
    R.act_good=NONE;
    Realm before;
    memcpy(&before,&R,sizeof R);
    assert(campaign_act(code,cell)==reason);
    assert(!memcmp(&before,&R,sizeof R));
    ++refusals;
}

static void safeguards(void)
{
    Holding *h=opening(0x51a7,0);
    uint8_t c=street_next(0);
    assert(c!=NONE && !street_held(c));
    for (unsigned i=STREET_CELLS;i<256;++i) {
        refused(ACT_BLOCK,i,BAD_SITE);
        refused(ACT_IMPROVE,i,BAD_SITE);
    }
    refused(ACT_BLOCK,71,BAD_SITE);
    R.where=HOME_PIT;
    refused(ACT_BLOCK,c,BAD_SITE);
    R.where=CITY;
    refused(ACT_BLOCK,street_next(1),NEED_TITLES);
    refused(ACT_IMPROVE,c,NEED_TITLES);
    h->fault=RUIN;
    refused(ACT_BLOCK,c,CLOSED);
    h->fault=CLEAR;
    R.votes[0]=0;
    refused(ACT_BLOCK,c,CLOSED);
    R.votes[0]=1;
    StreetQuote q;
    street_quote(c,&q);
    R.cash=q.cost-1u;
    refused(ACT_BLOCK,c,SHORT_CASH);
    R.cash=100;
    assert(campaign_act(ACT_BLOCK,c)==OKAY);
    refused(ACT_BLOCK,c,ALREADY);
    refused(ACT_IMPROVE,c,NEED_GOODS);
    R.inventory[q.good]=1;
    R.cash=5;
    refused(ACT_IMPROVE,c,SHORT_CASH);
    ++R.cash;
    assert(campaign_act(ACT_IMPROVE,c)==OKAY);
    refused(ACT_IMPROVE,c,ALREADY);
    assert(street_sane());
    h->owned=0;
    assert(!street_sane());
    h->owned=1;
    Realm good;
    memcpy(&good,&R,sizeof R);
    R.blocks[17]|=128u;
    assert(!street_sane());
    memcpy(&R,&good,sizeof R);
    ++R.city_data[0];
    assert(!street_sane());
    memcpy(&R,&good,sizeof R);
    ++R.city_data[4];
    assert(!street_sane());
    memcpy(&R,&good,sizeof R);
    R.blocks[71u>>3]|=1u<<(71u&7u);
    assert(!street_sane());

    /* Even when both banks are developed, the row seam is not a side. */
    opening(0x51a7,street_ward(13));
    R.city_stage=2;
    R.blocks[1]=16;
    street_quote(13,&q);
    assert(!q.sides && !street_sane());
    memset(R.blocks,0,sizeof R.blocks);
    R.blocks[1]=32;
    R.city_data[q.tile.ward]=1;
    assert(!street_sane());
    memset(R.blocks,0,sizeof R.blocks);
    R.city_data[q.tile.ward]=0;
    refused(ACT_BLOCK,13,BAD_SITE);
    printf("PASS %u cost, access, ingredient and duplicate refusals, damaged plans rejected\n",refusals);
}

static void competing_bids(void)
{
    /* The 51A7 Eberl offer turns clockwise around the Glassworks.
     * Point 28 costs $15, $11 or $8 depending on the House position. */
    static const uint8_t fronts[]={28,16,30,42};
    Holding *h=opening(0x51a7,0);
    StreetQuote q;
    for (uint8_t i=0;i<16u;++i) {
        R.turn=i;
        for (uint8_t d=0;d<4u;++d) {
            street_quote(fronts[d],&q);
            assert(q.sides==1u && q.tile.contested==(d==i/4u));
            if (!d) assert(q.cost==(i<4u ? 15u : 11u));
        }
    }
    R.turn=0;
    R.votes[0]=3;
    street_quote(28,&q);
    assert(!q.tile.contested && q.cost==11u);
    R.votes[0]=1;
    h->fault=RUIN;
    street_quote(28,&q);
    assert(!q.tile.contested);
    h->fault=CLEAR;
    refused(ACT_BLOCK,41,BAD_SITE);
    assert(campaign_act(ACT_BLOCK,42)==OKAY);
    assert(campaign_act(ACT_BLOCK,41)==OKAY);
    street_quote(28,&q);
    assert(!q.tile.contested && q.cost==8u && q.sides==2u);
    assert(campaign_act(ACT_BLOCK,28)==OKAY && R.act_cost==8u);
    puts("PASS moving bids, suppressed at three support, overturned by a second frontage");
}

static void sponsor(uint8_t cell)
{
    StreetQuote q;
    street_quote(cell,&q);
    ++R.inventory[q.good];
    assert(campaign_act(ACT_IMPROVE,cell)==OKAY && street_sane());
}

static void privileges(void)
{
    /* Light B4 before buying C5. The cartridge replay signs the lots
     * in the other order and lights the lamps last. */
    opening(0x51a7,0);
    StreetQuote q;
    assert(campaign_act(ACT_BLOCK,16)==OKAY);
    sponsor(16);
    assert(street_progress(ST_COUNCIL)==(1|ST_LIT));
    street_quote(30,&q);
    assert(q.earns==ST_COUNCIL && q.loses==NONE);
    assert(campaign_act(ACT_BLOCK,30)==OKAY && street_privilege(ST_COUNCIL));
    street_quote(30,&q);
    assert(q.loses==NONE && q.earns==NONE);
    sponsor(30);
    assert(street_privilege(ST_COUNCIL));
    assert(campaign_act(ACT_BLOCK,42)==OKAY);
    street_quote(42,&q);
    assert(q.earns==NONE && q.loses==ST_COUNCIL);
    sponsor(42);
    assert(street_progress(ST_COUNCIL)==2u);

    /* Use a fully signed survey to move one concession among the five
     * public doors. Test temporary loss, restoration and a backup service. */
    opening(0x51a7,0);
    R.city_stage=2;
    uint8_t ordinary[WARDS]={0};
    for (uint8_t w=1;w<WARDS;++w) assert(campaign_act(ACT_BUY,DISTRICT+w)==OKAY);
    for (uint8_t c=0;c<STREET_CELLS;++c) {
        StreetTile t;
        street_tile(c,&t);
        if (t.id!=NONE || t.kind==ST_CANAL) continue;
        ++R.city_data[t.ward];
        R.blocks[c>>3]|=1u<<(c&7u);
        if (street_office(c)==NONE) ordinary[t.ward]=c;
    }
    assert(street_sane());
    for (uint8_t id=ST_EXCHANGE;id<=ST_CLUB;++id) {
        uint8_t c=street_address(id)+1u;
        if (street_kind(c)==ST_CANAL) c-=2u;
        uint8_t w=street_ward(c);
        street_quote(c,&q);
        assert(q.office==id && q.earns==id && q.loses==NONE);
        card(PG_CONFIRM,c,ACT_IMPROVE);
        sponsor(c);
        assert(street_privilege(id));
        card(PG_PRIVILEGE,id,0);
        card(PG_ADDRESSES,0,0);
        R.votes[w]=0;
        assert(!street_privilege(id));
        R.votes[w]=1;
        R.site[DISTRICT+w].fault=RAID;
        assert(!street_privilege(id));
        R.site[DISTRICT+w].fault=CLEAR;
        assert(street_privilege(id));
        if (id==ST_CLUB) {
            R.heat=6;
            R.month=0;
            R.turn=3; campaign_politics(); assert(R.heat==6);
            R.turn=4; campaign_politics(); assert(R.heat==5);
            R.turn=7; campaign_politics(); assert(R.heat==4);
            R.turn=11; campaign_politics(); assert(R.heat==3);
        }
        street_quote(ordinary[w],&q);
        assert(q.loses==id);
        card(PG_CONFIRM,ordinary[w],ACT_IMPROVE);
        sponsor(ordinary[w]);
        assert(!street_privilege(id));
    }
    R.month=1; /* Check cooling between intrigues. */
    R.turn=18;
    campaign_politics();
    assert(R.heat==3);
    sponsor(70);
    sponsor(72);
    street_quote(ordinary[street_ward(70)],&q);
    assert(q.loses==NONE);
    sponsor(ordinary[street_ward(70)]);
    assert(street_privilege(ST_EXCHANGE));
    R.votes[street_ward(70)]=0;
    assert(!street_privilege(ST_EXCHANGE));
    R.votes[street_ward(70)]=1;
    assert(street_privilege(ST_EXCHANGE));
    /* An offer can also trade one favour for another. The operating
     * service on F6 moves from the Exchange to the Cinder Club's F2. */
    sponsor(ordinary[street_ward(72)]);
    sponsor(70);
    street_quote(66,&q);
    assert(q.loses==ST_EXCHANGE && q.earns==ST_CLUB);
    card(PG_CONFIRM,66,ACT_IMPROVE);
    sponsor(66);
    assert(!street_privilege(ST_EXCHANGE) && street_privilege(ST_CLUB));
    street_quote(70,&q);
    assert(q.loses==ST_CLUB && q.earns==ST_EXCHANGE);
    card(PG_CONFIRM,70,ACT_IMPROVE);
    puts("PASS five civic privileges, withdrawal, backup service, heat and interrupted support");
}

static void service(uint8_t cell,uint8_t w,const StreetQuote *q)
{
    Holding *h=R.site+DISTRICT+w;
    uint8_t bit=1u<<q->service;
    if (service_types&bit) return;
    service_types|=bit;
    unsigned stock=++R.inventory[q->good];
    unsigned old=R.turn,cash=R.cash;
    uint8_t prior=R.city_data[4u+w];
    assert(campaign_act(ACT_IMPROVE,cell)==OKAY);
    assert(R.turn==old && R.cash==cash-6u && R.inventory[q->good]==stock-1u);
    assert(street_rent(w)==q->after && street_sane());
    if (prior) {
        StreetTile previous;
        street_tile(prior-1u,&previous);
        assert(!previous.active && previous.held);
    }
    StreetTile seat;
    street_tile(cell,&seat);
    assert(seat.active && seat.held && !seat.stalled);
    unsigned bonus=q->service==ST_HOSPICE ? 1u : q->service==ST_PATROL ? 2u : 0u;
    assert(street_guard(w)==(R.city_data[w]>=2u)+bonus);
    if (q->service==ST_TRAM) {
        uint8_t pair=rail_pair(HOME_PIT,CITY);
        assert(!rail_city(HOME_PIT));
        assert(campaign_act(ACT_CONNECT,pair)==OKAY);
        assert(rail_city(HOME_PIT) && street_rent(w)==q->after+2u);
        assert(campaign_act(ACT_LIFT_LINE,pair)==OKAY);
        assert(!rail_city(HOME_PIT) && street_rent(w)==q->after);
    }
    if (q->service==ST_PRINTER) {
        R.research=2;
        for (uint8_t i=0;i<2;++i) ++R.inventory[campaign_supplies(GLASS+w,i)];
        assert(campaign_act(ACT_AUTOMATE,w)==OKAY);
        assert(campaign_act(ACT_WAIT,1)==OKAY);
        assert(h->known.units==1 && h->known.gross==6u+(R.votes[w]>1u)+q->after);
        assert(campaign_act(ACT_AUTOMATE,w)==OKAY);
    }
}

static void fill(unsigned seed,uint8_t w)
{
    Holding *h=opening(seed,w);
    R.city_stage=2;
    assert(campaign_act(ACT_HIRE,0)==OKAY);
    assert(campaign_act(ACT_ASSIGN,(DISTRICT+w)*8u+1u)==OKAY);
    unsigned available=0;
    for (uint8_t i=0;i<STREET_CELLS;++i) {
        StreetTile t;
        street_tile(i,&t);
        if (t.ward==w && t.id==NONE && t.kind!=ST_CANAL) ++available;
    }
    for (unsigned i=0;i<available;++i) {
        uint8_t c=street_next(w);
        assert(c!=NONE && !street_held(c));
        StreetQuote q;
        street_quote(c,&q);
        assert(q.tile.ward==w && q.sides && q.cost);
        if (q.cost<cheapest) cheapest=q.cost;
        if (q.cost>dearest) dearest=q.cost;
        if (q.sides>1u) ++discounts;
        unsigned before=R.cash,paid=R.expenses,turn=R.turn;
        assert(campaign_act(ACT_BLOCK,c)==OKAY);
        ++claims_made;
        assert(R.turn==turn+1u && R.act_cost==q.cost && R.expenses==paid+q.cost);
        assert(R.cash==before-q.cost+h->known.gross);
        assert(R.votes[w]==1u+(i>=1u)+(i>=4u));
        assert(street_rent(w)==q.after && R.city_data[w]==i+1u);
        assert(h->known.gross==2u+(R.votes[w]>1u)+q.after);
        assert(h->known.stock==h->spent && street_held(c) && street_sane());
        assert(R.receipts+3000u==R.cash+R.expenses);
        street_quote(c,&q);
        service(c,w,&q);
    }
    assert(street_next(w)==NONE);
    /* An adverse report stops rent but the deed survives. */
    R.votes[w]=0;
    assert(!street_rent(w) && !street_guard(w));
    assert(campaign_act(ACT_WAIT,1)==OKAY && h->known.gross==2);
    R.votes[w]=2;
    h->fault=RUIN;
    assert(!street_rent(w) && !street_guard(w));
    assert(campaign_act(ACT_WAIT,1)==OKAY && !h->known.gross);
    h->fault=CLEAR;
    assert(street_rent(w)>=4 && street_sane());
}

/* Play out identical intrigue draws with and without the protection
 * earned by taking a pair of blocks. */
static void influence(void)
{
    Holding *h=opening(17,0);
    uint8_t w=0;
    for (uint8_t i=0;i<2u;++i) {
        assert(campaign_act(ACT_BLOCK,street_next(w))==OKAY);
    }
    assert(R.votes[w]==2 && street_guard(w)==1);
    R.turn=6;
    Realm keep;
    memcpy(&keep,&R,sizeof R);
    unsigned saved=0;
    for (unsigned seed=1;seed<=256;++seed) {
        memcpy(&R,&keep,sizeof R);
        R.rng=(uint16_t)seed;
        campaign_politics();
        uint8_t strong=R.votes[w];
        memcpy(&R,&keep,sizeof R);
        R.rng=(uint16_t)seed;
        memset(R.blocks,0,sizeof R.blocks);
        memset(R.city_data,0,sizeof R.city_data);
        campaign_politics();
        assert(strong>=R.votes[w]);
        saved+=strong>R.votes[w];
    }
    assert(saved);
    memcpy(&R,&keep,sizeof R);
    /* The rent waits in the same locked bag as the rest of the ward. */
    unsigned cash=R.cash,tick=h->known.tick;
    R.where=HOME_PIT;
    R.home=R.posts[HOME_PIT];
    assert(campaign_act(ACT_WAIT,1)==OKAY);
    assert(h->due && h->known.tick==tick && R.cash==cash && h->bag==4u && h->letter.gross==4u);
    campaign_deliver(DISTRICT+w);
    assert(!h->due && R.cash==cash+4u && h->known.gross==4u);
    printf("PASS delayed rents, %u/256 additional votes protected by two blocks\n",saved);
}

int main(void)
{
    privileges();
    competing_bids();
    safeguards();
    influence();
    for (unsigned seed=0;seed<8;++seed) {
        for (uint8_t w=0;w<WARDS;++w) fill((uint16_t)(seed*40503u+0x51a7u),w);
    }
    assert(service_types==63u && discounts);
    printf("PASS %u deeds through campaign_act, %u frontage discounts, $%u to $%u, six services\n",
           claims_made,discounts,cheapest,dearest);
    cards();
    all_maps();
    return 0;
}
