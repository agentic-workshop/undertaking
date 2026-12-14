/* A host proof for the small face. Exercise the same line constructors
 * as the SM83 and their actual pixel advances with long names and prices. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "socket.h"
#include "reach.h"
#include "rail.h"
#include "primer.h"
#include "face.h"

static unsigned rows, cards, errors, widest;
void ui_init(void) {}
void page_beep(uint8_t n) {(void)n;}
void page_motion(void) {}
void page_point(void) {}
void page_render(uint8_t n) {(void)n;}
void hal_vsync(void) {}
uint8_t hal_pad(void) {return 0;}

static void measure_page(uint8_t page,uint8_t ref,uint8_t leaf)
{
    U.invalid=0;
    U.page=page;
    U.ref=ref;
    U.leaf=leaf;
    page_build();
    ++cards;
    if (U.invalid) {
        fprintf(stderr,"card %u.%u overflow %u\n",page,ref,U.invalid);
        ++errors;
    }
    assert(U.choices<=12u);
    assert(U.choices || page==PG_WORLD || page==PG_TRACE || page==PG_TOWN || page==PG_RECIPES ||
           (page==PG_GOOD && U.mark) || page==PG_FREIGHT);
    assert(U.leaves && U.leaves<=9 && U.leaf==leaf && leaf<U.leaves);
    if (U.leaves>1) {
        assert(U.line[17][5]=='1'+leaf && U.line[17][7]=='0'+U.leaves);
        assert(strstr(U.line[17],"L/R") && strstr(U.line[17],"B Back"));
    }
    if (U.art) assert(U.start==5 || U.start==10 || U.start==14);
    unsigned occupied=0;
    for (unsigned n=0;n<U.choices;++n) {
        if (n) assert(U.row[n]>U.row[n-1]);
        assert(U.row[n]<17 && U.row[n]>=U.start);
        assert(!(occupied&(1u<<U.row[n])));
        occupied|=1u<<U.row[n];
        assert(U.line[U.row[n]][0]);
        assert(U.style[U.row[n]]==4);
    }
    for (unsigned y=U.start;y<18;++y) {
        if (!U.line[y][0]) continue;
        unsigned len=0;
        for (const char *s=U.line[y];*s;++s) {
            assert(*s>=32 && *s<=124);
            len+=advance[*s-32];
        }
        --len;
        unsigned margin=U.style[y]==4 ? 14 : y==17 ? 0 : 5;
        if (len+margin>widest) widest=len+margin;
        if (len+margin>159u) {
            fprintf(stderr,"page %02u.%u leaf %u line %u at %u px  %s\n",page,ref,leaf,y,len+margin,U.line[y]);
            ++errors;
        }
        ++rows;
    }
}

static void card(uint8_t page,uint8_t ref)
{
    U.cursor=0;
    measure_page(page,ref,0);
    uint8_t leaves=U.leaves;
    if (leaves>1) {
        for (uint8_t i=1;i<leaves;++i) measure_page(page,ref,i);
        U.leaf=0;
        page_build();
    }
}

#include "primer_test.inc"
#ifdef MINE_TRIAL
#include "trial/terms_test.inc"
#endif

static void walk(uint16_t seed,uint8_t state)
{
    sim_init(seed);
    house_reset();
    campaign_ready();
    campaign_open();
    R.where=CITY;
    if (state) {
        R.cash=65535;
        R.turn=65535;
        R.agitation=255;
        R.research=state-1u;
        R.crisis=1;
        R.clock=33;
        R.pact=state==3;
        R.patron=(R.sleeper+1u)%SPIRITS;
        R.victory=state==3;
        R.regent=6;
        R.debt=250;
        R.creditor=1;
        R.letters=99;
        R.leverage=99;
        R.heat=18;
        R.loan_terms=15;
        R.strikes=state;
        R.site[0].known.units=state==2;
        R.hearing=state==1 ? 9 : 0;
        R.fine=state<=2 ? 143 : 0;
        U.has_bill=1;
        U.open_cash=0;
        R.insight=9;
        R.strength=9;
        R.receipts=R.expenses=R.borrowed=R.extracted=R.crafted=65535;
        mine_sim.cash=65535;
        for (uint8_t n=0;n<GOODS;++n) R.inventory[n]=99;
        for (uint8_t i=0;i<TITLES;++i) {
            Holding *h=&R.site[i];
            h->owned=1;
            h->rank=2;
            h->officer=i%STAFF+1u;
            h->known.officer=h->officer;
            h->known.till=h->known.stock=h->known.note=h->known.tick=65535;
            h->known.fault=h->fault=state==2 ? CLEAR : state==3 ? STRIKE : BELT;
            h->known.cargo=h->known.gross=99;
            h->known.cost=65535;
            if (i>=DISTRICT) {
                R.votes[i-DISTRICT]=state;
                R.maturity[i-DISTRICT]=state==1 ? 4 : 0;
                R.claim[i-DISTRICT]=41;
            }
        }
        for (uint8_t i=0;i<STAFF;++i) {
            R.officer[i].hired=1;
            if (state==1 && i>1) R.officer[i].dead=1;
        }
        for (uint8_t i=0;i<LOG_SIZE;++i) campaign_record(EV_KILLED,i,i+1u);
    }
    U.anchor=NONE;
    for (uint8_t p=1;p<PG_TOTAL;++p) {
        uint8_t size=1;
        R.where=CITY;
        switch (p) {
        case PG_CALL: case PG_CODEX: continue; /* Indexed layouts have a separate glyph audit. */
        case PG_RIDE: case PG_WORLD: size=ATLAS_SIZE; break;
        case PG_UPKEEP: case PG_REPORT: size=TITLES; break;
        case PG_TOWN: size=TOWN_SIZE; break;
        case PG_BLOCK: case PG_APPROACH: size=TOWN_SIZE; break;
        case PG_PRECINCT: size=WARDS; break;
        case PG_WAYBILL: size=(STATIONS-PLACES)*WARDS; break;
        case PG_FREIGHT: {
            uint8_t cost=R.act_cost;
            for (uint8_t n=PLACES;n<STATIONS;++n) {
                R.act_cost=n;
                for (uint8_t w=0;w<2u*WARDS;++w) card(p,w);
            }
            R.act_cost=cost;
            continue;
        }
        case PG_PRIVILEGE:
            card(p,0);
            for (uint8_t office=4;office<=8;++office) card(p,office);
            continue;
        case PG_LINK: size=RAIL_PAIRS; break;
        case PG_TRACE:
            U.depth=1;
            U.back[0].page=PG_LINK;
            for (uint8_t n=0;n<RAIL_PAIRS;++n) {
                U.back[0].ref=n;
                card(p,rail_linked(rail_from(n),rail_to(n)) ? NONE : n);
            }
            U.depth=0;
            U.anchor=NONE;
            continue;
        case PG_LINES: size=STATIONS; break;
        case PG_RANGE: {
            uint8_t home=R.home;
            R.where=NONE;
            for (uint8_t h=HEXES;h<ATLAS_SIZE;h++) {
                R.home=h;
                card(p,0);
                R.outer[(h-HEXES)>>3]|=1u<<((h-HEXES)&7u);
                card(p,0);
            }
            memset(R.outer,0,sizeof R.outer);
            R.home=home;
            continue;
        }
        case PG_SERVICE: {
            uint8_t home=R.home;
            R.where=NONE;
            for (uint8_t n=PLACES;n<STATIONS;n++) {
                R.home=reach_hex(n);
                card(p,n);
                U.code=ACT_CHARTER;
                U.arg=n;
                card(PG_CONFIRM,n);
                U.code=ACT_SERVICE;
                card(PG_CONFIRM,n);
            }
            R.home=home;
            continue;
        }
        case PG_POST: size=TITLES+1; break;
        case PG_MINE: case PG_WORKS: size=PITS; break;
        case PG_LAND: size=DISTRICT; break;
        case PG_SOCKET: case PG_MILL: case PG_WARD: case PG_NOTEBOOK: size=WARDS; break;
        case PG_OFFICER: case PG_WATCH: size=STAFF; break;
        case PG_PRIMER: size=PR_TOTAL; break;
        case PG_GOOD: case PG_RECIPES: size=GOODS; break;
        case PG_BAD: size=RISK+1; break;
        case PG_END: case PG_SCORE:
            for (R.ending=1;R.ending<=DEVOURED;++R.ending) card(p,0);
            R.ending=0;
            continue;
        case PG_CLASH:
            R.patron=(R.sleeper+1u)%SPIRITS;
            for(R.route=1;R.route<4;++R.route) for(R.round=0;R.round<3;++R.round) card(p,0);
            R.route=0;
            continue;
        case PG_CONFIRM: {
            for (uint8_t n=0;n<WARDS;++n) {
                U.arg=n;
                U.code=ACT_SPONSOR;
                card(p,n);
                U.code=ACT_INVOICE;
                card(p,n);
            }
            U.code=ACT_FIT;
            for (uint8_t j=0;j<FITTINGS;++j) {
                U.arg=j;
                R.press=0;
                card(p,j);
                R.press=255;
                card(p,j);
            }
            R.press=0;
            static const uint8_t actions[]={ACT_BUY,ACT_GUARD,ACT_UPGRADE,ACT_LOCAL_BUILD,
              ACT_ASSIGN,ACT_CREDIT,ACT_LEND,ACT_TRADE,ACT_STAND,ACT_PACT,ACT_QUASH};
            for(uint8_t i=0;i<sizeof actions;++i) {
                U.code=actions[i];
                U.arg=U.code==ACT_ASSIGN ? CITY_COUNCIL*8u+2u : U.code==ACT_CREDIT ? 1u+state%3u : 0;
                card(p,0);
            }
            continue;
        }
        case PG_NEWS:
            R.act_good=0;
            size=ACT_QUASH+1; break;
        }
        for (uint8_t n=0;n<size;++n) {
            if (p==PG_TOWN) U.city=n;
            if (p==PG_WORLD || p==PG_RIDE) R.focus=n;
            if (p==PG_MINE || p==PG_LAND || p==PG_WORKS) R.where=n;
            if (p==PG_MINE) {
                U.has_bill=state!=0;
                U.arg=0;
                U.code=(uint8_t)(mine_sim.sold-8u);
            }
            card(p,n);
        }
    }
}

