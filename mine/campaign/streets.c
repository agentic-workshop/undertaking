/* Saint Orra's survey occupies one 143-bit folio, four counts and four
 * civic concessions. All other geometry is read from the original deed
 * and address book on demand. */
#include <string.h>
#include "streets.h"
#include "rail.h"

typedef char PlanFits[TOWN_COLS==13 && TOWN_ROWS==11 && TOWN_SIZE==143 &&
    sizeof(R.blocks)==18 && sizeof(R.city_data)==8 ? 1 : -1];

/* Industry grew up at four crossings. The court, bank, college and
 * club have independent addresses on the approaches. Their old relative
 * ordering is preserved, including for imported deeds. */
static uint8_t occupant(uint8_t slot,uint8_t civic)
{
    for (uint8_t i=0;i<9u;++i) {
        uint8_t id=R.street[i];
        if (civic ? id>4u : id<4u) {
            if (!slot) return id;
            --slot;
        }
    }
    return 0;
}

static uint8_t works_x(uint8_t slot)
{
    return ((slot&1u) ? 9u : 2u)+((R.seed>>slot)&1u);
}

static uint8_t works_y(uint8_t slot)
{
    return slot&2u ? 7u+((R.seed>>5)&1u) : 2u+((R.seed>>4)&1u);
}

static uint8_t works_at(uint8_t slot)
{
    return works_y(slot)*13u+works_x(slot);
}

static uint8_t civil(uint8_t slot)
{
    switch (slot) {
    case 0: return 17u+((R.seed&64u) ? 4u : 0u);
    case 1: return 63u+((R.seed&128u) ? 13u : 0u);
    case 2: return 121u+((R.seed&256u) ? 4u : 0u);
    default: return 53u+((R.seed&512u) ? 13u : 0u);
    }
}

static uint8_t locate(uint8_t id)
{
    if (id==4u) return 71u;
    if (id>8u) return NONE;
    uint8_t slot=0;
    for (uint8_t i=0;i<9u;++i) {
        uint8_t other=R.street[i];
        if (other==id) return id<4u ? works_at(slot) : civil(slot);
        if (id<4u ? other<4u : other>4u) ++slot;
    }
    return NONE;
}

uint8_t street_address(uint8_t id) MINE_BANKED
{
    return locate(id);
}

static uint8_t address(uint8_t cell)
{
    if (cell==71u) return 4;
    if (cell==civil(0)) return occupant(0,1);
    if (cell==civil(1)) return occupant(1,1);
    if (cell==civil(2)) return occupant(2,1);
    if (cell==civil(3)) return occupant(3,1);
    uint8_t slot=cell>=71u ? 2u : 0u;
    if (cell==works_at(slot)) return occupant(slot,0);
    if (cell==works_at(slot+1u)) return occupant(slot+1u,0);
    return NONE;
}

uint8_t street_at(uint8_t cell) MINE_BANKED
{
    return address(cell);
}

static uint8_t ink(const uint8_t *folio,uint8_t cell)
{
    return (folio[cell>>3]>>(cell&7u))&1u;
}

static void sign(uint8_t *folio,uint8_t cell)
{
    folio[cell>>3]|=1u<<(cell&7u);
}

static uint8_t held(uint8_t cell)
{
    if (ink(R.blocks,cell)) return 1;
    uint8_t id=address(cell);
    return id<WARDS && R.site[DISTRICT+id].owned;
}

uint8_t street_held(uint8_t cell) MINE_BANKED
{
    return cell<STREET_CELLS && held(cell);
}

/* The river has two bends on each side of the covered Exchange.
 * Draw the entire elbow between the incoming and outgoing channel,
 * so no waterway or roadway ever jumps a diagonal. */
static uint8_t water(uint8_t x,uint8_t y,uint8_t *west,uint8_t *east)
{
    uint8_t bank=y<5u ? (uint8_t)(R.seed>>10) : (uint8_t)(R.seed>>12);
    uint8_t mouth=bank&1u ? 7u : 5u;
    uint8_t reach=bank&2u ? 7u : 5u;
    uint8_t d=y<5u ? y : 10u-y;
    uint8_t outer=d<=1u ? mouth : d==5u ? 6u : reach;
    uint8_t inner=d==0u ? mouth : d>=4u ? 6u : reach;
    *west=outer<inner ? outer : inner;
    *east=outer<inner ? inner : outer;
    if (x<*west || x>*east) return 0;
    uint8_t mask=0;
    if (x==outer) mask=y<5u ? ST_N : ST_S;
    if (x==inner) mask|=y<5u ? ST_S : ST_N;
    if (x<*east) mask|=ST_E;
    if (x>*west) mask|=ST_W;
    return mask;
}

