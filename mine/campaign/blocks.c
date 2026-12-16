/* The directory, the solicitor and the copperplate all consult the
 * same street plan. Prices quoted here are checked again on signature. */
#include "type.h"
#include "streets.h"
#ifdef MINE_HOURS
#include "menu/places.h"
#endif

static const char *const services[]={
    "Night tram","Gas lamps","Arcade","Public baths","Letterpress","Bell watch"
};
static const char *const effects[]={
    "+$1, or $3 on home pit rail",
    "+$1, or $2 at 3 blocks",
    "+$1, or $2 at 3 support",
    "+$1 and +1 vote defence",
    "+$4 per standing batch",
    "+2 vote defence"
};
static const char *const benefits[]={
    "Sell finished goods +$1",
    "Canvass costs $4 less",
    "Socket fittings cost $3 less",
    "Surety $12 per idle pit",
    "Heat -1 at shifts 4, 11, 18..."
};

static void address(uint8_t y,uint8_t cell)
{
    char letter[2];
    letter[0]='A'+cell/13u;
    letter[1]=0;
    add(y,letter);
    num(y,cell%13u+1u);
}

static void heading(uint8_t y,uint8_t cell,const StreetTile *t)
{
    static const char *const names[]={
        "Swan","Ash","Lily","Harrow","Widow","Lime","Pearl","Gilt",
        "Orchid","Bone","Crown","Veil","Moth","Sable","Vesper","Salt"
    };
    static const char *const suffix[]={
        "","Canal","Bridge","Gardens","Marsh","Terrace","Guildhall","Market",
        "Belfry","Quay","Avenue"
    };
    headline(y,"");
    address(y,cell);
    add(y,"   ");
#ifdef MINE_HOURS
    if (cell==ST_WELL_CELL) { add(y,"Saint's Well"); return; }
    if (cell==ST_CENTRAL_CELL) { add(y,"Central Station"); return; }
#endif
    if (t->id!=NONE) add(y,ward_name(t->id));
    else {
        uint8_t name=t->kind==ST_CANAL ? R.seed&15u : t->ward*4u+t->variant;
        add(y,names[name]);
        add(y," ");
        add(y,suffix[t->kind]);
    }
}

#ifdef MINE_HOURS
void street_heading(uint8_t y,uint8_t cell,const StreetTile *t) MINE_BANKED
{
    heading(y,cell,t);
}
#endif

static void town(void)
{
    static const char *const signs[]={
        "Trade & street directory","Election & city influence","Study coils & seals",
        "Money, patrons & notes","Credit, influence & theft"
    };
    StreetTile t;
    street_tile(U.city,&t);
    uint8_t w=t.ward;
    art(I_CITY,14,0);
    heading(14,U.city,&t);
#ifdef MINE_HOURS
    if (U.city==ST_WELL_CELL) gold(15,"Old God investigations");
    else if (U.city==ST_CENTRAL_CELL) gold(15,"Rail journeys and services");
    else
#endif
    if (t.id<WARDS) {
        uint8_t id=DISTRICT+w;
        row(15,wares[GLASS+w]);
        if (t.stalled && !R.site[id].fault) add(15,"   Rents halted   Support 0");
        else if (R.site[id].owned) {
            add(15,"   "); add(15,faults[R.site[id].fault]);
            add(15,"   Support "); num(15,R.votes[w]);
        } else {
            add(15,"   "); add(15,families[R.dynasty[w]]);
            add(15,"   "); money(15,campaign_price(id));
        }
    } else if (t.id!=NONE) {
        if (street_privilege(t.id)) gold(15,benefits[t.id-WARDS]);
        else row(15,signs[t.id-WARDS]);
    }
    else {
        row(15,wards[w]); add(15,"   ");
        if (t.kind==ST_MARSH) add(15,"Unbuilt");
        else if (t.kind==ST_CANAL) add(15,"No crossing");
        else if (t.stalled) add(15,"Rents halted");
        else if (t.active) add(15,"Our service");
        else if (t.held) add(15,"Our block");
        else {
            add(15,families[R.dynasty[w]]);
            if (t.contested) add(15," bid");
        }
    }
    if (U.depth && U.back[U.depth-1u].page==PG_APPROACH &&
        !street_held(U.back[U.depth-1u].ref)) {
        gold(16,U.overlay ? "Survey to   " : "Amber pins to   ");
        address(16,U.back[U.depth-1u].ref);
        add(16,"    House "); money(16,R.cash);
    } else status_line(16);
#ifdef MINE_HOURS
    footer(R.where==CITY && !U.depth ? "A Actions  B Region  A+B Lens" : "A Actions  B Back  A+B Lens");
#else
    footer(U.overlay ? "A Enter   B Back   A+B Streets" : "A Enter   B Back   A+B Plan");
#endif
}

