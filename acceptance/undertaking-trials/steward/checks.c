#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "face.h"

enum { PRICE=23, HOUSE_MIN=35, Y=WORLD_FIRST_LEVEL_Y };

void ui_init(void) {}
void page_beep(uint8_t n) {(void)n;}
void page_motion(void) {}
void page_point(void) {}
void page_render(uint8_t n) {(void)n;}
void hal_vsync(void) {}
uint8_t hal_pad(void) {return 0;}

static void order(uint8_t code,uint8_t arg)
{
    unsigned result=campaign_act(code,arg);
    if (result) fprintf(stderr,"Order %u/%u returned %u at shift %u\n",code,arg,result,R.turn);
    assert(result==OKAY);
}

static void launch(void)
{
    sim_init(0x51a7);
    house_reset();
    house_act(UI_A);
    for (unsigned n=0;n<H_FIRST_BREAK+16u && house.page==H_TOWN;++n) house_tick();
    assert(house.page==H_DISPATCH && !mine_sim.lift.hp);
    house_act(UI_A);
    house_act(UI_UP);
    house_act(UI_A);
    house_act(UI_DOWN);
    house_act(UI_A);
    assert(house.page==H_OFFER && house.offer==GROWTH_NOTE);
    house_act(UI_A);
    house_act(UI_A);
    assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y)==P_OK);
    house_enter();
    assert(R.ready && !R.looking && R.where==HOME_PIT);
    R.trial_rules=T_STEWARD;
}

static void prepare(unsigned cash)
{
    for (unsigned i=0;R.cash<cash+R.officer[0].cost && i<30u;++i) order(ACT_WORK,0);
    assert(R.cash>=cash+R.officer[0].cost);
    order(ACT_HIRE,0);
    order(ACT_ASSIGN,1);
    if (R.site[HOME_PIT].fault && R.site[HOME_PIT].fault!=DRY) order(ACT_REPAIR,HOME_PIT);
    if (mine_sim.cash<SHIFT_RESERVE) order(ACT_DEPOSIT,HOME_PIT);
    /* Leave independent incidents out of the thresholds under test. */
    R.site[HOME_PIT].timer=100;
}

static void west(uint8_t amount)
{
    world_terrain_cells[Y+1u][WORLD_START_DRILL_X]=amount;
}

static void measure_page(void)
{
    assert(!U.invalid);
    for (uint8_t y=U.start;y<18u;++y) {
        if (!U.line[y][0]) continue;
        unsigned width=U.style[y]==4 ? 14u : y==17 ? 0u : 5u;
        for (const char *s=U.line[y];*s;++s) {
            assert(*s>=32 && *s<=124);
            width+=advance[*s-32];
        }
        if (width>160u) fprintf(stderr,"Line %u is %u px: %s\n",y,width-1u,U.line[y]);
        assert(width<=160u);
    }
}

static uint8_t choice(uint8_t op)
{
    for (uint8_t i=0;i<U.choices;++i) if (U.opcode[i]==op) return i;
    return NONE;
}

static void press(uint8_t key)
{
    page_key(key);
    page_build();
}

