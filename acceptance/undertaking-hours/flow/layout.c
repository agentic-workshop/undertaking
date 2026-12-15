/* Host proof of the production card builder, controller and LCD compositor. */
#include <assert.h>
#include <stdio.h>
#include "album.h"
#include "controls.h"
#include "reach.h"
#include "rail.h"
#include "primer.h"
#include "socket.h"
#include "tutorial.h"
#include "streets.h"
#include "hours/cases.h"
#include "hours/fuel.h"
#include "hours/leaders.h"
#include "hours/market.h"
#include "hours/loyalty.h"
#include "hours/regional.h"
#include "trial.h"
#include "hours/orders.h"
#include "hours/relics.h"
#include "hours/security.h"
#include "hours/talents.h"
#include "hours/workers.h"

/* Call the actual compositor with the native 20-tile row destination.
 * The host controller omits transport animations. Its header accordingly
 * hides these native-only declarations. */
#include "transfer.h"
#undef passage_start
void passage_picture(uint8_t type);
void passage_end(void);
#include "display.c"
#include "codex_pages.h"

typedef struct {
    uint8_t id, leaf, pages, choices, links[12];
} CodexAuditLeaf;
#include "codex_audit.h"
#include "flow_page_names.h"

HouseVideo house_video;
Reading reading;
void ui_init(void) {}
void page_beep(uint8_t n) {(void)n;}
void page_music(void) {}
void hal_vsync(void) {}
uint8_t hal_pad(void) {return 0;}
void hal_hold_sprites(void) {}
void hal_hide_sprite(uint8_t i) {(void)i;}
void hal_sprite(uint8_t i,uint8_t x,uint8_t y,uint8_t t,uint8_t a)
    {(void)i;(void)x;(void)y;(void)t;(void)a;}
void hal_view(uint8_t a,uint8_t b,uint8_t c) {(void)a;(void)b;(void)c;}
void hal_show_objects(uint8_t n) {(void)n;}
void hal_bg_palettes(uint8_t n,const uint16_t *p) {(void)n;(void)p;}
void hal_obj_palette(uint8_t n,const uint16_t *p) {(void)n;(void)p;}
void hal_extra_obj(uint8_t n,uint8_t c,const uint8_t *p) {(void)n;(void)c;(void)p;}
void hal_window_row(uint8_t x,uint8_t y,uint8_t n,const uint8_t *p,const uint8_t *a)
    {(void)x;(void)y;(void)n;(void)p;(void)a;}
void hal_zoom_bg_pattern(uint8_t b,uint8_t t,uint8_t n,const uint8_t *p)
    {(void)b;(void)t;(void)n;(void)p;}
void atlas_draw(uint8_t n) {(void)n;}
void atlas_point(void) {}
void cityscape_draw(uint8_t n) {(void)n;}
void cityscape_point(void) {}
void works_load(uint8_t n) {(void)n;}
void works_mark(uint8_t a,uint8_t b,uint8_t c,uint8_t d) {(void)a;(void)b;(void)c;(void)d;}
void hours_portrait(uint8_t n) {(void)n;}
void codex_engrave(uint8_t n) {(void)n;}
void codex_load(uint8_t n) {(void)n;}
void codex_point(uint8_t a,uint8_t b) {(void)a;(void)b;}
void codex_list(const uint8_t *p,uint8_t a,uint8_t b) {(void)p;(void)a;(void)b;}
void paint_scene(uint8_t n) {(void)n;}
void load_director(void) {}
void load_broker(void) {}
void load_master(void) {}
void load_veil(void) {}
void load_rider(void) {}
void passage_picture(uint8_t n) {(void)n;}
void passage_end(void) {}

static unsigned cards, rows, failures, unique_failures;
static unsigned quote_returns, help_returns, lot_receipts, lot_refusals, tab_moves, chunk_moves;
static unsigned last_bell_signatures;
static uint8_t failed[PG_TOTAL][18];
static unsigned dropped[PG_TOTAL];
static unsigned widest[PG_TOTAL];
static uint8_t wide_at[PG_TOTAL][4];
static char wide_line[PG_TOTAL][40];

enum { BAD_BUILD=1, BAD_CHOICES=2, BAD_ART=4, BAD_TABS=8, BAD_TRACK=16,
       BAD_WIDTH=32, BAD_INK=64, BAD_CONTROL=128 };

static const char *plain(const char *s)
{
    static char line[40];
    uint8_t n=0;
    while (*s) {
        uint8_t c=(uint8_t)*s++;
        if (c>=32u && c<=124u) line[n++]=(char)c;
    }
    line[n]=0;
    return line;
}

static void bad(uint8_t kind,uint8_t y,const char *message)
{
    ++failures;
    if (failed[U.page][y]&kind) return;
    failed[U.page][y]|=kind;
    ++unique_failures;
    fprintf(stderr,"%s %s ref=%u tab=%u leaf=%u code=%u arg=%u row=%u: %s\n",
            message,page_names[U.page],U.ref,U.tab,U.leaf,U.code,U.arg,y,plain(U.line[y]));
}

static unsigned pixel(unsigned x,unsigned y)
{
    unsigned offset=(x&~7u)*2u+y*2u, mask=128u>>(x&7u);
    return ((v.line[offset]&mask)!=0u)+2u*((v.line[offset+1u]&mask)!=0u);
}

static unsigned caption_extent(uint8_t y)
{
    char temp[sizeof U.line[0]];
    strcpy(temp,U.line[y]);
    char *s=temp;
    unsigned edge=0;
    while (*s) {
        unsigned x=(uint8_t)*s++;
        char *next=strchr(s,1);
        if (next) *next=0;
        if (!*s || x<edge) bad(BAD_WIDTH,y,"Codex captions overlap");
        edge=x+measure(s);
        if (!next) break;
        s=next+1;
    }
    return edge;
}

