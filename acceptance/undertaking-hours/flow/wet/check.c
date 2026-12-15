/* Use the production plan selection, card builder, controller and LCD compositor. */
#define main flow_layout_main
#include "../layout.c"
#undef main
#include "hours/geology.h"
#include "world_internal.h"

extern uint16_t wave_rng;

typedef struct {
    Realm realm;
    SimState sim;
    uint8_t terrain[WORLD_H][WORLD_W];
    uint16_t wave;
} MineSnapshot;

static void snapshot(MineSnapshot *before)
{
    before->realm=R;
    before->sim=mine_sim;
    memcpy(before->terrain,world_terrain_cells,sizeof before->terrain);
    before->wave=wave_rng;
}

static void stayed(const MineSnapshot *before)
{
    assert(!memcmp(&before->realm,&R,sizeof R));
    assert(!memcmp(&before->sim,&mine_sim,sizeof mine_sim));
    assert(!memcmp(before->terrain,world_terrain_cells,sizeof before->terrain));
    assert(before->wave==wave_rng);
}

static void rank(uint8_t study,uint8_t n)
{
    HRS.science[study]=n;
    hours_apply_tech();
}

static void fixture(uint8_t floor,uint8_t x,uint8_t y)
{
    opening(0x51a7u);
    at(HOME_PIT);
    R.cash=3000;
    mine_sim.cash=300;
    R.site[HOME_PIT].timer=245;
    R.site[HOME_PIT].officer=1;
    R.officer[0]=(Officer){.hired=1,.dead=ALIVE,.trade=HV_MINE};
    HRS.hired[0]=1;
    memset(HRS.crew[HOME_PIT].assigned,0,sizeof HRS.crew[HOME_PIT].assigned);
    HRS.crew[HOME_PIT].hands=1;
    hours_crew_fetch(HOME_PIT);
    rank(HX_EXTRACTION,1);
    while (world_shaft_bottom()<floor)
        assert(sim_build(SHAFT_X,world_shaft_bottom(),B_SINK)==P_OK);
    /* Keep the aquifer and the original ore at the face, without competing seams. */
    uint8_t ore=world_ore_remaining(x,y);
    assert(ore);
    for (uint8_t row=WORLD_FIRST_LEVEL_Y;row<=WORLD_LAST_LEVEL_Y;++row)
        for (uint8_t col=WORLD_GALLERY_LEFT;col<=WORLD_GALLERY_RIGHT;++col)
            if (world_ore_remaining(col,row)) world_terrain_cells[row+1u][col]=0;
    world_terrain_cells[y+1u][x]=ore;
}

static void compare_ranks(uint8_t floor,uint8_t x,uint8_t y,const uint8_t expected[HOURS_LEVELS])
{
    fixture(floor,x,y);
    MineSnapshot before;
    HoursPlanQuote old={0},current;
    for (uint8_t n=0;n<=HOURS_LEVELS;++n) {
        rank(HX_DRAINAGE,n);
        snapshot(&before);
        hours_plan_quote(HOME_PIT,HP_YIELD,hours_plan_cap(HP_YIELD),&current);
        stayed(&before);
        if (!n) {
            assert(current.result==HPO_WATER && !current.drainage);
            continue;
        }
        assert(current.result==HPO_PROGRESS && current.target_x==x && current.target_y==y);
        assert(current.total==expected[n-1u] && current.work==B_TUNNEL);
        assert((current.drainage&(HPD_WET_JOB|HPD_WET_PLAN))==(HPD_WET_JOB|HPD_WET_PLAN));
        if (n>1u) {
            assert(old.x==current.x && old.y==current.y);
            assert(old.total-current.total==(old.drainage&HPD_SAVING_MASK));
            assert(old.cost-current.cost==!!(old.drainage&HPD_JOB_SAVES));
        }
        old=current;
    }
    assert(!(current.drainage&(HPD_SAVING_MASK|HPD_JOB_SAVES)));
}

