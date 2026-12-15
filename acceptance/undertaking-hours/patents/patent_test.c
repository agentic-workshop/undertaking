#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "hours/engineering.h"
#include "hours/research.h"
#include "face.h"
#define HOUSE_LETTERPRESS_MARKS
#include "hours/marks.h"

Realm realm;
Claim claims[PITS];
SimState mine_sim;
Album album;
House house;
static uint8_t current_bank=BOOK_BANK;
static unsigned entries;

/* These stand-ins observe bank restoration, payment and the post entry.
 * The linked patent, field-cache and legacy field action code is unmodified. */
uint8_t campaign_bank(uint8_t bank,uint8_t mirror)
{
    uint8_t previous=current_bank;
    assert(mirror==0);
    current_bank=bank;
    return previous;
}

uint8_t campaign_enough(uint16_t cost)
{
    return R.cash>=cost;
}

void campaign_pay(uint16_t cost)
{
    assert(R.cash>=cost);
    R.cash-=cost;
    R.expenses+=cost;
}

void campaign_record(uint8_t kind,uint8_t ref,uint8_t value)
{
    assert(kind==EV_STUDY && ref<HX_TOTAL && value==HRS.science[ref]);
    ++entries;
}

static void rejected(uint8_t tech,uint8_t reason)
{
    Realm before=R;
    unsigned count=entries;
    assert(hours_research_check(tech)==reason);
    assert(hours_research(tech)==reason);
    assert(!memcmp(&before,&R,sizeof R));
    assert(count==entries && current_bank==BOOK_BANK);
}

static void new_house(void)
{
    memset(&R,0,sizeof R);
    memset(&K,0,sizeof K);
    memset(&mine_sim,0,sizeof mine_sim);
    R.ready=1;
    R.cash=65000u;
    entries=0;
}

static void transitions(void)
{
    uint8_t price[HX_TOTAL]={0};
    unsigned gates=0;
    new_house();
    for (uint8_t pit=0;pit<PITS;++pit) R.site[pit].owned=1;
    for (uint8_t level=1;level<=HOURS_LEVELS;++level) {
        for (uint8_t tech=0;tech<HX_TOTAL;++tech) {
            uint8_t cost=hours_research_cost(tech);
            assert(cost>price[tech]);
            price[tech]=cost;
            assert(hours_level(tech)==level-1u);
            uint8_t prerequisite=hours_research_prereq(tech);
            if (prerequisite!=NONE) {
                ++gates;
                assert(prerequisite!=tech && prerequisite/4u==tech/4u);
                uint8_t held=HRS.science[prerequisite];
                uint8_t required=hours_research_minimum(tech);
                assert(required>0 && required<=held);
                HRS.science[prerequisite]=required-1u;
                rejected(tech,NEED_TECH);
                HRS.science[prerequisite]=held;
            }
            uint16_t cash=R.cash, expense=R.expenses;
            R.cash=cost-1u;
            rejected(tech,SHORT_CASH);
            R.cash=cost;
            assert(hours_research(tech)==OKAY);
            assert(R.cash==0 && R.expenses==expense+cost);
            assert(R.act_cost==cost && R.act_value==level);
            assert(hours_level(tech)==level && current_bank==BOOK_BANK);
            R.cash=cash-cost;
            for (uint8_t other=0;other<HX_TOTAL;++other)
                assert(hours_level(other)==level-(other>tech));
            for (uint8_t pit=0;pit<PITS;++pit)
                assert(K[pit].sim.tech==mine_sim.tech);
            if (tech<=HX_VENTILATION) assert(hours_field_level(tech)==level);
        }
    }
    assert(entries==120 && gates==96 && R.research==2);
    for (uint8_t tech=0;tech<HX_TOTAL;++tech) {
        assert(hours_research_cost(tech)==0 && hours_research_prereq(tech)==NONE);
        rejected(tech,FULL);
    }
    rejected(HX_TOTAL,BAD_SITE);
    rejected(NONE,BAD_SITE);
    assert(sim_research(SIM_HAULAGE)==P_LOCKED);
    assert(sim_research(NONE)==P_KIND);
    assert(sim_research_cost(SIM_HAULAGE)==0 && mine_sim.tech==15u);
    printf("PASS 120 purchases at exact cash, %u lifetime expense; all matched denials unchanged\n",R.expenses);
}