static void inspect(void)
{
    ++cards;
    if (U.invalid) bad(BAD_BUILD,U.invalid<=18u ? U.invalid-1u : 0u,"Builder rejected row");
    if (U.start>=17u || (!!U.art!=!!U.start))
        bad(BAD_ART,0,"Invalid art height");
    if (!U.tabs || U.tab>=U.tabs || !U.leaves || U.leaf>=U.leaves || U.chunks!=U.leaves)
        bad(BAD_TABS,0,"Invalid tab or chunk count");
    if (U.tabs>1u) {
        const char *s=U.line[U.start],*open=strchr(s,'['),*close=strchr(s,']');
        if (U.style[U.start]!=TAB_ROW || !open || !close || open+1>=close ||
            strchr(open+1,'[') || strchr(close+1,']'))
            bad(BAD_TABS,U.start,"Missing or ambiguous selected tab");
    }
    if (U.bar!=(U.page!=PG_CODEX && U.leaves>1u) || (U.bar && (U.first_row!=8u*(U.start+1u) ||
        U.scroll<U.first_row || U.scroll>=U.marker || U.marker>TRACK_BOTTOM ||
        (!U.leaf && U.scroll!=U.first_row) ||
        (U.leaf+1u==U.leaves && U.marker!=TRACK_BOTTOM))))
        bad(BAD_TRACK,0,"Invalid scrollbar bounds");
    if (!U.line[17][0] || U.style[17]!=2u)
        bad(BAD_CONTROL,17,"Missing footer");
    if (U.tabs>1u && !strstr(U.line[17],"L/R") && !(U.page==PG_LINK && !U.tab))
        bad(BAD_CONTROL,17,"Tabs absent from footer");
    if (U.bar && !strstr(U.line[17],"U/D") && !strstr(U.line[17],"Up/Dn"))
        bad(BAD_CONTROL,17,"Vertical reading absent from footer");
    if (!U.choices && !map_page(U.page) && U.page!=PG_RECIPES &&
        (strstr(U.line[17],"A Choose") || strstr(U.line[17],"A Pick")))
        bad(BAD_CONTROL,17,"Footer advertises an absent choice");
    if (U.choices>sizeof U.row || (U.choices && U.cursor>=U.choices)) {
        bad(BAD_CHOICES,0,"Choice array or focus out of bounds");
        return;
    }
    for (uint8_t y=0;y<U.start && y<17u;++y)
        if (U.line[y][0]) bad(BAD_ART,y,"Artwork covers a built row");
    for (unsigned i=0;i<U.choices;++i) {
        uint8_t y=U.row[i];
        uint8_t codex_list_row=y<17u && U.page==PG_CODEX && U.style[y]==5u;
        if (y>=17u || y<U.start || (U.tabs>1u && y==U.start) ||
            (U.style[y]!=4u && !codex_list_row) || !U.line[y][0] ||
            (i && y<=U.row[i-1u]))
            bad(BAD_CHOICES,0,"Choice not visible and ordered");
    }
    for (uint8_t y=U.start;y<18u;++y) {
        uint8_t track=U.bar && y<17u && y*8u+7u>=U.first_row;
        unsigned end=track ? 151u : 159u;
        unsigned x=U.style[y]==4u ? 14u : U.style[y]==5u ? 25u :
                   U.style[y]==3u || U.style[y]==TAB_ROW || y==17u ? 0u : 5u;
        unsigned width=U.style[y]==CAPTION_ROW ? caption_extent(y) : measure(U.line[y])+x;
        if (U.line[y][0]) {
            ++rows;
            if (width>widest[U.page]) {
                widest[U.page]=width;
                wide_at[U.page][0]=U.ref;
                wide_at[U.page][1]=U.tab;
                wide_at[U.page][2]=U.leaf;
                wide_at[U.page][3]=y;
                strcpy(wide_line[U.page],U.style[y]==CAPTION_ROW ? "[Positioned captions]" : U.line[y]);
            }
            if (width>end) {
                if (U.style[y]==CAPTION_ROW || measure_run(U.line[y],0u)+x>end)
                    bad(BAD_WIDTH,y,"Text exceeds LCD allowance");
                else ++dropped[U.page];
            }
        }
        v.invalid=U.invalid=0;
        print_line(y,0u,y+1u==selection());
        if (v.invalid || U.invalid)
            bad(BAD_INK,y,"Native compositor rejected row");
        if (track) {
            for (unsigned r=0;r<8u;++r) {
                unsigned pos=y*8u+r;
                if (pos<U.first_row || pos>=TRACK_BOTTOM) continue;
                unsigned expected=pos>=U.scroll && pos<U.marker ? PAPER : ETCH;
                if (pixel(TRACK_X,r)!=expected || pixel(153u,r) || pixel(154u,r))
                    bad(BAD_TRACK,y,"Text or art overlaps scrollbar gutter");
            }
        }
    }
}

static void press(uint8_t key)
{
    U.invalid=0;
    page_key(key);
    page_build();
}

static void visit_options(void)
{
    if (map_page(U.page) || U.page==PG_RECIPES || U.page==PG_CONFIRM ||
        U.page==PG_BAD || U.page==PG_NEWS) return;
    for (uint8_t i=0;i<U.choices;++i) {
        uint8_t op=U.opcode[i],arg=U.param[i];
        if (op!=PG_MANUAL && op<OP_REVIEW) continue;
        U.cursor=i;
        Album source=U;
        Realm before=R;
        press(UI_A);
        if (op==PG_MANUAL) {
            assert(U.page==PG_MANUAL && U.ref==arg && U.line[1][0]);
            ++help_returns;
        } else {
            assert(U.page==PG_CONFIRM && U.code==op-OP_REVIEW && U.arg==arg);
            inspect();
            press(UI_A|UI_RIGHT);
            assert(U.page==PG_CONFIRM);
            ++quote_returns;
        }
        assert(!memcmp(&before,&R,sizeof R));
        press(op==PG_MANUAL ? UI_B : UI_A|UI_B);
        assert(U.page==source.page && U.ref==source.ref && U.tab==source.tab &&
               U.leaf==source.leaf && U.cursor==i && U.opcode[i]==op && U.param[i]==arg);
        assert(!memcmp(&before,&R,sizeof R));
        U=source;
    }
}