static void locator(uint8_t y,uint8_t cell,const char *label)
{
    option(y,OP_LOCATE,cell,label);
    add(y,"    ");
    address(y,cell);
}

static void progress(uint8_t y,uint8_t id)
{
    uint8_t p=street_progress(id);
    add(y,"   ");
    if (p&ST_PRIVILEGED) add(y,"Active");
    else {
        uint8_t sides=p&ST_SIDES;
        num(y,sides>2u ? 2u : sides); add(y,"/2");
        if (p&ST_LIT) add(y," funded");
    }
}

static void privileges_link(uint8_t y)
{
    uint8_t n=0;
    for (uint8_t i=ST_EXCHANGE;i<=ST_CLUB;++i) n+=street_privilege(i);
    option(y,PG_PRIVILEGE,0,"Civic privileges   ");
    num(y,n); add(y," active");
}

static void directory(void)
{
    headline(0,"SAINT ORRA   DIRECTORY");
    status_line(1);
    gold(3,"Find a workshop");
#ifdef MINE_TRIAL
    uint8_t any_upkeep=0;
#endif
    for (uint8_t w=0;w<4u;++w) {
        uint8_t y=4u+w;
#ifdef MINE_TRIAL
        if (TRIAL_ON(T_ESTATE)) {
            uint8_t cell=street_address(w);
            option(y,OP_LOCATE,cell,wards[w]); add(y," "); address(y,cell);
        } else
#endif
        locator(y,street_address(w),wards[w]);
        if (R.site[DISTRICT+w].owned) {
#ifdef MINE_TRIAL
            add(y,TRIAL_ON(T_ESTATE) ? " " : "    ");
#else
            add(y,"    ");
#endif
            num(y,R.city_data[w]);
            add(y,R.city_data[w]==1u ? " lot" : " lots");
#ifdef MINE_TRIAL
            if (TRIAL_ON(T_ESTATE)) {
                uint8_t upkeep,rent=street_idle_rent(w,&upkeep);
                add(y,upkeep ? " Net " : " Rent ");
                money(y,rent);
                any_upkeep|=upkeep;
            }
#endif
        }
    }
#ifdef MINE_TRIAL
    if (any_upkeep) hint(8,"Net if idle. Auto batch waives fee.");
#endif
#ifdef MINE_HOURS
    privileges_link(8);
#endif
    gold(9,"Public doors     Sides held");
    for (uint8_t i=4;i<9u;++i) {
        locator(6u+i,street_address(i),ward_name(i));
        progress(6u+i,i);
    }
#ifdef MINE_HOURS
    locator(15,ST_WELL_CELL,"Saint's Well");
    locator(16,ST_CENTRAL_CELL,"Central Station");
    footer("A Locate   B Back   Sel Core");
#else
    privileges_link(15);
    hint(16,"A marks the door on the map.");
    footer("A Locate   B Back   Sel House");
#endif
}

static void privileges(void)
{
    headline(0,"CIVIC PRIVILEGES");
    row(1,"Hold two sides in open wards.");
    row(2,"Fund a service on either lot.");
    hint(3,"One service per ward.");
    for (uint8_t i=ST_EXCHANGE;i<=ST_CLUB;++i) {
        uint8_t y=4u+(i-ST_EXCHANGE)*2u;
        option(y,PG_PRIVILEGE,i,ward_name(i));
        add(y,"   "); address(y,street_address(i));
        progress(y,i);
        gold(y+1u,benefits[i-ST_EXCHANGE]);
    }
    hint(14,"A shows the four sides.");
    option(15,PG_ADDRESSES,0,"Street directory");
    option(16,OP_TOWN,0,"Town map");
}

static void frontage(uint8_t y,uint8_t cell,const char *side)
{
    StreetQuote q;
    street_quote(cell,&q);
    const StreetTile *t=&q.tile;
    uint8_t w=t->ward;
    const Holding *h=R.site+DISTRICT+w;
    if (t->kind==ST_CANAL || t->kind==ST_MARSH) {
        hint(y,"   "); add(y,side); add(y,"    ");
        address(y,cell);
    } else locator(y,cell,side);
    add(y,"    "); add(y,wards[w]);
    ++y;
    if (t->kind==ST_CANAL) hint(y,"Canal   No lot here");
    else if (t->kind==ST_MARSH) hint(y,"Marsh   Await growth");
    else if (!h->owned) hint(y,"Lease this workshop first.");
    else if (h->fault) hint(y,"Repair the workshop.");
    else if (!R.votes[w]) hint(y,"Canvass to resume rents.");
    else if (t->active) {
        gold(y,"Service   "); add(y,services[q.service]);
    } else if (t->held) gold(y,"Held   Sponsor here");
    else if (q.sides) {
        row(y,"Take   "); money(y,q.cost);
        add(y,"    "); add(y,services[q.service]);
    } else row(y,"Grow towards this lot.");
}

