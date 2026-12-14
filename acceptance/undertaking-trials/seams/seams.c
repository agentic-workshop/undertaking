#include "album.h"
#include "journal.c"
#include "ui.h"
#include <assert.h>
#include <stdio.h>

Album album;

typedef struct {
    SimState sim;
    House lender;
    uint16_t rng;
} Opening;

static Opening observe(void)
{
    return (Opening){mine_sim,house,R.rng};
}

static void equal(Opening a,Opening b)
{
    assert(!memcmp(&a.sim,&b.sim,sizeof a.sim));
    assert(!memcmp(&a.lender,&b.lender,sizeof a.lender));
    assert(a.rng==b.rng);
}

static Opening launch(uint16_t seed,uint8_t rules)
{
    sim_init(seed);
    house_reset();
    R.trial_rules=rules;
    trial_set_pace();
    house_act(UI_A);
    for (unsigned n=0;n<H_FIRST_BREAK+16u && house.page==H_TOWN;++n) house_tick();
    assert(house.page==H_DISPATCH && house.incident==H_FIRST_BREAK && !mine_sim.lift.hp);
    Opening accident=observe();
    house_act(UI_A);
    house_act(UI_UP);
    house_act(UI_A);
    house_act(UI_DOWN);
    house_act(UI_A);
    assert(house.page==H_OFFER && house.offer==GROWTH_NOTE);
    house_act(UI_A);
    house_act(UI_A);
    assert(house.page==H_FIELD && house.loan==GROWTH_NOTE);
    assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y)==P_OK);
    assert(R.ready && R.looking && R.site[HOME_PIT].owned && !mine_sim.sold);
    return accident;
}

static void order(uint8_t code,uint8_t arg)
{
    uint8_t result=campaign_act(code,arg);
    if (result) fprintf(stderr,"order %u/%u refused as %u\n",code,arg,result);
    assert(result==OKAY);
}

static void first_truck(void)
{
    for (unsigned ticks=0;!mine_sim.sold && ticks<128u;++ticks) sim_tick();
    assert(mine_sim.sold && mine_sim.truck_away && !mine_sim.truck_load);
}

static const SimMachine *west_drill(void)
{
    return sim_machine_at(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y);
}

/* Verify the actual last running timer value before an extraction pulse. */
static void pulse(uint8_t period,uint8_t units)
{
    unsigned start=mine_sim.extracted;
    for (unsigned i=0;i<160u;++i) {
        uint8_t timer=west_drill()->timer;
        sim_tick();
        if (mine_sim.extracted==start) continue;
        assert(mine_sim.extracted-start==units && timer+1u==period);
        return;
    }
    assert(!"expected a drill pulse");
}

static void compare_stock(uint8_t initial[WORLD_H][WORLD_W])
{
    for (unsigned y=0;y<WORLD_H;++y) for (unsigned x=0;x<WORLD_W;++x) {
        unsigned n=initial[y][x];
        if (n && n<WORLD_CELL_FLOOR &&
            ((y==WORLD_FIRST_LEVEL_Y+1u && x==WORLD_START_DRILL_X) ||
             (x==WORLD_BACKUP_DRILL_X && y>=WORLD_FIRST_LEVEL_Y+1u &&
              y<=WORLD_FIRST_LEVEL_Y+3u))) {
            n+=n/2u;
            if (n>=WORLD_CELL_FLOOR) n=WORLD_CELL_FLOOR-1u;
        }
        assert(world_terrain_cells[y][x]==n);
    }
}

typedef struct {
    unsigned ore[PITS];
    unsigned money;
} Balance;

static Balance balance(void)
{
    Balance a={{0},R.cash+house.paid};
    unsigned sold=0;
    for (unsigned i=0;i<PITS;++i) {
        const Holding *h=&R.site[i];
        if (!h->owned) continue;
        const SimState *s=i==R.active ? &mine_sim : &K[i].sim;
        uint8_t (*terrain)[WORLD_W]=i==R.active ? world_terrain_cells : K[i].terrain;
        unsigned cargo=s->lift.load+s->crane_load+s->truck_load;
        for (unsigned c=0;c<SIM_CART_COUNT;++c) cargo+=s->carts[c].load;
        for (unsigned m=0;m<s->machine_count;++m) cargo+=s->machines[m].ore;
        assert(s->extracted==s->sold+cargo && s->revenue==h->earned);
        for (unsigned y=0;y<WORLD_H;++y) for (unsigned x=0;x<WORLD_W;++x)
            if (terrain[y][x]<WORLD_CELL_FLOOR) a.ore[i]+=terrain[y][x];
        a.ore[i]+=s->extracted;
        a.money+=s->cash+h->bag+h->remitted+s->spent+s->fuel_paid+s->wages_paid-s->revenue;
        sold+=s->sold;
    }
    assert(sold==R.extracted && R.cash+R.expenses==R.receipts);
    return a;
}