static void open_card(uint8_t page,uint8_t ref)
{
    U.page=page;
    U.ref=ref;
    U.tab=U.leaf=U.cursor=U.invalid=0;
}

static void card(uint8_t page,uint8_t ref)
{
    open_card(page,ref);
    page_build();
    uint8_t tabs=U.tabs;
    for (uint8_t t=0;t<tabs;++t) {
        U.tab=t;
        U.leaf=U.invalid=0;
        page_build();
        uint8_t leaves=U.leaves;
        for (uint8_t l=0;l<leaves;++l) {
            if (l) {
                U.leaf=l;
                page_build();
            }
            inspect();
            visit_options();
        }
    }
}

static void at(uint8_t where)
{
    R.where=where;
    R.home=R.focus=R.posts[where];
}

static void opening(uint16_t seed)
{
    memset(&U,0,sizeof U);
    memset(&house,0,sizeof house);
    sim_init(seed);
    campaign_start(seed);
    campaign_ready();
    house.condition=WORKING;
    R.looking=0;
    U.anchor=NONE;
}

static void established(uint8_t group)
{
    R.cash=R.turn=R.receipts=R.expenses=R.extracted=R.crafted=R.borrowed=65535u;
    mine_sim.cash=mine_sim.sold=65535u;
    mine_sim.debt=group==1u ? 0u : 255u;
    house.balance=255u;
    house.loan=group;
    R.crisis=group!=1u;
    R.clock=group==2u ? 1u : 33u;
    R.pact=group>=2u;
    R.patron=(R.sleeper+1u)%SPIRITS;
    R.agitation=group==3u ? 255u : 96u;
    R.strength=12u;
    R.debt=250u;
    R.creditor=group;
    R.deadline=42u;
    R.heat=18u;
    R.leverage=99u;
    R.hearing=group==3u ? 0u : group==2u ? 1u : 6u;
    R.fine=143u;
    R.act_cost=99u;
    R.act_value=99u;
    R.act_good=SEAL;
    R.research=2u;
    R.victory=group>=2u;
    HRS.quarter=group;
    memset(R.inventory,99,sizeof R.inventory);
    memset(R.supply,99,sizeof R.supply);
    memset(HRS.science,group==1u ? 1u : group==2u ? 4u : HOURS_LEVELS,sizeof HRS.science);
    memset(HRS.standing,group==1u ? 0u : group==2u ? 74u : 100u,sizeof HRS.standing);
    memset(R.tutor,255,sizeof R.tutor);
    for (uint8_t n=0;n<STAFF;++n) {
        HoursLeader *leader=&HRS.leader[n];
        leader->identity=(group-1u)*STAFF+n;
        leader->xp=group==1u ? 4u : 255u;
        leader->rank=group;
        leader->talent=4u+n%4u;
        leader->loyalty=group==1u ? 0u : 100u;
        leader->corruption=group==2u ? 100u : 0u;
        HRS.hired[leader->identity>>3]|=1u<<(leader->identity&7u);
        R.officer[n].hired=1;
        R.officer[n].dead=group==1u && n>=8u ? DEAD : ALIVE;
        R.officer[n].trade=hours_candidate_vocation(leader->identity);
    }
    R.regent=12u;
    for (uint8_t n=0;n<HOURS_POSTS;++n) HRS.office[n]=n+1u;
    for (uint8_t id=0;id<TITLES;++id) {
        Holding *h=&R.site[id];
        h->owned=1u;
        h->officer=id+1u;
        h->fault=group==1u ? CLEAR : group==2u ? STRIKE : RUIN;
        h->rank=group;
        h->patrol=group==2u ? 2u : 0u;
        h->strength=group==1u ? 0u : 7u;
        h->autonomous=group==3u;
        h->timer=3u;
        h->due=5u;
        h->earned=h->spent=65535u;
        h->gross=h->cost=255u;
        h->known.till=h->known.stock=h->known.tick=h->known.note=65535u;
        h->known.fault=h->fault;
        h->known.officer=h->officer;
        h->known.strength=h->strength;
        h->known.units=group==1u ? 0u : 8u;
        h->known.gross=65535u;
        h->known.cost=group==3u ? 65535u : 0u;
        h->known.cargo=group==1u ? 0u : 8u;
        if (id<PITS) {
            R.name[id]=(group*3u+id)%12u;
            R.mineral[id]=id;
            h->product=id;
            HRS.crew[id].hands=HOURS_CREW_SLOTS;
            HRS.crew[id].bunker=group==2u ? 0u : HH_BUNKER_MAX;
            HRS.crew[id].rule=group;
            HRS.plan[id].officer=h->officer;
            HRS.plan[id].mode=HP_FUEL;
            HRS.plan[id].budget=99u;
            HRS.plan[id].spent=group==3u ? 99u : 0u;
            HRS.plan[id].work=HOURS_PLAN_REPAIR;
            HRS.plan[id].result=group==2u ? HPO_DEBT : HPO_RESERVE;
        } else if (id>=DISTRICT) {
            uint8_t ward=id-DISTRICT;
            h->product=GLASS+ward;
            R.votes[ward]=group==1u ? 0u : 5u;
            R.claim[ward]=41u;
            R.maturity[ward]=4u;
        }
    }
    for (uint8_t n=0;n<LOG_SIZE;++n)
        campaign_record(EV_KILLED,n%TITLES,n|HOURS_ARCHIVED_NAME);
}