static void ticket(uint8_t local,const char *estimate,const char *charge,const char *whole)
{
    uint8_t code=local ? ACT_LOCAL_BUILD : ACT_PLAN;
    uint8_t arg=local ? HOME_PIT : HOURS_PLAN_ARG(HOME_PIT,HP_YIELD);
    uint8_t topic=HI_TECH_BASE+HX_DRAINAGE;
    MineSnapshot before;
    snapshot(&before);
    open_card(PG_PLANS,HOME_PIT);
    page_build();
    U.cursor=find_choice(OP_REVIEW+code,arg);
    Album plans=U;
    press(UI_A);
    assert(U.page==PG_CONFIRM && U.code==code && U.arg==arg);
    assert(!strcmp(U.line[10],charge));
    if (whole) assert(!strcmp(U.line[11],whole));
    assert(!strcmp(U.line[13],"Keep $12 House, $28 pit."));
    unsigned clipped=dropped[PG_CONFIRM];
    inspect();
    assert(dropped[PG_CONFIRM]==clipped);
    stayed(&before);

    if (estimate) {
        uint8_t choice=find_choice(PG_MANUAL,topic);
        assert(!strcmp(U.line[U.row[choice]],estimate));
        assert(U.cursor==choice);
        Album quote=U;
        press(UI_A);
        assert(U.page==PG_MANUAL && U.ref==topic);
        inspect();
        stayed(&before);
        press(UI_B);
        assert(U.page==quote.page && U.ref==quote.ref && U.tab==quote.tab &&
               U.leaf==quote.leaf && U.cursor==quote.cursor &&
               U.code==code && U.arg==arg);
        for (uint8_t i=0;i<18u;++i) assert(!strcmp(U.line[i],quote.line[i]));
        stayed(&before);
        ++help_returns;
    } else {
        for (uint8_t i=0;i<U.choices;++i)
            assert(U.opcode[i]!=PG_MANUAL || U.param[i]!=topic);
    }
    press(UI_B);
    assert(U.page==plans.page && U.ref==plans.ref && U.tab==plans.tab &&
           U.leaf==plans.leaf && U.cursor==plans.cursor);
    stayed(&before);
    ++quote_returns;
}

static void local_and_away(void)
{
    fixture(28,6,23);
    rank(HX_DRAINAGE,2);
    ticket(1,"[i] Next Drainage III saves $1","House charge  $2",NULL);
    rank(HX_DRAINAGE,4);
    ticket(0,"[i] Next Drainage V saves $0","First job  $1","Whole survey  $43");
    ticket(1,"[i] Next Drainage V saves $0","House charge  $1",NULL);
    rank(HX_DRAINAGE,5);
    ticket(0,"[i] Drainage V in force  $0 more","First job  $1","Whole survey  $43");
    ticket(1,"[i] Drainage V in force  $0 more","House charge  $1",NULL);

    fixture(56,5,39);
    rank(HX_DRAINAGE,4);
    ticket(0,"[i] Next Drainage V saves $3","First job  $2","Whole survey  $75");
    rank(HX_DRAINAGE,5);
    ticket(0,"[i] Drainage V in force  $0 more","First job  $1","Whole survey  $72");
    at(CITY);
    open_card(PG_PLANS,HOME_PIT);
    page_build();
    U.cursor=find_choice(OP_REVIEW+ACT_PLAN,HOURS_PLAN_ARG(HOME_PIT,HP_YIELD));
    press(UI_A);
    assert(U.page==PG_CONFIRM);
    assert(!strcmp(U.line[8],"Survey at the next shift."));
    for (uint8_t i=8;i<13;++i) assert(!strstr(U.line[i],"Drainage"));
    inspect();
}