static void signature(void)
{
    launch();
    assert(campaign_act(ACT_WARRANT,HOME_PIT)==NO_OFFICER);
    prepare(55);
    assert(campaign_act(ACT_WARRANT,RED_PIT)==BAD_SITE);
    assert(campaign_act(ACT_WARRANT,PITS)==BAD_SITE);
    unsigned cash=R.cash;
    memset(&U,0,sizeof U);
    U.page=PG_WORKS;
    page_build();
    uint8_t item=choice(OP_REVIEW+ACT_WARRANT);
    assert(item!=NONE && strstr(U.line[U.row[item]],"Survey") && strstr(U.line[U.row[item]],"$23"));
    measure_page();
    U.cursor=item;
    press(UI_A);
    assert(U.page==PG_CONFIRM && R.trial_permit[HOME_PIT]==PERMIT_NONE);
    assert(strstr(U.line[9],"depth 8") && strstr(U.line[10],"Inez Shaw"));
    assert(strstr(U.line[11],"12 West ore") && strstr(U.line[12],"$12 House and $28 pit"));
    measure_page();
    press(UI_B);
    assert(U.page==PG_WORKS && R.trial_permit[HOME_PIT]==PERMIT_NONE);
    U.cursor=choice(OP_REVIEW+ACT_WARRANT);
    press(UI_A);
    U.cursor=choice(OP_ACCEPT);
    press(UI_A);
    assert(U.page==PG_WORKS && R.trial_permit[HOME_PIT]==1u && R.cash==cash);
    assert(strstr(U.line[9],"Revoke"));
    measure_page();
    U.cursor=choice(OP_REVIEW+ACT_WARRANT);
    press(UI_A);
    assert(U.page==PG_CONFIRM && strstr(U.line[8],"Revoke") && strstr(U.line[10],"No charge"));
    measure_page();
    U.cursor=choice(OP_ACCEPT);
    press(UI_A);
    assert(U.page==PG_WORKS && R.trial_permit[HOME_PIT]==PERMIT_NONE && R.cash==cash);
    west(0);
    trial_stewards();
    assert(R.cash==cash && !campaign_east_drill());

    R.trial_rules=0;
    page_build();
    assert(choice(OP_REVIEW+ACT_WARRANT)==NONE && choice(OP_REVIEW+ACT_LOCAL_BUILD)!=NONE);
    assert(campaign_act(ACT_WARRANT,HOME_PIT)==CLOSED);
    puts("PASS pad survey, quote, decline, sign, revoke and unsigned control");
}

static void boundaries(void)
{
    launch();
    prepare(60);
    uint8_t east=world_ore_remaining(WORLD_BACKUP_DRILL_X,Y);
    assert(east);
    world_terrain_cells[Y+1u][WORLD_BACKUP_DRILL_X]=0;
    assert(campaign_act(ACT_WARRANT,HOME_PIT)==NO_DRILL);
    world_terrain_cells[Y+1u][WORLD_BACKUP_DRILL_X]=east;
    R.site[HOME_PIT].fault=BELT;
    assert(campaign_act(ACT_WARRANT,HOME_PIT)==NOT_READY);
    R.site[HOME_PIT].fault=CLEAR;
    mine_sim.debt=1;
    assert(campaign_act(ACT_WARRANT,HOME_PIT)==OVERDRAWN);
    mine_sim.debt=0;
    mine_sim.cash=SHIFT_RESERVE-1u;
    assert(campaign_act(ACT_WARRANT,HOME_PIT)==NO_TRANSFER);
    mine_sim.cash=SHIFT_RESERVE;
    assert(R.cash>=HOUSE_MIN);
    campaign_pay(R.cash-(HOUSE_MIN-1u));
    assert(campaign_act(ACT_WARRANT,HOME_PIT)==SHORT_CASH);
    campaign_gain(1);
    order(ACT_WARRANT,HOME_PIT);
    west(13);
    trial_stewards();
    assert(R.trial_permit[HOME_PIT]==1u && R.cash==HOUSE_MIN);
    west(12);
    R.looking=1;
    trial_stewards();
    R.looking=0;
    assert(R.trial_permit[HOME_PIT]==1u && R.cash==HOUSE_MIN);
    R.site[HOME_PIT].fault=RAID;
    trial_stewards();
    assert(R.trial_permit[HOME_PIT]==1u && R.cash==HOUSE_MIN);
    R.site[HOME_PIT].fault=DRY;
    west(0);
    mine_sim.debt=1;
    trial_stewards();
    assert(R.trial_permit[HOME_PIT]==1u && R.cash==HOUSE_MIN);
    mine_sim.debt=0;
    mine_sim.cash=SHIFT_RESERVE-1u;
    trial_stewards();
    assert(R.trial_permit[HOME_PIT]==1u && R.cash==HOUSE_MIN);
    mine_sim.cash=SHIFT_RESERVE;
    campaign_pay(1);
    trial_stewards();
    assert(R.trial_permit[HOME_PIT]==1u && R.cash==HOUSE_MIN-1u);
    campaign_gain(1);
    assert(campaign_save()==OKAY);
    trial_stewards();
    assert(R.trial_permit[HOME_PIT]==PERMIT_DONE && R.cash==12 && mine_sim.cash==28);
    assert(R.site[HOME_PIT].fault==CLEAR && campaign_east_drill());
    assert(world_ore_remaining(WORLD_BACKUP_DRILL_X,Y)==east);
    assert(campaign_restore()==OKAY && R.trial_permit[HOME_PIT]==1u && R.cash==HOUSE_MIN);
    uint16_t sold=mine_sim.sold;
    order(ACT_WAIT,1);
    assert(R.trial_permit[HOME_PIT]==PERMIT_DONE && mine_sim.sold>sold && R.cash>=12u);
    assert(campaign_act(ACT_WARRANT,HOME_PIT)==ALREADY);
    assert(campaign_save()==OKAY);
    assert(campaign_restore()==OKAY && R.trial_permit[HOME_PIT]==PERMIT_DONE);
    uint16_t expenses=R.expenses;
    trial_stewards();
    assert(R.expenses==expenses);
    puts("PASS both reserve edges, service and field holds, one paid dry-seam restart and save/load");
}