static uint8_t roads(uint8_t x,uint8_t y,uint8_t slot)
{
    uint8_t north=works_y(0),south=works_y(2);
    uint8_t mask=y==5u || y==north || y==south ? ST_W|ST_E : 0;
    /* Two industrial avenues change alignment at the central square. */
    if (y==5u) {
        if (x==works_x(slot&1u)) mask|=ST_N;
        if (x==works_x(2u+(slot&1u))) mask|=ST_S;
    } else if (x==works_x(slot)) mask|=ST_N|ST_S;
    /* Side roads to the four civic addresses. */
    if (y<=north && x==((R.seed&64u) ? 8u : 4u)) {
        if (y>1u) mask|=ST_N;
        if (y && y<north) mask|=ST_S;
    } else if (y>=south && x==((R.seed&256u) ? 8u : 4u)) {
        if (y<=9u && y>south) mask|=ST_N;
        if (y<9u) mask|=ST_S;
    } else if (y>=4u && y<=5u &&
        ((x==1u && !(R.seed&512u)) || (x==11u && !(R.seed&128u))))
        mask|=y==4u ? ST_S : ST_N;
    return mask;
}

/* The four rival families meet on the river, each with a shifting
 * frontage on the central avenue. The industrial lease is always in its
 * own family's territory. Civic buildings themselves cannot be bought. */
static uint8_t district(uint8_t x,uint8_t y,uint8_t west)
{
    uint8_t south=y>5u;
    if (y==5u) {
        uint8_t front=x<=2u ? 0 : x==3u ? 1 : x<=5u ? 2 : x<=8u ? 3 : x==9u ? 4 : 5;
        south=(R.seed>>front)&1u;
    }
    return south*2u+(x>=west);
}

/* At first the marshes occupy the edge streets. Development opens the
 * two banks in stages. Once a parcel is habitable its purpose is fixed. */
static uint8_t lot(uint8_t x,uint8_t y,uint8_t quay,uint8_t west,uint8_t seed,const StreetTile *t)
{
    static const uint8_t use[]={
        ST_TERRACE,ST_TERRACE,ST_GUILD,ST_MARKET,
        ST_PARK,ST_WATCH,ST_TERRACE,ST_PARK
    };
    if (t->id!=NONE) return ST_HALL;
    if (t->river) return t->roads ? ST_BRIDGE : ST_CANAL;
    if (R.city_stage<2u && (!y || y==10u || !x || x==12u)) {
        if (!R.city_stage || ((x<west)^((R.seed>>14)&1u))) return ST_MARSH;
    }
    if (quay) return ST_QUAY;
    if (t->roads) return ST_AVENUE;
    /* The upper two deed bits rotate the market, garden, guildhall
     * and watch between the four free corners. The lower fourteen
     * already distinguish the industrial and civic routes and canal. */
    if ((x==1u || x==11u) && (y==1u || y==9u)) {
        static const uint8_t corners[]={ST_MARKET,ST_PARK,ST_GUILD,ST_WATCH};
        return corners[(t->ward+(R.seed>>14))&3u];
    }
    return use[seed&7u];
}

static uint8_t touches(const uint8_t *seen,uint8_t cell)
{
    uint8_t x=cell%13u;
    return (x && ink(seen,cell-1u)) || (x<12u && ink(seen,cell+1u)) ||
           (cell>=13u && ink(seen,cell-13u)) || (cell<130u && ink(seen,cell+13u));
}

/* A rival circles the workshop once in sixteen shifts. A second
 * frontage defeats the bid, so its gem and surcharge vanish together. */
static uint8_t rival(uint8_t slot,uint8_t cell,uint8_t ward)
{
    static const int8_t sides[]={-13,1,13,-1};
    return cell==works_at(slot)+sides[((R.turn>>2)+slot+R.dynasty[ward])&3u] &&
           !touches(R.blocks,cell);
}