static void endings(void)
{
    const uint8_t sleeper=R.sleeper,patron=R.patron;
    for (uint8_t old=0;old<SPIRITS;++old) {
        R.sleeper=old;
        R.patron=(old+1u)%SPIRITS;
        card(PG_WOKE,0);
        for (R.route=1;R.route<=3u;++R.route)
            for (R.round=0;R.round<3u;++R.round) card(PG_CLASH,0);
        R.route=R.round=0;
        for (R.ending=SEALED;R.ending<=DEVOURED;++R.ending) {
            card(PG_END,0);
            card(PG_SCORE,0);
            card(PG_SCORE,1);
        }
    }
    R.ending=0;
    R.sleeper=sleeper;
    R.patron=patron;
}

static void articles(uint8_t page,uint8_t first,uint8_t count)
{
    for (unsigned n=first;n<(unsigned)first+count;++n) card(page,(uint8_t)n);
}

static void connect_network(void)
{
    /* Exercise every service class with a terminus chain and a circuit. */
    static const uint8_t links[][2]={
        {CITY,RELAY},{RELAY,DEPOT_YARD},{DEPOT_YARD,2},{2,1},{1,0},{0,DEPOT_YARD},
        {CITY,8},{8,9},{9,13},{13,19}
    };
    at(CITY);
    R.cash=65535u;
    for (size_t i=0;i<sizeof links/sizeof *links;++i) {
        uint8_t pair=rail_pair(links[i][0],links[i][1]);
        assert(campaign_act(ACT_CONNECT,pair)==OKAY);
    }
    assert(rail_service(CITY,RELAY)==1u && rail_service(CITY,DEPOT_YARD)==2u &&
           rail_service(CITY,19)==3u);
}

static void landmarks(void)
{
    for (uint8_t n=0;n<ATLAS_SIZE;++n) {
        R.focus=n;
        card(PG_WORLD,0);
        card(PG_RIDE,n);
    }
    for (uint8_t n=0;n<STATIONS;++n) {
        U.anchor=n;
        for (uint8_t to=0;to<STATIONS;++to) {
            R.focus=reach_hex(to);
            card(PG_WORLD,0);
        }
        U.anchor=NONE;
        card(PG_LINES,n);
    }
    for (uint8_t n=0;n<RAIL_PAIRS;++n) {
        card(PG_LINK,n);
        U.depth=1;
        U.back[0].page=PG_LINK;
        U.back[0].ref=n;
        card(PG_TRACE,rail_linked(rail_from(n),rail_to(n)) ? NONE : n);
        U.depth=0;
        U.anchor=NONE;
    }
    for (uint8_t n=PLACES;n<STATIONS;++n) {
        R.home=reach_hex(n);
        R.where=NONE;
        card(PG_RANGE,0);
        card(PG_SERVICE,n);
    }
    for (uint8_t n=0;n<HEXES;++n) {
        if (campaign_at(n)!=NONE) continue;
        R.where=NONE;
        R.home=R.focus=n;
        card(PG_WILD,n);
    }
    R.where=NONE;
    for (uint8_t n=HEXES;n<ATLAS_SIZE;++n) {
        if (reach_node(n)!=NONE) continue;
        R.home=R.focus=n;
        card(PG_RANGE,n);
    }
    at(CITY);
    for (uint8_t n=0;n<TOWN_SIZE;++n) {
        U.city=n;
        card(PG_TOWN,0);
        card(PG_APPROACH,n);
        card(PG_BLOCK,n);
    }
    articles(PG_WAYBILL,0,(STATIONS-PLACES)*WARDS);
    uint8_t prior_cost=R.act_cost;
    for (uint8_t n=PLACES;n<STATIONS;++n) {
        R.act_cost=n;
        articles(PG_FREIGHT,0,2u*WARDS);
    }
    R.act_cost=prior_cost;
}

static void holdings(void)
{
    for (uint8_t n=0;n<DISTRICT;++n) {
        at(n);
        if (n<PITS) {
            R.active=n;
            card(PG_MINE,n);
            card(PG_WORKS,n);
            card(PG_SHIFT,0);
        }
        card(PG_LAND,n);
    }
    R.active=HOME_PIT;
    at(CITY);
    static const uint8_t pages[]={PG_REPORT,PG_UPKEEP,PG_RISK,PG_SECURITY};
    for (unsigned i=0;i<sizeof pages;++i) articles(pages[i],0,TITLES);
    static const uint8_t wards_pages[]={PG_WARD,PG_MILL,PG_NOTEBOOK,PG_PRECINCT,PG_SOCKET};
    for (unsigned i=0;i<sizeof wards_pages;++i) articles(wards_pages[i],0,WARDS);
    static const uint8_t pits_pages[]={PG_CREWS,PG_PLANS,PG_ORDERS,PG_SUPPLY};
    for (unsigned i=0;i<sizeof pits_pages;++i) articles(pits_pages[i],0,PITS);
    articles(PG_SHEET,SHEET_SITE,TITLES);
    articles(PG_SHEET,SHEET_WARD,WARDS);
    articles(PG_SHEET,SHEET_CREW,PITS);
}