static void migration(void)
{
    new_house();
    R.travelling=1;
    rejected(HX_HAULAGE,CLOSED);
    R.travelling=0;
    R.site[0].owned=R.site[1].owned=1;
    K[0].sim.tech=TECH_FAST_CART|TECH_ARMOURED_LIFT;
    K[1].sim.tech=TECH_HEAVY_DRILL|TECH_ARC;
    R.research=2;
    hours_import_tech(K[0].sim.tech|K[1].sim.tech);
    hours_apply_tech();
    for (uint8_t tech=0;tech<4u;++tech) assert(hours_level(tech)==1);
    assert(hours_level(HX_METALLURGY)==1 && hours_level(HX_BINDING)==1);
    assert(hours_level(HX_LOGISTICS)==0 && hours_level(HX_CHEMISTRY)==0);
    assert(R.research==2 && entries==0 && R.cash==65000u);
    assert(mine_sim.tech==15u && K[0].sim.tech==15u && K[1].sim.tech==15u);
    assert(K[2].sim.tech==0);
    /* Lease-time projection is also used when a pit has no archived mask. */
    K[2].sim.tech=hours_tech_flags();
    assert(K[2].sim.tech==15u);
    HRS.science[HX_HAULAGE]=4;
    hours_import_tech(TECH_FAST_CART);
    R.research=0;
    hours_apply_tech();
    assert(hours_field_level(HX_HAULAGE)==4 && K[2].sim.tech==15u && R.research==2u);
    puts("PASS union from two legacy pits, old College studies, new lease and preserved higher rank");
}

static void text_width(void)
{
    for (uint8_t row=0;row<18u;++row) {
        unsigned width=0;
        for (const char *p=U.line[row];*p;++p) {
            uint8_t c=(uint8_t)*p;
            if (!strncmp(p,"[i]",3)) {
                width+=mark_advance[INFO_MARK-WARE_MARK];
                p+=2;
            } else if (c=='[' || c==']') {
                width+=mark_advance[(c=='[' ? OPEN_MARK : CLOSE_MARK)-WARE_MARK];
            } else {
                assert(c>=32u && c<32u+sizeof advance);
                width+=advance[c-32u];
            }
        }
        if (width) --width;
        assert(width<=(U.style[row]==4u ? 138u : 150u));
    }
}

static void inspect_rows(void)
{
    uint8_t count=0;
    uint8_t seen[HX_TOTAL]={0};
    new_house();
    R.turn=65535u;
    R.crisis=1;
    R.clock=28u;
    for (uint8_t branch=0;branch<HOURS_SCHOOLS;++branch) {
        memset(&U,0,sizeof U);
        U.page=PG_SCIENCE;
        U.tab=branch;
        hours_science_caption(0);
        hours_page_science();
        assert(U.choices==4 && strstr(U.line[0],"["));
        assert(U.invalid==0);
        text_width();
        for (uint8_t i=0;i<U.choices;++i) {
            assert(U.opcode[i]==PG_TECHNIQUE && U.param[i]<HX_TOTAL);
            ++seen[U.param[i]];
            ++count;
        }
    }
    assert(count==HX_TOTAL);
    for (uint8_t tech=0;tech<HX_TOTAL;++tech) {
        assert(seen[tech]==1);
        for (uint8_t rank=0;rank<=HOURS_LEVELS;++rank) {
            HRS.science[tech]=rank;
            Realm before=R;
            memset(&U,0,sizeof U);
            U.page=PG_TECHNIQUE;
            U.ref=tech;
            hours_page_science();
            assert(U.invalid==0 && U.choices>=1);
            assert(U.opcode[0]==PG_MANUAL && U.param[0]==HI_TECH_BASE+tech);
            text_width();
            if (rank==HOURS_LEVELS) {
                assert(U.choices==1 && strstr(U.line[8],"complete"));
            } else {
                assert(U.line[5][0] && U.line[9][0] && U.line[11][0]);
                assert(strcmp(U.line[5],U.line[9]) || strcmp(U.line[6],U.line[10]));
                assert(strstr(U.line[12],"Price $"));
                if (hours_research_check(tech)==OKAY) {
                    assert(U.choices==2 && U.opcode[1]==OP_REVIEW+ACT_RESEARCH);
                    assert(U.param[1]==tech);
                } else if (hours_research_check(tech)==NEED_TECH) {
                    assert(U.choices==2 && U.opcode[1]==PG_TECHNIQUE);
                    assert(U.param[1]==hours_research_prereq(tech));
                } else assert(U.choices==1);
                memset(&U,0,sizeof U);
                hours_research_review(ACT_RESEARCH,tech);
                assert(U.invalid==0 && strstr(U.line[10],"House pays $"));
                assert(strstr(U.line[11],hours_research_check(tech)==OKAY ? "House after" : "Study required"));
                text_width();
            }
            assert(!memcmp(&before,&R,sizeof R));
        }
    }
    puts("PASS six branch pages, 144 held states and 120 quote views are read-only");
}

int main(void)
{
    transitions();
    migration();
    inspect_rows();
    return 0;
}