static void privilege(uint8_t id)
{
    uint8_t centre=street_address(id),p=street_progress(id);
    headline(0,ward_name(id)); add(0,"    "); address(0,centre);
    gold(1,benefits[id-ST_EXCHANGE]);
    row(2,"Both sides must earn rent.");
    row(3,"Fund a service on either lot.");
    if (p&ST_PRIVILEGED) gold(4,"Privilege active");
    else if ((p&ST_SIDES)>=2u) gold(4,"Fund one service.");
    else if (p&ST_SIDES) gold(4,p&ST_LIT ? "Funded   Need one more side" : "Need one side and service");
    else gold(4,"No active sides");
    frontage(5,centre-13u,"North");
    frontage(7,centre+1u,"East");
    frontage(9,centre+13u,"South");
    frontage(11,centre-1u,"West");
    hint(13,"A marks the lot on the map.");
    locator(14,centre,"Find the office");
    option(15,PG_PRIVILEGE,0,"All privileges");
    option(16,PG_ADDRESSES,0,"Street directory");
}

static void rents(uint8_t y,const StreetQuote *q)
{
#ifdef MINE_TRIAL
    gold(y,q->upkeep || q->after_upkeep ? "Idle net   " : "Ward rents   ");
#else
    gold(y,"Ward rents   ");
#endif
    money(y,q->rent); add(y," to ");
#ifdef MINE_TRIAL
    money(y,q->after);
    if (q->after_upkeep) {
        add(y,"   -"); money(y,q->after_upkeep); add(y," upkeep");
        return;
    }
    add(y," / shift");
#else
    money(y,q->after); add(y," / shift");
#endif
}

static void terms(uint8_t y,const StreetQuote *q)
{
    row(y,services[q->service]);
    add(y,"   $6 + 1 "); add(y,wares[q->good]);
    hint(y+1u,effects[q->service]);
}

static void location(uint8_t y,uint8_t w)
{
    row(y,wards[w]); add(y,"    ");
    if (R.site[DISTRICT+w].owned) {
        add(y,"Support "); num(y,R.votes[w]); add(y,"/5");
    } else add(y,families[R.dynasty[w]]);
}

/* Tell the player what would change before asking for a signature.
 * Both support milestones are one-time rewards based on area. */
static void sale_terms(uint8_t y,const StreetQuote *q)
{
    uint8_t w=q->tile.ward;
    if (q->sides>1u) row(y,"Two fronts save $3.");
    else if (q->tile.contested) {
        row(y,families[R.dynasty[w]]);
        add(y," bid   +$4 for ");
        uint8_t left=4u-(R.turn&3u);
        num(y,left); add(y,left==1u ? " shift" : " shifts");
    } else {
        row(y,"Open front   Block no. ");
        num(y,R.city_data[w]+1u);
    }
    rents(y+1u,q);
    if (q->support) {
        gold(y+2u,R.city_data[w]==1u ? "+1 support   +1 vote defence" : "+1 support at five blocks");
    } else if (R.city_data[w]==1u) gold(y+2u,"Two blocks   +1 vote defence");
    else hint(y+2u,"Zero support halts rents.");
}