static void loss(void)
{
    launch();
    prepare(75);
    order(ACT_WARRANT,HOME_PIT);
    order(ACT_ASSIGN,CITY_COUNCIL*8u+1u);
    assert(R.trial_permit[HOME_PIT]==PERMIT_REVIEW);
    order(ACT_ASSIGN,1);
    assert(R.trial_permit[HOME_PIT]==PERMIT_REVIEW);
    order(ACT_WARRANT,HOME_PIT);
    R.officer[0].dead=UNREPORTED;
    Holding *h=&R.site[HOME_PIT];
    h->letter=h->known;
    h->letter.incident=EV_KILLED;
    h->letter.officer=0;
    h->letter.charge=1;
    h->due=1;
    west(0);
    uint16_t cash=R.cash;
    trial_stewards();
    assert(R.trial_permit[HOME_PIT]==1u && h->officer==1u && R.cash==cash);
    U.page=PG_REPORT; U.leaf=1; U.ref=HOME_PIT;
    page_build();
    assert(strstr(U.line[7],"signed") && !campaign_east_drill());
    campaign_deliver(HOME_PIT);
    page_build();
    assert(strstr(U.line[7],"review") && R.officer[0].dead==DEAD && !h->officer);
    assert(R.trial_permit[HOME_PIT]==PERMIT_REVIEW && R.cash==cash);
    assert(!campaign_east_drill() && campaign_act(ACT_WARRANT,HOME_PIT)==NO_OFFICER);
    puts("PASS transfer and unreported loss revoke personal authority");
}

static void owner_attention(void)
{
    launch();
    prepare(65);
    order(ACT_WARRANT,HOME_PIT);
    west(0);
    mine_sim.lift.hp=0;
    U.page=PG_WORKS; U.ref=U.leaf=0;
    page_build();
    assert(strstr(U.line[8],"awaits service") && !R.site[HOME_PIT].fault);
    unsigned spent=R.expenses;
    order(ACT_WAIT,1);
    assert(R.site[HOME_PIT].fault==BELT && R.trial_permit[HOME_PIT]==1u);
    assert(!campaign_east_drill() && R.expenses==spent);
    order(ACT_REPAIR,HOME_PIT);
    assert(mine_sim.lift.hp && R.act_cost && R.trial_permit[HOME_PIT]==1u);
    spent=R.expenses;
    order(ACT_WAIT,1);
    assert(R.trial_permit[HOME_PIT]==PERMIT_DONE && campaign_east_drill());
    assert(R.expenses==spent+PRICE);

    launch();
    prepare(100);
    order(ACT_WARRANT,HOME_PIT);
    /* The owner moves the usual recovery offer by sinking and tunnelling
     * a new pad below the original one. The permit stays at its survey. */
    order(ACT_DEPOSIT,HOME_PIT);
    order(ACT_DEPOSIT,HOME_PIT);
    assert(sim_build(SHAFT_X,Y,B_SINK)==P_OK);
    assert(sim_build(SHAFT_X+1u,Y+2u,B_TUNNEL)==P_OK);
    assert(world_recovery_y()==Y+2u && world_ore_remaining(WORLD_BACKUP_DRILL_X,Y+2u));
    west(12);
    spent=R.expenses;
    trial_stewards();
    assert(R.trial_permit[HOME_PIT]==PERMIT_REVIEW && R.expenses==spent);
    assert(!world_is_gallery_pad(SHAFT_X+1u,Y) && !campaign_east_drill());
    puts("PASS paid service releases a hold and a shifted recovery face needs a fresh owner order");
}