static void tile(uint8_t cell,StreetTile *t)
{
    uint8_t y=cell/13u,x=cell-y*13u;
    uint8_t west,east;
    t->river=water(x,y,&west,&east);
    uint8_t slot=district(x,y,west);
    uint8_t w=t->ward=occupant(slot,0);
    uint8_t seat=works_at(slot);
    t->id=cell==seat ? w : cell==71u ? 4u : NONE;
    if (t->id==NONE && (x==1u || x==11u || y==1u || y==9u)) {
        uint8_t i=y==1u ? 0 : y==9u ? 2 : x==1u ? 3 : 1;
        if (cell==civil(i)) t->id=occupant(i,1);
    }
    t->roads=roads(x,y,slot);
    uint8_t dice=(uint8_t)(R.seed+113u*cell);
    dice^=dice>>3;
    dice+=(uint8_t)(R.seed>>8);
    dice^=dice<<3;
    t->variant=dice>>6;
    t->kind=lot(x,y,x+1u==west || x==east+1u,west,dice,t);
    Holding *h=R.site+DISTRICT+w;
    t->held=cell==seat ? h->owned : ink(R.blocks,cell);
    t->stalled=t->held && (h->fault || !R.votes[w]);
    t->active=R.city_data[4u+w]==cell+1u;
    t->contested=!t->held && h->owned && !h->fault && R.votes[w] && R.votes[w]<3u &&
                 t->kind!=ST_CANAL && t->kind!=ST_MARSH && t->id==NONE && rival(slot,cell,w);
}

void street_tile(uint8_t cell,StreetTile *t) MINE_BANKED
{
    if (cell>=STREET_CELLS) {
        memset(t,0,sizeof *t);
        t->id=NONE;
        t->kind=ST_MARSH;
        return;
    }
    tile(cell,t);
}

static uint8_t ward_at(uint8_t cell)
{
    if (cell>=STREET_CELLS) return NONE;
    uint8_t y=cell/13u,x=cell-y*13u,west,east;
    water(x,y,&west,&east);
    return occupant(district(x,y,west),0);
}

uint8_t street_ward(uint8_t cell) MINE_BANKED
{
    return ward_at(cell);
}

uint8_t street_kind(uint8_t cell) MINE_BANKED
{
    if (cell>=STREET_CELLS) return NONE;
    StreetTile t;
    tile(cell,&t);
    return t.kind;
}

/* Each district remits its rents through the same courier as the works.
 * A second frontage makes a cheaper deed. A diagonal is never a road. */
static uint8_t sides(uint8_t cell)
{
    uint8_t n=0,x=cell%13u;
    if (x) n+=held(cell-1u);
    if (x<12u) n+=held(cell+1u);
    if (cell>=13u) n+=held(cell-13u);
    if (cell<130u) n+=held(cell+13u);
    return n;
}

static uint8_t service(uint8_t kind)
{
    switch (kind) {
    case ST_BRIDGE: case ST_QUAY: return ST_TRAM;
    case ST_AVENUE: return ST_GAS;
    case ST_MARKET: return ST_ARCADE;
    case ST_GUILD: return ST_PRINTER;
    case ST_WATCH: return ST_PATROL;
    default: return ST_HOSPICE;
    }
}

static uint8_t concession(uint8_t w)
{
    uint8_t cell=R.city_data[4u+w];
    if (!cell) return NONE;
    StreetTile t;
    tile(cell-1u,&t);
    return service(t.kind);
}

static uint8_t in_business(uint8_t w)
{
    const Holding *h=R.site+DISTRICT+w;
    return h->owned && !h->fault && R.votes[w];
}

/* Every office is inset at least one lot from the edge and has its own
 * four neighbours. A civic privilege is entirely geographic. Moving a
 * service can end one privilege just as it earns another. */
static const int8_t steps[]={-13,1,13,-1};
enum { ST_BACKUP=32 };

static uint8_t office(uint8_t cell)
{
    if (cell>=STREET_CELLS) return NONE;
    for (uint8_t i=0;i<4u;++i) {
        uint8_t id=address(cell+steps[i]);
        if (id>=ST_EXCHANGE && id<=ST_CLUB) return id;
    }
    return NONE;
}

uint8_t street_office(uint8_t cell) MINE_BANKED
{
    return office(cell);
}

static uint8_t progress(uint8_t id)
{
    if (id<ST_EXCHANGE || id>ST_CLUB) return 0;
    uint8_t centre=locate(id),result=0;
    for (uint8_t i=0;i<4u;++i) {
        uint8_t cell=centre+steps[i];
        if (!ink(R.blocks,cell)) continue;
        uint8_t w=ward_at(cell);
        if (!in_business(w)) continue;
        ++result;
        if (R.city_data[4u+w]==cell+1u) {
            if (result&ST_LIT) result|=ST_BACKUP;
            result|=ST_LIT;
        }
    }
    if ((result&ST_SIDES)>=2u && (result&ST_LIT)) result|=ST_PRIVILEGED;
    return result;
}