static void conserved(Balance a)
{
    Balance b=balance();
    for (unsigned i=0;i<PITS;++i) assert(a.ore[i]==b.ore[i]);
    assert(a.money==b.money);
}

static void opening_and_field(void)
{
    const uint16_t seeds[]={0x51a7,0xec1c,0xfd10,0x0045,0x66d5,0x0000,0xffff};
    for (unsigned i=0;i<sizeof seeds/sizeof *seeds;++i) {
        Opening accident=launch(seeds[i],0), repaired=observe();
        uint8_t terrain[WORLD_H][WORLD_W];
        memcpy(terrain,world_terrain_cells,sizeof terrain);
        first_truck();
        Opening loaded=observe();
        pulse(18,2);
        equal(launch(seeds[i],T_SEAMS),accident);
        equal(observe(),repaired);
        compare_stock(terrain);
        first_truck();
        equal(observe(),loaded);
        house_enter();
        Balance stock=balance();
        campaign_detail(HOME_PIT);
        pulse(27,2);
        unsigned extracted=mine_sim.extracted;
        uint8_t timer=west_drill()->timer;
        for (unsigned n=0;n<32u;++n) sim_tick_with_services(0,0,0);
        assert(mine_sim.extracted==extracted && west_drill()->timer==timer);
        pulse(27,2);
        house_enter();
        conserved(stock);
    }
    puts("PASS 7 paired real accidents and first trucks, 18/27 ticks per pulse, utility stop and freight audit");
}

static unsigned drain(uint8_t rules)
{
    launch(0x51a7,rules);
    unsigned deposit=world_ore_remaining(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y)+mine_sim.extracted;
    for (unsigned n=0;n<1800u && mine_sim.sold<deposit;++n) {
        if (mine_sim.lift.hp<=mine_sim.lift.max_hp/3u)
            assert(sim_repair(SHAFT_X,WORLD_SURFACE_Y)==P_OK);
        for (unsigned i=0;i<mine_sim.machine_count;++i) {
            const SimMachine *m=&mine_sim.machines[i];
            if (m->hp<=m->max_hp/3u) assert(sim_repair(m->x,m->y)==P_OK);
        }
        sim_tick();
    }
    assert(deposit==(rules ? 71u : 48u) && mine_sim.sold==deposit);
    assert(mine_sim.extracted==mine_sim.sold && !world_ore_remaining(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y));
    return mine_sim.tick;
}

static void desk_and_heavy(uint8_t rules)
{
    launch(0x51a7,rules);
    house_enter();
    campaign_gain(200);
    Balance stock=balance();
    order(ACT_WAIT,1);
    assert(mine_sim.sold==3u && mine_sim.revenue==15u && !mine_sim.truck_away);
    order(ACT_WAIT,1);
    assert(R.site[HOME_PIT].units==(rules ? 2u : 3u));
    conserved(stock);
    /* Fixture injects a snapped belt. The normal paid repair must reopen production. */
    mine_sim.lift.hp=0;
    unsigned sold=mine_sim.sold;
    order(ACT_WAIT,1);
    assert(R.site[HOME_PIT].fault==BELT && mine_sim.sold==sold);
    order(ACT_REPAIR,HOME_PIT);
    order(ACT_DEPOSIT,HOME_PIT);
    order(ACT_DEPOSIT,HOME_PIT);
    order(ACT_DEPOSIT,HOME_PIT);
    order(ACT_UPGRADE,HOME_PIT);
    order(ACT_UPGRADE,HOME_PIT);
    campaign_detail(HOME_PIT);
    assert(sim_research(SIM_EXTRACTION)==P_OK);
    assert(sim_build(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y,B_HEAVY_DRILL)==P_OK);
    /* The first sale came from the crew, so field already uses mature speed. */
    pulse(rules ? 21u : 14u,3);
    house_enter();
    stock=balance();
    order(ACT_WAIT,1);
    assert(R.site[HOME_PIT].units==(rules ? 3u : 5u));
    conserved(stock);
}

static void found(uint8_t pit)
{
    /* Isolate the lease generator from travel and prior-pit production. */
    R.site[pit].owned=1;
    R.site[pit].timer=9;
    campaign_new_pit(pit);
}