static void sign_page(void)
{
    StreetQuote q;
    street_quote(U.arg,&q);
    uint8_t w=q.tile.ward;
    art(I_PAPER,5,0);
    heading(5,U.arg,&q.tile);
    status_line(6);
    if (U.code==ACT_BLOCK) {
        gold(8,"Take the block    "); money(8,q.cost);
        sale_terms(9,&q);
        if (R.crisis && R.clock<=1u) gold(12,"One shift. Orra will fall.");
        else row(12,"Allow one shift.");
        if (q.tile.contested && q.earns==NONE) hint(13,"Two fronts beat a rival bid.");
        if (R.cash<q.cost) option(14,PG_SHIFT,0,"Work for wages");
        else option(14,OP_ACCEPT,0,"Sign deed");
    } else {
        terms(8,&q);
        rents(10,&q);
        uint8_t prior=R.city_data[4u+w];
        if (prior) {
            row(11,"Ends the service at ");
            address(11,prior-1u);
        } else row(11,"One service per ward.");
        row(12,wares[q.good]);
        add(12," held    "); num(12,R.inventory[q.good]);
        if (!R.inventory[q.good]) {
            option(14,PG_GOOD,q.good,"Find "); add(14,wares[q.good]);
        } else if (R.cash<ST_SERVICE_COST) option(14,PG_SHIFT,0,"Work for wages");
        else option(14,OP_ACCEPT,0,prior ? "Transfer concession" : "Fund service");
    }
    if (q.earns!=NONE || q.loses!=NONE) {
        gold(13,"");
        if (q.loses!=NONE) {
            add(13,"Lose "); add(13,ward_name(q.loses));
        }
        if (q.earns!=NONE) {
            if (q.loses!=NONE) add(13,"   ");
            add(13,"Earn "); add(13,ward_name(q.earns));
        }
        if (q.earns==NONE || q.loses==NONE) add(13," privilege");
    }
    option(15,OP_BACK,0,"Decline");
#ifdef MINE_TRIAL
    if (q.after_upkeep) hint(16,"Auto batch waives upkeep.");
#endif
    footer("A Choose    B Cancel");
}

static void block(void)
{
    static const uint8_t picture[]={
        I_PAPER,I_DOCK,I_EXPRESS,I_CHAPEL,I_SHORE,I_EXCHANGE,I_MILL,
        I_EXCHANGE,I_CROWN,I_DOCK,I_RAIL
    };
    static const char *const murmur[]={
        "The brass plaque is warm.",
        "A bell tolls under the ice.",
        "A penny for each shadow.",
        "Even the roses have teeth.",
        "The reeds mimic the mill.",
        "Two rents. One tenant.",
        "The ink smells of copper.",
        "A price for each regret.",
        "The bell knows your step.",
        "A barge unloads in silence.",
        "Gaslights burn in daylight."
    };
    uint8_t cell=U.ref;
    StreetQuote q;
    street_quote(cell,&q);
    uint8_t w=q.tile.ward,id=DISTRICT+w,kind=q.tile.kind;
    uint8_t offer=0,ward_link=0;
    const Holding *h=&R.site[id];
    art(picture[kind],5,0);
    heading(5,cell,&q.tile);
    if (q.office==NONE || kind==ST_CANAL) hint(6,murmur[kind]);
    else {
        gold(6,ward_name(q.office));
        add(6," privilege");
        progress(6,q.office);
    }
    location(7,w);
    if (q.tile.held) add(7,"   Ours");
    if (kind==ST_CANAL) {
        gold(9,"Cross at either bridge");
        row(10,"or the covered Exchange.");
        locator(12,71,"Find Exchange");
    } else if (kind==ST_MARSH) {
        /* Several purchases or batches can open both banks in one shift. */
        uint8_t both=R.city_stage || R.chartered>=5u || R.crafted>=6u;
        gold(9,both ? "Open both banks at shift end" : "Open first bank at shift end");
        caption(10,"New leases   ",R.chartered); add(10,both ? "/5" : "/2");
        caption(11,"or goods made   ",R.crafted); add(11,both ? "/6" : "/1");
        option(12,PG_RECIPES,GLASS,"See recipe map");
    } else if (kind==ST_HALL) {
        locator(10,cell,"Mark the door");
    } else if (!h->owned) {
        gold(8,"Lease the workshop first.");
        row(9,"Grow out one block at a time.");
        hint(10,"This site offers ");
        add(10,services[q.service]);
        option(11,PG_WARD,w,"Lease terms   "); money(11,campaign_price(id));
        ward_link=1;
        locator(12,street_address(w),"Find the workshop");
    } else if (h->fault || !R.votes[w]) {
        gold(9,h->fault ? "The works are closed." : "The family holds the vote.");
        row(10,"Rents and services halted.");
        if (h->fault) option(11,PG_UPKEEP,id,"Restore service");
        else { option(11,PG_WARD,w,"Canvass at workshop"); ward_link=1; }
    } else if (q.tile.held) {
        if (q.tile.active) {
            gold(8,services[q.service]); add(8,"    Funded");
            row(9,effects[q.service]);
#ifdef MINE_TRIAL
            gold(10,q.upkeep ? "Idle net   " : "Ward rents   ");
#else
            gold(10,"Ward rents   ");
#endif
            money(10,q.rent); add(10," / shift");
            option(11,PG_REPORT,id,"See ward accounts");
        } else {
            terms(8,&q);
            gold(10,R.city_data[4u+w] ? "Replaces current service." : "One service per ward.");
            review(11,ACT_IMPROVE,cell,"Sponsor service");
        }
        uint8_t next=street_next(w);
        if (next!=NONE) locator(12,next,"Find next block");
    } else if (!q.sides) {
        gold(8,"No shared boundary.");
        row(9,"Join sides, never corners.");
        uint8_t next=street_next(w);
        if (next!=NONE) locator(10,next,"Find open front");
        option(11,PG_APPROACH,cell,"Plan approach");
        locator(12,street_address(w),"Find the workshop");
    } else {
        sale_terms(8,&q);
        review(11,ACT_BLOCK,cell,"Take block    "); money(11,q.cost);
        /* Preview the optional concession before the player buys the lot. */
        terms(12,&q);
#ifdef MINE_TRIAL
        if (q.after_upkeep) hint(13,"Auto batch waives upkeep.");
#endif
        offer=1;
    }
    if (offer) option(14,PG_PRECINCT,w,"Neighbourhood");
    else {
        option(13,PG_PRECINCT,w,"Neighbourhood");
        /* The quoted lease or canvass row already opens this ward. */
        if (!ward_link) { option(14,PG_WARD,w,"Visit "); add(14,wards[w]); }
    }
    option(15,PG_ADDRESSES,0,"Street directory");
    if (q.office!=NONE && kind!=ST_CANAL) option(16,PG_PRIVILEGE,q.office,"See all four sides");
    else option(16,PG_SHIFT,0,"Run the works");
    footer("A Pick    B Back    Sel House");
}