static void remote(uint8_t blocked)
{
    launch();
    prepare(campaign_price(RED_PIT)+65u);
    west(48);
    order(ACT_WARRANT,HOME_PIT);
    order(ACT_TRAVEL,R.posts[RED_PIT]);
    order(ACT_BUY,RED_PIT);
    assert(R.active==RED_PIT && R.where==RED_PIT && R.trial_permit[HOME_PIT]==1u);
    campaign_detail(RED_PIT);
    for (unsigned i=0;i<36u;++i) sim_tick();
    house_enter();
    assert(mine_sim.extracted>mine_sim.sold);
    PIT(HOME_PIT).terrain[Y+1u][WORLD_START_DRILL_X]=12;
    if (blocked) PIT(HOME_PIT).sim.machine_count=SIM_MACHINE_CAPACITY;
    campaign_archive();
    Claim home=PIT(HOME_PIT),red=PIT(RED_PIT);
    if (blocked) {
        /* Exercise the legal prefix to locate the failure at the last order. */
        campaign_fetch(HOME_PIT);
        mine_sim.cash=PRICE+SIM_CASH_RESERVE;
        assert(sim_build(SHAFT_X+1u,Y,B_TUNNEL)==P_OK);
        assert(sim_build(WORLD_BACKUP_DRILL_X,Y,B_TUNNEL)==P_OK);
        assert(sim_build(SHAFT_X+1u,Y,B_LAMP)==P_OK);
        assert(sim_build(SHAFT_X+1u,Y,B_RAIL)==P_OK);
        assert(sim_build_reason(WORLD_BACKUP_DRILL_X,Y,B_DRILL)==P_LIMIT);
        campaign_fetch(RED_PIT);
    }
    Holding mail=R.site[HOME_PIT];
    assert(mail.due);
    uint16_t cash=R.cash,spent=R.expenses,rng=R.rng,turn=R.turn;
    uint8_t where=R.where,focus=R.focus,place=R.home,act=R.act_cost;
    Album menu=U;
    House house_before=house;
    R.travelling=1;
    trial_stewards();
    assert(R.travelling && R.active==RED_PIT && R.where==where && R.focus==focus && R.home==place);
    assert(R.turn==turn && R.rng==rng && R.act_cost==act);
    assert(!memcmp(&U,&menu,sizeof menu) && !memcmp(&house,&house_before,sizeof house));
    assert(!memcmp(&R.site[HOME_PIT],&mail,sizeof mail));
    campaign_archive();
    assert(!memcmp(&PIT(RED_PIT),&red,sizeof red));
    if (blocked) {
        assert(R.trial_permit[HOME_PIT]==PERMIT_REVIEW && R.cash==cash && R.expenses==spent);
        assert(!memcmp(&PIT(HOME_PIT),&home,sizeof home));
        puts("PASS remote partial placement rolls both pits back without spending or touching mail");
    } else {
        assert(R.trial_permit[HOME_PIT]==PERMIT_DONE && R.cash==cash-PRICE && R.expenses==spent+PRICE);
        assert(PIT(HOME_PIT).sim.machine_count==home.sim.machine_count+1u);
        assert(PIT(HOME_PIT).sim.cash==home.sim.cash && PIT(HOME_PIT).sim.sold==home.sim.sold);
        assert(PIT(HOME_PIT).sim.extracted==home.sim.extracted);
        assert(PIT(HOME_PIT).terrain[Y+1u][WORLD_BACKUP_DRILL_X]==home.terrain[Y+1u][WORLD_BACKUP_DRILL_X]);
        R.travelling=0;
        order(ACT_TRAVEL,R.posts[HOME_PIT]);
        assert(R.active==HOME_PIT && campaign_east_drill());
        puts("PASS a remote shift builds once and preserves the owner's other pit, freight, position and mail");
    }
}

int main(void)
{
    signature();
    boundaries();
    loss();
    owner_attention();
    remote(0);
    remote(1);
    return 0;
}