static void people_and_studies(uint8_t group)
{
    at(CITY);
    for (uint8_t n=0;n<STAFF;++n) {
        static const uint8_t pages[]={PG_OFFICER,PG_WATCH,PG_OFFICE,PG_TRAINING,PG_HOURS_DISPATCH};
        for (unsigned i=0;i<sizeof pages;++i) card(pages[i],n);
        card(PG_SHEET,SHEET_PERSON+n);
    }
    articles(PG_POST,0,TITLES+1u);
    articles(PG_CANDIDATE,0,HOURS_CANDIDATES);
    articles(PG_FACTION,0,HOURS_FACTIONS);
    articles(PG_TECHNIQUE,0,HX_TOTAL);
    articles(PG_RELIC,0,HR_RELIC_COUNT);
    for (uint8_t progress=0;progress<=CASE_LAST_VERDICT;++progress) {
        memset(HRS.cases,progress,sizeof HRS.cases);
        memset(HRS.relic,progress>=CASE_CLOSED ? 255 : 0,sizeof HRS.relic);
        articles(PG_CASE,0,HOURS_CASES);
        card(PG_CASES,0);
        card(PG_TREASURY,0);
    }
    if (group) return;
    articles(PG_PRIMER,0,PR_TOTAL);
    articles(PG_MANUAL,0,HI_TERM_COUNT);
    articles(PG_MANUAL,HI_TECH_BASE,HX_TOTAL);
    articles(PG_MANUAL,HI_SKILL_BASE+1u,HS_TOTAL-1u);
    articles(PG_MANUAL,HI_GOOD_BASE,GOODS);
    articles(PG_MANUAL,HI_GEAR_BASE,HG_COUNT);
    articles(PG_MANUAL,HI_CLASS_BASE,HV_COUNT);
    articles(PG_MANUAL,HI_RELIC_BASE,HR_RELIC_COUNT);
    articles(PG_MANUAL,HI_LEASE,HI_DETAIL_END-HI_LEASE);
    card(PG_MANUAL,HI_INDEX);
}

static void books(uint8_t group)
{
    static const uint8_t pages[]={
        PG_RESUME,PG_INTRO,PG_DESK,PG_TITLES,PG_OFFICERS,PG_BAG,PG_SHIFT,PG_BOOK,
        PG_LETTERS,PG_GOAL,PG_GUIDE,PG_HELP,PG_FILE,PG_NOTE,PG_COUNCIL,PG_VOTES,PG_LAB,
        PG_MARKET,PG_FINANCE,PG_BANK,PG_CLUB,PG_LOANS,PG_PATRON,PG_RESTART,PG_DEMAND,
        PG_PATHS,PG_ORIGIN,PG_RESTORE,PG_ADDRESSES,PG_PRIVILEGE,PG_ROLL,PG_TENDERS,
        PG_CABINET,PG_CANDIDATES,PG_FACTIONS,PG_SCIENCE
    };
    for (unsigned i=0;i<sizeof pages;++i) card(pages[i],0);
    for (uint8_t n=ST_EXCHANGE;n<=ST_CLUB;++n) card(PG_PRIVILEGE,n);
    articles(PG_TUTOR,0,8);
    articles(PG_BAD,1,RISK);
    articles(PG_GOOD,0,GOODS);
    articles(PG_RECIPES,0,GOODS);
    articles(PG_HOURS_MARKET,0,GOODS);
    articles(PG_PORT,0,WARDS+1u);
    card(PG_SHEET,SHEET_HOUSE);
    card(PG_SHEET,SHEET_OWNER);
    at(CHAPEL);
    card(PG_CHAPEL,0);
    card(PG_OATH,0);
    at(PEAK);
    card(PG_MOUNT,0);
    if (group!=1u) endings();
    at(CITY);
}

static void read_with_dpad(uint8_t page,uint8_t ref)
{
    open_card(page,ref);
    page_build();
    uint8_t tabs=U.tabs;
    Realm before=R;
    press(UI_LEFT);
    assert(U.tab==0u && U.leaf==0u);
    for (uint8_t t=0;t<tabs;++t) {
        uint8_t leaves=U.leaves;
        for (uint8_t leaf=0;leaf<leaves;++leaf) {
            assert(U.page==page && U.tab==t && U.leaf==leaf && !U.cursor);
            uint8_t choices=U.choices;
            for (uint8_t choice=1;choice<choices;++choice) {
                press(UI_DOWN);
                assert(U.cursor==choice && U.leaf==leaf && U.tab==t);
            }
            if (leaf+1u<leaves) {
                press(UI_DOWN);
                assert(U.cursor==0u && U.leaf==leaf+1u && U.tab==t);
                press(UI_UP);
                assert(U.cursor==(choices ? choices-1u : 0u) && U.leaf==leaf && U.tab==t);
                press(UI_DOWN);
                chunk_moves+=3u;
            }
        }
        if (t+1u<tabs) {
            press(UI_RIGHT);
            assert(U.tab==t+1u && !U.leaf && !U.cursor);
            ++tab_moves;
        }
    }
    press(UI_RIGHT);
    assert(U.tab==tabs-1u);
    assert(!memcmp(&before,&R,sizeof R));
}

static void dense_crews(void)
{
    for (uint8_t pit=0;pit<PITS;++pit) {
        at(pit);
        R.active=pit;
        R.site[pit].owned=1;
        R.site[pit].fault=CLEAR;
        HRS.crew[pit].hands=HOURS_CREW_SLOTS;
        mine_sim.machine_count=HOURS_CREW_SLOTS;
        for (uint8_t n=0;n<HOURS_CREW_SLOTS;++n) {
            static const uint8_t kinds[]={B_DRILL,B_HEAVY_DRILL,B_TURRET,B_ARC};
            SimMachine *m=&mine_sim.machines[n];
            memset(m,0,sizeof *m);
            m->kind=kinds[n%4u];
            m->x=n%WORLD_W;
            m->y=WORLD_H-3u+n/WORLD_W;
            m->hp=n%2u ? 7u : 0u;
            m->max_hp=7u;
        }
        memset(HRS.crew[pit].assigned,0x55,sizeof HRS.crew[pit].assigned);
        assert(hours_crew_chunks(pit,1)==6u);
        card(PG_CREWS,pit);
        read_with_dpad(PG_CREWS,pit);
        card(PG_SHEET,SHEET_CREW+pit);
        card(PG_SUPPLY,pit);
    }
}