/* Exercise the same controller dispatch and full proportional face as the
 * handheld. Modal tickets never expose a selectable row under the cursor. */
static void counter_cards(void)
{
    unsigned first=cards;
    for (uint8_t ware=0;ware<GOODS;++ware) {
        for (uint8_t sell=0;sell<=1;++sell) {
            for (uint8_t n=1;n<=99u;++n) {
                campaign_start(0x51a7);
                R.ready=1;
                R.where=CITY;
                R.turn=65535u;
                R.heat=18;
                R.price[ware]=255;
                R.inventory[ware]=sell ? 99 : 0;
                R.supply[ware]=sell ? 0 : 99;
                R.cash=sell ? 40000u : 65535u;
                U.mark=0;
                card(PG_GOOD,ware);
                U.cursor=sell;
                page_key(UI_LEFT);
                assert(U.mark==99 && campaign_lot_limit(U.code,ware)==99);
                for (uint8_t j=n;j<99u;++j) page_key(UI_LEFT);
                assert(U.mark==n);
                measure_page(PG_GOOD,ware,0);
                assert(!U.choices);
                page_key(UI_A|UI_B);
                assert(!U.mark && U.cursor==sell && R.inventory[ware]==(sell ? 99u : 0u));
                measure_page(PG_GOOD,ware,0);
                page_key(UI_RIGHT);
                for (uint8_t j=1;j<n;++j) page_key(UI_RIGHT);
                assert(U.mark==n);
                page_key(UI_A);
                assert(U.mark==128u+n && R.turn==65535u);
                measure_page(PG_GOOD,ware,0);
                assert(!U.choices);
                uint16_t paid=R.cash;
                page_key(UI_A); page_key(UI_DOWN); page_key(UI_SELECT); page_key(UI_START);
                assert(U.page==PG_GOOD && U.mark==128u+n && R.cash==paid);
                page_key(UI_B);
                assert(!U.mark && U.cursor==sell);
                if (n==99u) {
                    measure_page(PG_GOOD,ware,0);
                    page_key(UI_A);
                    assert(U.mark==128 && U.result==(sell ? NEED_GOODS : NO_STOCK));
                    measure_page(PG_GOOD,ware,0);
                    for (unsigned i=0;i<16;++i) page_key(UI_A);
                    assert(U.mark==128 && U.page==PG_GOOD && R.cash==paid && R.turn==65535u);
                    page_key(UI_B);
                }
            }
            U.code=sell ? ACT_SELL_GOOD : ACT_BUY_GOOD;
            U.mark=128;
            for (uint8_t why=SHORT_CASH;why<=RISK;++why) {
                U.result=why;
                measure_page(PG_GOOD,ware,0);
            }
        }
    }
    U.mark=0;
    /* A patron can take the entire vote on the very shift it is bought.
     * Both zero and non-zero pre-existing support must be attributed. */
    for (uint8_t before=0;before<3;++before) {
        campaign_start(0x51a7);
        R.ready=1;
        R.where=CITY;
        R.home=R.posts[CITY];
        R.debt=84;
        R.creditor=3;
        R.deadline=1;
        R.site[DISTRICT].owned=1;
        R.site[DISTRICT].timer=7;
        R.votes[0]=before;
        R.cash=campaign_canvass_price(0);
        card(PG_WARD,0);
        U.cursor=1;
        page_key(UI_A);
        assert(!R.debt && !R.votes[0] && U.mark==2u);
        measure_page(PG_WARD,0,0);
        assert(strstr(U.line[8],"Patron"));
        page_key(UI_DOWN);
        assert(!U.mark && U.first==1u);
    }
    printf("PASS %u counter and patron layouts, quantities 1 to 99, cancel, receipts and repeated presses\n",cards-first);
}