static void precinct(void)
{
    uint8_t w=U.ref,id=DISTRICT+w;
    const Holding *h=&R.site[id];
    uint8_t stalled=h->owned && (h->fault || !R.votes[w]);
    headline(0,wards[w]); add(0,"    "); address(0,street_address(w));
    status_line(1);
    hint(2,"Win a vote at 3 support.");
    row(3,"Rival   "); add(3,families[R.dynasty[w]]);
    add(3,"    Support "); num(3,R.votes[w]); add(3,"/5");
    gold(4,"Blocks "); num(4,R.city_data[w]);
#ifdef MINE_TRIAL
    uint8_t upkeep,rent=street_idle_rent(w,&upkeep);
    add(4,upkeep ? "   Idle net " : "   Rent "); money(4,rent); add(4," / shift");
#else
    add(4,"   Rent "); money(4,street_rent(w)); add(4," / shift");
#endif
    if (stalled) {
        row(5,h->fault ? "Repair to restart rents." : "Canvass to restart rents.");
    }
#ifdef MINE_TRIAL
    else if (upkeep) {
        row(5,"Upkeep "); money(5,upkeep); add(5," without an auto batch.");
    }
#endif
    else row(5,"$1 per two lots, rounded up.");
    hint(6,"Base cap   twice support");
    caption(7,"Extra vote defence    ",street_guard(w));
    hint(8,"Lots 2 and 5 win +1 support.");
    uint8_t prior=R.city_data[4u+w];
    if (prior) {
        StreetQuote q;
        street_quote(prior-1u,&q);
        gold(9,services[q.service]);
        add(9,"    "); address(9,prior-1u);
        row(10,q.tile.stalled ? "Suspended with the rents." : effects[q.service]);
    } else {
        gold(9,"No service");
        if (!stalled) row(10,"Sponsor one on a held block.");
    }
    if (h->owned) {
        if (h->fault) option(11,PG_UPKEEP,id,"Restore service");
        else if (!R.votes[w]) option(11,PG_WARD,w,"Canvass at workshop");
        else {
            uint8_t next=street_next(w);
            if (next!=NONE) locator(11,next,"Find next block");
        }
        if (prior) locator(12,prior-1u,"Find service");
    } else hint(11,"Start beside your workshop.");
    if (!stalled || h->fault) option(13,PG_WARD,w,h->owned ? "Visit workshop" : "Lease the workshop");
    locator(14,street_address(w),"Find workshop");
    option(15,PG_COUNCIL,0,"Go to Council");
    privileges_link(16);
}

void page_blocks(void) MINE_BANKED
{
    switch (U.page) {
    case PG_TOWN: town(); break;
    case PG_BLOCK: block(); break;
    case PG_PRECINCT: precinct(); break;
    case PG_ADDRESSES: directory(); break;
    case PG_PRIVILEGE:
        if (U.ref>=ST_EXCHANGE && U.ref<=ST_CLUB) privilege(U.ref);
        else privileges();
        break;
    case PG_CONFIRM: sign_page(); break;
    }
}