static void sign_one_job(void)
{
    fixture(28,6,23);
    rank(HX_DRAINAGE,2);
    open_card(PG_PLANS,HOME_PIT);
    page_build();
    U.cursor=find_choice(OP_REVIEW+ACT_LOCAL_BUILD,HOME_PIT);
    press(UI_A);
    assert(!strcmp(U.line[10],"House charge  $2"));
    uint16_t cash=R.cash,till=mine_sim.cash;
    U.cursor=find_choice(OP_ACCEPT,0);
    press(UI_A);
    assert(U.page==PG_NEWS && R.act_value==B_TUNNEL && R.act_cost==2u);
    assert(R.cash==cash-2u && mine_sim.cash==till);
    assert(world_is_gallery_pad(SHAFT_X-1u,23u));
}

static void stacked_surveys(void)
{
    fixture(56,5,39);
    rank(HX_SURVEY,2);
    rank(HX_DRAINAGE,2);
    HRS.leader[0].rank=1;
    HRS.leader[0].xp=24;
    HoursPlanQuote plain,stacked,next;
    hours_plan_quote(HOME_PIT,HP_YIELD,hours_plan_cap(HP_YIELD),&plain);
    assert(plain.result==HPO_PROGRESS && (plain.drainage&HPD_SAVING_MASK)==3u);
    HRS.kit[0]=HS_SECOND_SURVEY<<4;
    assert(hours_post_talent(HOME_PIT,HS_SECOND_SURVEY)==2u);
    hours_plan_quote(HOME_PIT,HP_YIELD,hours_plan_cap(HP_YIELD),&stacked);
    assert(stacked.result==HPO_PROGRESS && stacked.total<plain.total);
    assert(stacked.target_x==plain.target_x && stacked.target_y==plain.target_y);
    assert((stacked.drainage&HPD_WET_PLAN) && !(stacked.drainage&HPD_SAVING_MASK));
    rank(HX_DRAINAGE,3);
    hours_plan_quote(HOME_PIT,HP_YIELD,hours_plan_cap(HP_YIELD),&next);
    assert(next.result==HPO_PROGRESS && next.total==stacked.total && next.cost==stacked.cost);
    printf("Drainage II with Survey II and Second Survey: $%u unchanged at III; $%u without the skill\n",
           stacked.total,plain.total);
}

static void first_job_dry(void)
{
    fixture(20,6,23);
    rank(HX_SURVEY,2);
    rank(HX_DRAINAGE,2);
    HoursPlanQuote q;
    hours_plan_quote(HOME_PIT,HP_THRIFT,hours_plan_cap(HP_THRIFT),&q);
    assert(q.result==HPO_PROGRESS && q.work==B_SINK && (q.drainage&HPD_WET_PLAN));
    assert(!(q.drainage&HPD_WET_JOB));
    ticket(1,NULL,"House charge  $9",NULL);
}

#ifdef WET_NATIVE_SAVES
void wet_write_save(const char *name);

static void save_fixture(const char *name,uint8_t floor,uint8_t x,uint8_t y,uint8_t drainage)
{
    fixture(floor,x,y);
    rank(HX_DRAINAGE,drainage);
    wet_write_save(name);
}
#endif

int main(void)
{
    static const uint8_t shallow[]={50,47,44,43,43};
    static const uint8_t deep[]={84,81,78,75,72};
    compare_ranks(28,6,23,shallow);
    compare_ranks(56,5,39,deep);
    local_and_away();
    sign_one_job();
    stacked_surveys();
    first_job_dry();
    printf("%u cards, %u lines, %u exact help returns, %u cancelled tickets, %u layout failures\n",
           cards,rows,help_returns,quote_returns,failures);
    printf("Widest quote row with inset is %u px | %s\n",
           widest[PG_CONFIRM],wide_line[PG_CONFIRM]);
#ifdef WET_NATIVE_SAVES
    save_fixture("shallow-ii",28,6,23,2);
    save_fixture("shallow-iv",28,6,23,4);
    save_fixture("deep-iv",56,5,39,4);
    save_fixture("deep-v",56,5,39,5);
#endif
    return failures!=0;
}