#include "conclusion_test.inc"

/* A signed reserve and the House warehouse can change independently.
 * Reading either page must leave an incoming envelope sealed. */
static void pit_books(void)
{
    static const char *const names[]={"Cinder","Salt","Ichor"};
    char expected[40];
    for (uint8_t p=0;p<PITS;++p) {
        sim_init(0x51a7);
        house_reset();
        campaign_ready();
        campaign_open();
        memset(&U,0,sizeof U);
        Holding *h=&R.site[p];
        R.where=R.active=p;
        R.home=R.posts[p];
        h->owned=1;
        h->product=R.mineral[p];
        mine_sim.cash=65535;
        for (uint8_t test=0;test<3u;++test) {
            h->known.stock=test==0 ? 46u : test==1 ? 0u : 65535u;
            R.inventory[h->product]=test==0 ? 0u : 99u;
            h->known.cargo=test==1 ? 1u : 0u;
            Realm before=R;
            snprintf(expected,sizeof expected,"Ore at drills %u  %s held %u",
                     (unsigned)h->known.stock,names[h->product],(unsigned)R.inventory[h->product]);
            card(PG_MINE,p);
            assert(!strcmp(U.line[7],expected) && strstr(U.line[9],"Pit till $65535"));
            assert(U.opcode[0]==PG_WORKS && U.param[0]==p);
            assert(U.opcode[1]==OP_ACTION+ACT_WAIT && U.param[1]==1);
            card(PG_SHIFT,0);
            assert(!strcmp(U.line[7],expected));
            assert(U.opcode[0]==OP_ACTION+ACT_WAIT && U.param[0]==1);
            assert(U.opcode[1]==OP_ACTION+ACT_WAIT && U.param[1]==3);
            assert(!memcmp(&R,&before,sizeof R));

            R.where=CITY;
            R.home=R.posts[CITY];
            R.turn=12;
            h->known.tick=10;
            h->letter.stock=17;
            h->letter.cargo=2;
            h->due=1;
            before=R;
            card(PG_SHIFT,0);
            assert(!U.line[7][0]);
            card(PG_REPORT,p);
            snprintf(expected,sizeof expected,"Ore under drills    %u",(unsigned)h->known.stock);
            assert(!strcmp(U.line[5],expected));
            snprintf(expected,sizeof expected,"Warehouse now    %u %s",
                     (unsigned)R.inventory[h->product],names[h->product]);
            assert(!strcmp(U.line[8],expected));
            assert(!!U.line[9][0]==(test==1));
            assert(!memcmp(&R,&before,sizeof R));
            R.where=p;
            R.home=R.posts[p];
            h->due=0;
        }
    }
    puts("PASS pit reserves, delivered goods, local shifts and dated reports for all three minerals");
}