static void receipt(uint8_t code,uint8_t arg,uint8_t value)
{
    uint8_t previous_value=R.act_value;
    R.act_value=value;
    U.arg=arg;
    card(PG_NEWS,code);
    R.act_value=previous_value;
}

static void quote(uint8_t code,uint8_t arg)
{
    U.code=code;
    U.arg=arg;
    card(PG_CONFIRM,arg);
}

static void orders(uint8_t group)
{
    at(CITY);
    U.wake=1;
    U.mark=0;
    quote(ACT_SETTLE,0);
    quote(ACT_QUASH,0);
    quote(ACT_STAND,0);
    quote(ACT_TRADE,0);
    for (uint8_t n=1;n<=3u;++n) quote(ACT_CREDIT,n);
    for (uint8_t n=0;n<SPIRITS;++n) quote(ACT_PACT,n);
    for (uint8_t n=0;n<WARDS;++n) {
        quote(ACT_LEND,n);
        quote(ACT_MAKE,n);
        quote(ACT_AUTOMATE,n);
        quote(ACT_MERCY,n);
        quote(ACT_INVOICE,n);
        quote(ACT_SPONSOR,n);
        for (uint8_t relay=0;relay<2u;++relay) {
            HoursPortQuote q;
            hours_region_quote(n,relay,&q);
            uint8_t arg=HOURS_PORT_ARG(n,relay,q.station);
            quote(ACT_PORT,arg);
            receipt(ACT_PORT,arg,42);
        }
    }
    static const uint8_t letters[]={
        ACT_STUDY,ACT_LEND,ACT_CREDIT,ACT_SETTLE,ACT_PACT,ACT_TRADE,ACT_QUASH,ACT_CONTRACT
    };
    if (R.patron>=SPIRITS) R.patron=(R.sleeper+1u)%SPIRITS;
    for (size_t i=0;i<sizeof letters;++i) receipt(letters[i],0,99);
    for (uint8_t n=0;n<HOURS_FACTIONS;++n) {
        quote(ACT_FAVOUR,n);
        receipt(ACT_FAVOUR,n,22);
    }
    for (uint8_t n=0;n<HX_TOTAL;++n) {
        quote(ACT_RESEARCH,n);
        receipt(ACT_RESEARCH,n,HOURS_LEVELS);
    }
    for (uint8_t n=0;n<HOURS_CANDIDATES;++n) {
        quote(ACT_RECRUIT,n);
        receipt(ACT_RECRUIT,n,n%STAFF+1u);
    }
    for (uint8_t n=0;n<STAFF;++n) {
        quote(ACT_RANK,n);
        receipt(ACT_RANK,n,3);
        quote(ACT_RETIRE_STAFF,n);
        receipt(ACT_RETIRE_STAFF,n,HRS.leader[n].identity);
        for (uint8_t office=0;office<HOURS_POSTS;++office)
            receipt(ACT_OFFICE,(office<<4)|(n+1u),0);
        for (uint8_t kind=0;kind<HCT_COUNT;++kind) {
            uint8_t arg=HOURS_TRAIN_ARG(n,kind);
            quote(ACT_TRAIN,arg);
            receipt(ACT_TRAIN,arg,100);
        }
        for (uint8_t skill=HS_EMPTY;skill<HS_TOTAL;++skill) {
            quote(ACT_POLICY,HOURS_KIT_ARG(n,skill));
            receipt(ACT_POLICY,HOURS_KIT_ARG(n,skill),skill);
        }
    }
    for (uint8_t n=0;n<TITLES;++n) {
        quote(ACT_BUY,n);
        quote(ACT_GUARD,n);
        quote(ACT_UPGRADE,n);
        quote(ACT_REPAIR,n);
        receipt(ACT_GUARD,n,0);
        receipt(ACT_UPGRADE,n,0);
        receipt(ACT_ASSIGN,HOURS_ASSIGN(n,R.site[n].officer),0);
        for (uint8_t hazard=0;hazard<HZ_COUNT;++hazard) {
            quote(ACT_SECURE,HOURS_FIT_ARG(n,hazard));
            receipt(ACT_SECURE,HOURS_FIT_ARG(n,hazard),0);
        }
        for (uint8_t gear=0;gear<HG_COUNT;++gear) {
            quote(ACT_BUREAU,HOURS_FIT_ARG(n,gear));
            receipt(ACT_BUREAU,HOURS_FIT_ARG(n,gear),0);
        }
    }
    for (uint8_t cell=0;cell<TOWN_SIZE;++cell) {
        if (street_at(cell)>=sizeof R.blocks*8u) continue;
        quote(ACT_BLOCK,cell);
        quote(ACT_IMPROVE,cell);
    }
    for (uint8_t n=PLACES;n<STATIONS;++n) {
        R.where=NONE;
        R.home=reach_hex(n);
        quote(ACT_CHARTER,n);
        quote(ACT_SERVICE,n);
    }
    for (uint8_t fit=0;fit<FITTINGS;++fit) quote(ACT_FIT,fit);
    at(CHAPEL);
    quote(ACT_WARD,0);
    for (uint8_t n=0;n<PITS;++n) {
        at(n);
        quote(ACT_RELIEVE,n);
        receipt(ACT_RELIEVE,n,0);
        quote(ACT_WITHDRAW,n);
        quote(ACT_DEPOSIT,n);
        quote(ACT_RETIRE,n);
        quote(ACT_LOCAL_BUILD,n);
        for (uint8_t mode=0;mode<HP_COUNT;++mode) {
            quote(ACT_PLAN,HOURS_PLAN_ARG(n,mode));
            receipt(ACT_PLAN,HOURS_PLAN_ARG(n,mode),0);
        }
        quote(ACT_CREW,HOURS_CREW_ARG(n,HOURS_CREW_HIRE));
        quote(ACT_CREW,HOURS_CREW_ARG(n,HOURS_CREW_DISCHARGE));
        receipt(ACT_CREW,HOURS_CREW_ARG(n,HOURS_CREW_HIRE),0);
        for (uint8_t fuel=0;fuel<=HH_FUEL_HAND;++fuel) {
            quote(ACT_FUEL,HH_FUEL_ARG(n,fuel));
            receipt(ACT_FUEL,HH_FUEL_ARG(n,fuel),12);
        }
        for (uint8_t bid=0;bid<=HH_BID_MAX;++bid) {
            quote(ACT_PLEDGE,HH_BID(n,bid));
            receipt(ACT_PLEDGE,HH_BID(n,bid),0);
        }
    }
    for (uint8_t n=0;n<HOURS_CASES;++n) {
        for (uint8_t step=0;step<CASE_STEPS;++step) {
            HoursCaseRule rule;
            hours_case_rule(n,step,&rule);
            at(rule.at<PLACES ? rule.at : CITY);
            HRS.cases[n]=step>CASE_FIRST_VERDICT ? CASE_FIRST_VERDICT : step;
            quote(ACT_CASE,HOURS_CASE_ARG(n,step));
            HRS.cases[n]=step+1u;
            receipt(ACT_CASE,HOURS_CASE_ARG(n,step),1);
        }
        HoursRelicTerms relic;
        hours_relic_quote(n,&relic);
        at(relic.at<PLACES ? relic.at : HOME_PIT);
        quote(ACT_RELIC,n);
        receipt(ACT_RELIC,n,1);
    }
    if (group==3u) {
        static const uint8_t last[]={ACT_WITHDRAW,ACT_DEPOSIT,ACT_MAKE,ACT_AUTOMATE,
            ACT_LEND,ACT_FAVOUR,ACT_INVOICE,ACT_PORT,ACT_CASE,ACT_RELIC,ACT_RESEARCH};
        R.ending=DEVOURED;
        U.mark=1u;
        U.open_cash=65535u;
        U.draft=65500u;
        for (unsigned i=0;i<sizeof last;++i) receipt(last[i],0,99);
        U.mark=R.ending=0;
    }
}