uint8_t street_progress(uint8_t id) MINE_BANKED
{
    return progress(id)&(ST_SIDES|ST_LIT|ST_PRIVILEGED);
}

uint8_t street_privilege(uint8_t id) MINE_BANKED
{
    if (!(R.city_data[4]|R.city_data[5]|R.city_data[6]|R.city_data[7])) return 0;
    return (progress(id)&ST_PRIVILEGED)!=0;
}

static void patronage(uint8_t cell,StreetQuote *q)
{
    q->earns=q->loses=NONE;
    q->office=office(cell);
    if (!q->cost || q->tile.active || !in_business(q->tile.ward)) return;
    uint8_t here=progress(q->office);
    if (!q->tile.held) {
        if (q->sides && (here&ST_SIDES)==1u && (here&ST_LIT)) q->earns=q->office;
        return;
    }
    if ((here&ST_SIDES)>=2u && !(here&ST_LIT)) q->earns=q->office;
    uint8_t from=R.city_data[4u+q->tile.ward];
    if (from) {
        uint8_t old=office(from-1u);
        if (old!=q->office && (progress(old)&(ST_PRIVILEGED|ST_BACKUP))==ST_PRIVILEGED)
            q->loses=old;
    }
}

#ifdef MINE_TRIAL
#if TRIAL_UPKEEP_CAP < 1 || TRIAL_UPKEEP_CAP > 3
#error TRIAL_UPKEEP_CAP must be between 1 and 3
#endif

uint8_t trial_upkeep(uint8_t blocks,uint8_t rent,uint8_t batches) MINE_BANKED
{
    if (!TRIAL_ON(T_ESTATE) || batches || blocks<=3u) return 0;
    uint8_t fee=(blocks-2u)>>1;
    if (fee>TRIAL_UPKEEP_CAP) fee=TRIAL_UPKEEP_CAP;
    return fee>rent ? rent : fee;
}
#endif

static uint8_t rent(uint8_t blocks,uint8_t votes,uint8_t project,uint8_t batches
#ifdef MINE_TRIAL
    ,uint8_t *upkeep
#endif
)
{
    uint8_t cash=(blocks+1u)>>1;
    if (cash>2u*votes) cash=2u*votes;
#ifdef MINE_TRIAL
    /* Only block rent is available for upkeep. Concessions are separate. */
    *upkeep=trial_upkeep(blocks,cash,batches);
#endif
    switch (project) {
    case ST_TRAM: cash+=rail_city(HOME_PIT) ? 3u : 1u; break;
    case ST_GAS: cash+=blocks>=3u ? 2u : 1u; break;
    case ST_ARCADE: cash+=votes>=3u ? 2u : 1u; break;
    case ST_HOSPICE: ++cash; break;
    case ST_PRINTER: if (batches) cash+=4u; break;
    }
    return cash;
}

#ifdef MINE_TRIAL
static uint8_t idle_rent(uint8_t blocks,uint8_t votes,uint8_t project,uint8_t *upkeep)
{
    uint8_t gross=rent(blocks,votes,project,0,upkeep);
    return gross-*upkeep;
}

uint8_t street_idle_rent(uint8_t w,uint8_t *upkeep) MINE_BANKED
{
    *upkeep=0;
    if (w>=WARDS || !R.city_data[w] || !in_business(w)) return 0;
    return idle_rent(R.city_data[w],R.votes[w],concession(w),upkeep);
}
#endif

uint8_t street_rent(uint8_t w) MINE_BANKED
{
#ifdef MINE_TRIAL
    uint8_t upkeep;
    return street_idle_rent(w,&upkeep);
#else
    if (w>=WARDS || !R.city_data[w] || !in_business(w)) return 0;
    return rent(R.city_data[w],R.votes[w],concession(w),0);
#endif
}