/* Exercise complete orders through the controller. A pit statement can
 * legitimately say Sold 0 when the crew worked earlier in the order. */
static void receipt_start(uint8_t product)
{
    sim_init(0x51a7);
    house_reset();
    campaign_ready();
    campaign_open();
    memset(&U,0,sizeof U);
    U.draft=0xba11;
    R.mineral[0]=R.site[0].product=product;
    R.cash=100;
    R.site[0].timer=12;
}

static void receipt_order(uint8_t action,uint8_t arg)
{
    U.cursor=primer_find(OP_ACTION+action,arg);
    page_key(UI_A);
    page_build();
    assert(U.draft==0xba11 && U.has_bill==(action==ACT_WORK ? 1u : arg));
}

static void receipt_cards(void)
{
    static const char *const goods[]={"Cinder","Salt","Ichor"};
    char expected[40];
    for (uint8_t g=0;g<RAW;++g) {
        receipt_start(g);
        mine_sim.sold=65534;
        card(PG_MINE,0);
        assert(!strcmp(U.line[14],"Pit statement"));
        receipt_order(ACT_WAIT,1);
        assert(mine_sim.sold==1 && R.inventory[g]==1);
        snprintf(expected,sizeof expected,"Pit statement  Sold 3  %s +1",goods[g]);
        assert(!strcmp(U.line[14],expected));
        U.cursor=primer_find(PG_REPORT,0);
        page_key(UI_A);
        page_build();
        assert(!U.has_bill && U.page==PG_REPORT && R.site[0].known.units==3);
        page_key(UI_B);
        page_build();
        assert(U.page==PG_MINE && !strcmp(U.line[14],"Pit statement"));

        card(PG_SHIFT,0);
        assert(!strcmp(U.line[8],"Samples arrive with reports."));
        receipt_order(ACT_WAIT,3);
        snprintf(expected,sizeof expected,"3 shifts  Sold 9 ore  %s +3",goods[g]);
        assert(!strcmp(U.line[8],expected) && R.site[0].known.units==3);
        assert(R.inventory[g]==4 && R.turn==4);
        Realm before=R;
        for (uint8_t i=0;i<3;++i) { page_key(UI_RIGHT); page_build(); }
        assert(!U.leaf && !strcmp(U.line[8],expected) && !memcmp(&before,&R,sizeof R));
        R.inventory[g]=99;
        receipt_order(ACT_WORK,0);
        snprintf(expected,sizeof expected,"1 shift  Sold 3 ore  %s +0",goods[g]);
        assert(!strcmp(U.line[8],expected) && R.inventory[g]==99 && R.turn==5);

        /* Maximum crew output and absolute warehouse change, both signs. */
        U.has_bill=3;
        U.code=(uint8_t)(mine_sim.sold-24u);
        U.arg=0;
        card(PG_SHIFT,0);
        snprintf(expected,sizeof expected,"3 shifts  Sold 24 ore  %s +99",goods[g]);
        assert(!strcmp(U.line[8],expected));
        R.inventory[g]=0;
        U.arg=99;
        card(PG_SHIFT,0);
        snprintf(expected,sizeof expected,"3 shifts  Sold 24 ore  %s -99",goods[g]);
        assert(!strcmp(U.line[8],expected));
    }
    receipt_start(ICHOR);
    /* Sell the last two ore on the first of three shifts. */
    for (uint8_t i=0;i<mine_sim.machine_count;++i) {
        SimMachine *m=&mine_sim.machines[i];
        if (m->kind==B_DRILL) world_terrain_cells[m->y+1u][m->x]=2;
    }
    card(PG_SHIFT,0);
    receipt_order(ACT_WAIT,3);
    assert(R.site[0].fault==DRY && !R.site[0].known.units);
    assert(!strcmp(U.line[8],"3 shifts  Sold 2 ore  Ichor +1"));
    /* While this pit is dry, an autonomous Physic Row consumes Ichor. */
    R.site[DISTRICT+1].owned=R.site[DISTRICT+1].autonomous=1;
    R.site[DISTRICT+1].officer=R.officer[0].hired=1;
    R.site[DISTRICT+1].timer=10;
    R.inventory[SALT]=1;
    receipt_order(ACT_WAIT,1);
    assert(!strcmp(U.line[8],"1 shift  Sold 0 ore  Ichor -1") && R.crafted==1);
    R.where=CITY;
    R.home=R.posts[CITY];
    card(PG_SHIFT,0);
    receipt_order(ACT_WAIT,3);
    assert(!U.line[7][0] && !strcmp(U.line[8],"All holdings work each shift."));
    puts("PASS whole orders, paid work, counter wrap, dry seam, full store, automatic Tonic and return pages");
}