static void trade_lots(void)
{
    enum { SIGNED=128 };
    uint8_t refusal_modes[]={NO_STOCK, NEED_GOODS, SHORT_CASH, FULL, BAD_SITE};
    for (uint8_t ware=0;ware<GOODS;++ware) {
        for (uint8_t sell=0;sell<2u;++sell) {
            opening(0x51a7u);
            at(CITY);
            R.turn=65535u;
            R.cash=sell ? 40000u : 65535u;
            R.heat=18u;
            R.price[ware]=255u;
            R.inventory[ware]=sell ? 99u : 0u;
            R.supply[ware]=sell ? 0u : 99u;
            Realm before=R;
            for (uint8_t n=1;n<=99u;++n) {
                R=before;
                U.mark=U.has_bill=0;
                open_card(PG_GOOD,ware);
                U.cursor=sell;
                page_build();
                press(UI_A);
                assert(U.mark==1u && !U.choices);
                press(UI_LEFT);
                assert(U.mark==99u);
                press(UI_RIGHT);
                assert(U.mark==1u);
                press(UI_UP);
                assert(U.mark==11u);
                press(UI_DOWN);
                assert(U.mark==1u);
                U.mark=n;
                page_build();
                inspect();
                assert(!U.choices && strstr(U.line[17],"Sign") && strstr(U.line[17],"Cancel"));
                char prices[40],pay[40],held[40],cash[40];
                strcpy(prices,U.line[6]); strcpy(pay,U.line[10]);
                strcpy(held,U.line[11]); strcpy(cash,U.line[12]);
                press(UI_SELECT);
                press(UI_START);
                press(UI_RIGHT|UI_A);
                assert(U.mark==n && !memcmp(&before,&R,sizeof R));
                if (n==99u) {
                    press(UI_A|UI_B);
                    assert(!U.mark && U.cursor==sell && !memcmp(&before,&R,sizeof R));
                    press(UI_A);
                    press(UI_LEFT);
                }
                press(UI_A);
                assert(U.mark==(SIGNED|n) && !U.choices &&
                       R.inventory[ware]==(sell ? 99u-n : n) &&
                       R.turn==before.turn && HRS.quarter==1u);
                inspect();
                assert(!strcmp(prices,U.line[6]) && !strcmp(pay,U.line[10]) &&
                       !strcmp(held,U.line[11]) && !strcmp(cash,U.line[12]));
                Realm signed_realm=R;
                press(UI_A);
                press(UI_DOWN);
                assert(U.mark==(SIGNED|n) && !memcmp(&signed_realm,&R,sizeof R));
                press(UI_B);
                assert(!U.mark && U.cursor==sell);
                ++lot_receipts;
            }
            for (size_t k=0;k<sizeof refusal_modes;++k) {
                uint8_t why=refusal_modes[k];
                if ((sell && (why==NO_STOCK || why==SHORT_CASH)) || (!sell && why==NEED_GOODS))
                    continue;
                R=before;
                switch (why) {
                case NO_STOCK: R.supply[ware]=0; break;
                case NEED_GOODS: R.inventory[ware]=0; break;
                case SHORT_CASH: R.cash=0; break;
                case FULL:
                    if (sell) R.supply[ware]=99u;
                    else R.inventory[ware]=99u;
                    break;
                case BAD_SITE: at(HOME_PIT); break;
                }
                Realm refused=R;
                open_card(PG_GOOD,ware);
                U.mark=0;
                U.cursor=sell;
                page_build();
                press(UI_A);
                assert(U.mark==SIGNED && U.result==why);
                inspect();
                press(UI_A);
                assert(U.mark==SIGNED && !memcmp(&refused,&R,sizeof R));
                press(UI_B);
                assert(!U.mark && U.cursor==sell);
                ++lot_refusals;
            }
        }
    }
}