static void quote(uint8_t cell,StreetQuote *q)
{
    static const uint8_t materials[]={COIL,CINDER,GLASS,SALT,GLASS,TONIC};
    static const uint8_t prices[]={0,0,14,7,0,6,10,11,9,11,8};
    StreetTile *t=&q->tile;
    tile(cell,t);
    uint8_t w=t->ward,n=R.city_data[w],support=R.votes[w];
    q->service=service(t->kind);
    q->good=materials[q->service];
    q->sides=sides(cell);
    q->cost=prices[t->kind];
    if (q->cost) {
        q->cost+=t->variant;
        if (q->sides>1u) q->cost-=3u;
        else if (t->contested) q->cost+=4u;
#ifdef MINE_HOURS
        uint8_t saving=hours_level(HX_FRANCHISE);
        q->cost=q->cost>saving ? q->cost-saving : 1u;
#endif
    }
    q->support=!t->held && support<5u && (n==1u || n==4u);
    q->rent=q->after=0;
#ifdef MINE_TRIAL
    q->upkeep=q->after_upkeep=0;
#endif
    if (in_business(w)) {
        uint8_t project=concession(w);
#ifdef MINE_TRIAL
        q->rent=idle_rent(n,support,project,&q->upkeep);
        q->after=t->held ? idle_rent(n,support,q->service,&q->after_upkeep) :
            idle_rent(n+1u,support+q->support,project,&q->after_upkeep);
#else
        q->rent=rent(n,support,project,0);
        q->after=t->held ? rent(n,support,q->service,0) : rent(n+1u,support+q->support,project,0);
#endif
    }
    patronage(cell,q);
}

void street_quote(uint8_t cell,StreetQuote *q) MINE_BANKED
{
    if (cell>=STREET_CELLS) {
        memset(q,0,sizeof *q);
        q->tile.kind=ST_MARSH;
        q->tile.id=NONE;
        q->office=q->earns=q->loses=NONE;
        return;
    }
    quote(cell,q);
}

uint8_t street_guard(uint8_t w) MINE_BANKED
{
    if (w>=WARDS || !R.city_data[w] || !in_business(w)) return 0;
    uint8_t strength=R.city_data[w]>=2u;
    uint8_t project=concession(w);
    if (project==ST_HOSPICE) ++strength;
    else if (project==ST_PATROL) strength+=2u;
    return strength;
}

void street_shift(void) MINE_BANKED
{
    for (uint8_t w=0;w<WARDS;++w) {
        if (!R.city_data[w] || !in_business(w)) continue;
        Holding *h=R.site+DISTRICT+w;
        /* Only the standing order records its output in h->units.
         * A double mould is one run of the press for the printer. */
#ifdef MINE_TRIAL
        uint8_t upkeep;
        uint8_t paid=rent(R.city_data[w],R.votes[w],concession(w),h->units,&upkeep);
        /* The ward pays from this shift's earnings, before the mail is sealed. */
        h->cost+=upkeep;
        h->spent=campaign_total(h->spent,upkeep);
#else
        uint8_t paid=rent(R.city_data[w],R.votes[w],concession(w),h->units);
#endif
        h->gross+=paid;
        h->earned=campaign_total(h->earned,paid);
#ifdef MINE_TRIAL
        paid-=upkeep;
#endif
        h->remitted=campaign_total(h->remitted,paid);
    }
}

uint8_t street_order(uint8_t code,uint8_t cell) MINE_BANKED
{
    if (R.where!=CITY || cell>=STREET_CELLS || (code!=ACT_BLOCK && code!=ACT_IMPROVE)) return BAD_SITE;
    StreetQuote q;
    quote(cell,&q);
    uint8_t w=q.tile.ward;
    Holding *h=R.site+DISTRICT+w;
    if (!q.cost) return BAD_SITE;
    if (!h->owned) return NEED_TITLES;
    if (!in_business(w)) return CLOSED;
    if (code==ACT_BLOCK) {
        if (q.tile.held) return ALREADY;
        if (!q.sides) return BAD_SITE;
        if (!campaign_enough(q.cost)) return SHORT_CASH;
        sign(R.blocks,cell);
        ++R.city_data[w];
        if (q.support) {
            ++R.votes[w];
            campaign_record(EV_VOTE,w,R.votes[w]);
        }
        R.act_cost=q.cost;
    } else {
        if (!q.tile.held) return NEED_TITLES;
        if (q.tile.active) return ALREADY;
        if (!R.inventory[q.good]) return NEED_GOODS;
        if (!campaign_enough(ST_SERVICE_COST)) return SHORT_CASH;
        --R.inventory[q.good];
        R.city_data[4u+w]=cell+1u;
        R.act_cost=ST_SERVICE_COST;
        R.act_good=q.good;
    }
    campaign_pay(R.act_cost);
    h->spent=campaign_total(h->spent,R.act_cost);
    h->known.stock=h->spent;
    if (code==ACT_BLOCK) return campaign_next();
    return OKAY;
}

static uint8_t parcel(const StreetTile *t)
{
    return t->id==NONE && t->kind!=ST_CANAL && t->kind!=ST_MARSH;
}