int main(void)
{
    pit_books();
    receipt_cards();
    conclusion_test();
    for(unsigned i=0;i<12;++i) for(uint8_t state=0;state<=3;++state) walk((uint16_t)(0x51a7+40503u*i),state);
    for (uint16_t seed=0;seed<48;++seed) {
        for (uint8_t f=0;f<4;++f) {
            campaign_start(seed);
            R.turn=65533;
            R.cash=65535;
            R.where=NONE;
            R.leverage=99;
            R.heat=255;
            R.debt=f?250:0;
            R.clock=33;
            R.crisis=f&1;
            R.sleeper=seed%3;
            R.insight=8;
            for(uint8_t i=0;i<STAFF;++i) { R.officer[i].hired=f!=0; R.officer[i].name=7; }
            R.act_value=26;
            for(uint8_t i=0;i<GOODS;++i) R.inventory[i]=f==3?99:97;
            for (uint8_t h=0;h<HEXES;++h) {
                if (campaign_at(h)!=NONE) continue;
                R.home=R.focus=h;
                memset(R.found,0,sizeof R.found);
                memset(R.bargain,0,sizeof R.bargain);
                U.anchor=NONE;
                card(PG_WILD,0);
                card(PG_WORLD,0);
                card(PG_RIDE,h);
                campaign_record(EV_FOUND,h,26);
                for(uint8_t state=0;state<4;++state) {
                    memset(R.found,state<2?0:255,sizeof R.found);
                    memset(R.bargain,state==3?255:0,sizeof R.bargain);
                    R.found[h>>3]|=1u<<(h&7u);
                    if(state==1) R.bargain[h>>3]|=1u<<(h&7u);
                    R.act_cost=(state&1)?10:0;
                    card(PG_WILD,0);
                    card(PG_NEWS,0);
                    card(PG_WORLD,0);
                    card(PG_RIDE,h);
                }
            }
        }
    }
    primer_test();
    counter_cards();
#ifdef MINE_TRIAL
    terms_test();
#endif
    if (errors) return 1;
    printf("PASS %u page layouts, %u nonempty lines, maximum right edge %u/160 pixels\n",cards,rows,widest);
    return 0;
}