static uint8_t find_choice(uint8_t op,uint8_t arg)
{
    for (uint8_t i=0;i<U.choices;++i)
        if (U.opcode[i]==op && U.param[i]==arg) return i;
    assert(!"Expected choice is missing");
    return 0;
}

static void last_bell(void)
{
    opening(0x51a7u);
    at(HOME_PIT);
    R.cash=65535u;
    R.turn=65534u;
    R.crisis=R.clock=1u;
    HRS.quarter=3u;
    U.wake=1;
    open_card(PG_SUPPLY,HOME_PIT);
    page_build();
    U.cursor=find_choice(OP_REVIEW+ACT_FUEL,HH_FUEL_ARG(HOME_PIT,HH_FUEL_SMALL));
    Realm before=R;
    uint8_t price=hours_fuel_price();
    press(UI_A);
    assert(U.page==PG_CONFIRM && strstr(U.line[15],"last shift"));
    assert(!memcmp(&before,&R,sizeof R));
    inspect();
    U.cursor=find_choice(OP_ACCEPT,0);
    press(UI_A);
    assert(R.ending==DEVOURED && R.turn==before.turn+1u && !HRS.quarter &&
           U.page==PG_NEWS && U.ref==ACT_FUEL && U.mark && U.open_cash==before.cash);
    assert(R.act_value==4u && R.act_cost==4u*price && R.act_good==price);
    char expected[40];
    snprintf(expected,sizeof expected,"At signature   $%u",before.cash-4u*price);
    assert(!strcmp(U.line[13],expected));
    inspect();
    Realm after=R;
    press(UI_START);
    assert(U.page==PG_NEWS);
    press(UI_B);
    assert(U.page==PG_END && !memcmp(&after,&R,sizeof R));
    inspect();
    ++last_bell_signatures;

    opening(0x51a7u);
    at(CITY);
    R.cash=40000u;
    R.turn=65534u;
    R.crisis=R.clock=1u;
    R.inventory[SEAL]=99u;
    R.supply[SEAL]=0u;
    HRS.quarter=3u;
    U.wake=1;
    open_card(PG_GOOD,SEAL);
    U.cursor=1;
    page_build();
    press(UI_A);
    press(UI_LEFT);
    assert(U.mark==99u && strstr(U.line[13],"last shift"));
    inspect();
    press(UI_A);
    assert(R.ending==DEVOURED && R.turn==65535u && !HRS.quarter &&
           U.page==PG_GOOD && U.mark==227u && U.open_cash==40000u &&
           R.inventory[SEAL]==0u);
    inspect();
    after=R;
    press(UI_A);
    assert(U.page==PG_GOOD && U.mark==227u && !memcmp(&after,&R,sizeof R));
    press(UI_B);
    assert(U.page==PG_END && !memcmp(&after,&R,sizeof R));
    inspect();
    ++last_bell_signatures;
}

static void codex_layout(void)
{
    for (size_t i=0;i<sizeof codex_audit/sizeof *codex_audit;++i) {
        const CodexAuditLeaf *leaf=codex_audit+i;
        for (uint8_t revealed=0;revealed<2u;++revealed) {
            memset(&U,0,sizeof U);
            U.page=PG_CODEX;
            U.ref=leaf->id;
            U.leaf=leaf->leaf;
            U.tabs=1;
            read_leaf(U.ref,U.leaf,revealed);
            U.chunks=U.leaves;
            assert(U.leaves==leaf->pages && U.choices==leaf->choices);
            for (uint8_t n=0;n<U.choices;++n) assert(U.param[n]==leaf->links[n]);
            inspect();
        }
    }
    printf("%zu illustrated Codex leaves, both disclosures rendered\n",
           sizeof codex_audit/sizeof *codex_audit);
}

int main(void)
{
    for (uint8_t group=0;group<4u;++group) {
        opening(0x51a7u+40503u*group);
        if (group>=2u) connect_network();
        if (group) established(group);
        at(CITY);
        books(group);
        holdings();
        people_and_studies(group);
        landmarks();
        orders(group);
    }
    opening(0x51a7u);
    established(3u);
    at(CITY);
    read_with_dpad(PG_CABINET,0);
    read_with_dpad(PG_LINES,CITY);
    read_with_dpad(PG_CANDIDATES,0);
    read_with_dpad(PG_MANUAL,HI_INDEX);
    read_with_dpad(PG_SCIENCE,0);
    read_with_dpad(PG_RISK,HOME_PIT);
    dense_crews();
    trade_lots();
    last_bell();
    codex_layout();
    printf("%u help returns, %u cancelled review tickets, %u signed lots, %u refused lots\n",
           help_returns,quote_returns,lot_receipts,lot_refusals);
    printf("%u tab moves, %u chunk moves, %u last-bell signatures\n",
           tab_moves,chunk_moves,last_bell_signatures);
    printf("%u cards, %u lines, %u failures across %u page-row categories\n",
           cards,rows,failures,unique_failures);
    for (unsigned p=1;p<PG_TOTAL;++p)
        if (widest[p]) printf("%s ref=%u tab=%u leaf=%u row=%u width=%u, dropped marks=%u | %s\n",
            page_names[p],wide_at[p][0],wide_at[p][1],wide_at[p][2],wide_at[p][3],
            widest[p],dropped[p],plain(wide_line[p]));
    return failures!=0;
}