/* Work backwards from the goal. Every purchase must lie in its ward,
 * but the first can touch any House side, just as in sides(). A breadth
 * first search stops at the nearest such edge. Mark even the obstacles
 * so each cell is surveyed at most once. No shift, quote or deed here. */
void street_approach(uint8_t goal,StreetRoute *route) MINE_BANKED
{
    StreetTile t;
    route->count=0;
    route->from=NONE;
    if (R.where!=CITY || goal>=STREET_CELLS) return;
    tile(goal,&t);
    uint8_t w=t.ward;
    if (t.held || !parcel(&t) || !in_business(w)) return;
    uint8_t queue[ST_ROUTE_MAX],parent[ST_ROUTE_MAX],seen[18]={0};
    uint8_t tail=1;
    queue[0]=goal;
    parent[0]=NONE;
    sign(seen,goal);
    for (uint8_t head=0;head<tail;++head) {
        uint8_t cell=queue[head],x=cell%13u;
        for (uint8_t d=0;d<4u;++d) {
            uint8_t next=cell+steps[d];
            if (next>=STREET_CELLS || (d==1u && x==12u) || (d==3u && !x) ||
                ink(seen,next)) continue;
            sign(seen,next);
            tile(next,&t);
            if (t.held) {
                route->from=next;
                for (uint8_t i=head;i!=NONE;i=parent[i])
                    route->lots[route->count++]=queue[i];
                return;
            }
            if (t.ward!=w || !parcel(&t)) continue;
            if (tail==ST_ROUTE_MAX) return;
            queue[tail]=next;
            parent[tail++]=head;
        }
    }
}

/* Check each concession and district count against the signed deeds.
 * Flood the active deeds from their four leases without a 143-element
 * queue. The common case has no outlying deeds. */
uint8_t street_sane(void) MINE_BANKED
{
    if (R.blocks[17]&128u) return 0;
    uint8_t any=0;
    for (uint8_t i=0;i<18u;++i) any|=R.blocks[i];
    if (!any) {
        for (uint8_t i=0;i<8u;++i) if (R.city_data[i]) return 0;
        return 1;
    }
    uint8_t counts[4]={0},seen[18]={0},funded=0,remaining=0;
    for (uint8_t i=0;i<4u;++i) {
        if (R.site[DISTRICT+occupant(i,0)].owned) sign(seen,works_at(i));
    }
    for (uint8_t i=0;i<18u;++i) {
        uint8_t bits=R.blocks[i],cell=i*8u;
        for (;bits;++cell,bits>>=1) {
            if (!(bits&1u)) continue;
            StreetTile t;
            tile(cell,&t);
            if (!parcel(&t) || !R.site[DISTRICT+t.ward].owned) return 0;
            ++counts[t.ward];
            if (t.active) funded|=1u<<t.ward;
            ++remaining;
        }
    }
    for (uint8_t w=0;w<4u;++w) {
        if (counts[w]!=R.city_data[w]) return 0;
        if (R.city_data[4u+w] && !(funded&(1u<<w))) return 0;
    }
    while (remaining) {
        uint8_t before=remaining;
        for (uint8_t i=0;i<18u;++i) {
            uint8_t bits=R.blocks[i]&(uint8_t)~seen[i],cell=i*8u;
            for (;bits;++cell,bits>>=1) {
                if ((bits&1u) && touches(seen,cell)) {
                    sign(seen,cell);
                    --remaining;
                }
            }
        }
        if (before==remaining) return 0;
    }
    return 1;
}

/* The clerk circles a first free frontage on the plan. Prefer an
 * uncontested deed beside the workshop, then try the rest of the estate. */
uint8_t street_next(uint8_t w) MINE_BANKED
{
    static const int8_t directions[]={1,13,-1,-13};
    if (w>=WARDS) return NONE;
    uint8_t origin=locate(w),fallback=NONE;
    for (uint8_t i=0;i<=STREET_CELLS;++i) {
        if (i && !ink(R.blocks,i-1u)) continue;
        uint8_t cell=i ? i-1u : origin;
        for (uint8_t d=0;d<4u;++d) {
            uint8_t next=cell+directions[d];
            if (next>=STREET_CELLS || ink(R.blocks,next) ||
                (d==0u && cell%13u==12u) || (d==2u && !(cell%13u))) continue;
            StreetTile t;
            tile(next,&t);
            if (t.ward!=w || !parcel(&t)) continue;
            if (!t.contested) return next;
            fallback=next;
        }
    }
    return fallback;
}