static void shafts(void)
{
    uint8_t initial[PITS][WORLD_H][WORLD_W];
    launch(0x51a7,0);
    house_enter();
    for (uint8_t pit=RED_PIT;pit<PITS;++pit) {
        found(pit);
        memcpy(initial[pit],world_terrain_cells,sizeof initial[pit]);
    }
    launch(0x51a7,T_SEAMS);
    first_truck();
    house_enter();
    for (uint8_t pit=RED_PIT;pit<PITS;++pit) {
        uint16_t rng=R.rng;
        found(pit);
        compare_stock(initial[pit]);
        assert(R.rng==rng && !mine_sim.sold);
    }
    campaign_detail(DEEP_PIT);
    pulse(18u,2);
    house_enter();
    Balance stock=balance();
    order(ACT_WAIT,1);
    assert(R.site[HOME_PIT].units==2u);
    assert(R.site[RED_PIT].units==3u && R.site[DEEP_PIT].units==3u);
    order(ACT_WAIT,1);
    assert(R.site[RED_PIT].units==2u && R.site[DEEP_PIT].units==2u);
    conserved(stock);
    campaign_archive();
    Claim after[PITS];
    memcpy(after,K,sizeof after);
    for (unsigned n=0;n<3;++n) for (uint8_t pit=0;pit<PITS;++pit) {
        campaign_detail(pit);
        house_enter();
        campaign_archive();
        assert(!memcmp(&K[pit],&after[pit],sizeof(Claim)));
    }
    conserved(stock);
    puts("PASS 3 pits switch independently, keep finite stocks and preserve states across 9 swaps");
}

static void import_old(uint8_t version)
{
    memset(storage,0,sizeof storage);
    campaign_files();
    launch(0x51a7,0);
    first_truck();
    house_enter();
    found(RED_PIT);
    found(DEEP_PIT);
    order(ACT_WAIT,1);
    assert(campaign_save()==OKAY && campaign_slot()==1);
    Claim original[PITS];
    memcpy(original,K,sizeof original);
    uint8_t *data=PAGE(1);
    volatile uint8_t *header=META(1);
    uint16_t prefix=version==4 ? LEGACY_BYTES : offsetof(Realm,trial_rules);
    uint16_t end=word(header+10)-sizeof(Realm)+prefix;
    memmove(data+prefix,data+sizeof(Realm),end-prefix);
    header[2]=version;
    header[10]=end;
    header[11]=end>>8;
    uint16_t sum=crc(data,end,0xffffu);
    sum=crc(data+LIMIT+7,6,sum^header[3]^(version==4 ? 0u : version));
    header[5]=sum;
    header[6]=sum>>8;
    sim_init(0xffff);
    house_reset();
    campaign_files();
    assert(campaign_restore()==OKAY && trial_imported() && !R.trial_rules);
    R.trial_rules=T_SEAMS;
    trial_set_pace();
    assert(!memcmp(original,K,sizeof original));
    for (uint8_t pit=0;pit<PITS;++pit) {
        campaign_detail(pit);
        assert(!memcmp(world_terrain_cells,original[pit].terrain,sizeof world_terrain_cells));
        assert(!memcmp(&mine_sim,&original[pit].sim,sizeof mine_sim));
        house_enter();
    }
    order(ACT_WAIT,1);
    for (uint8_t pit=0;pit<PITS;++pit) assert(R.site[pit].units==2u);
    printf("PASS v%u import preserves all three archived claims and slows existing production\n",version);
}

static void bounded(void)
{
    sim_init(0x51a7);
    house_reset();
    R.trial_rules=T_SEAMS;
    world_terrain_cells[9][WORLD_START_DRILL_X]=91;
    world_terrain_cells[9][WORLD_BACKUP_DRILL_X]=0;
    world_terrain_cells[10][WORLD_BACKUP_DRILL_X]=WORLD_CELL_SHAFT;
    world_terrain_cells[11][WORLD_BACKUP_DRILL_X]=63;
    campaign_ready();
    campaign_ready();
    assert(world_terrain_cells[9][WORLD_START_DRILL_X]==127);
    assert(world_terrain_cells[9][WORLD_BACKUP_DRILL_X]==0);
    assert(world_terrain_cells[10][WORLD_BACKUP_DRILL_X]==WORLD_CELL_SHAFT);
    assert(world_terrain_cells[11][WORLD_BACKUP_DRILL_X]==94);
    puts("PASS saturation, empty and non-ore cells, and one founding extension");
}

int main(void)
{
    opening_and_field();
    unsigned steady=drain(0), mature=drain(T_SEAMS);
    assert(mature>steady);
    printf("PASS serviced West ends at tick %u with 48 sold, and at tick %u with 71 sold\n",steady,mature);
    desk_and_heavy(0);
    desk_and_heavy(T_SEAMS);
    puts("PASS 3-unit first desk run, later 3/2 and heavy 5/3, 14/21 ticks, and paid belt repair");
    shafts();
    import_old(4);
    import_old(5);
    bounded();
    return 0;
}
