#include <assert.h>
#include <stdio.h>
#include "voices.c"

SimState mine_sim;
MineUi ui;
MineZoomRequest mine_zoom_request;
uint8_t hours_field_posts[3], hours_field_pay, payroll_timer, wages_owed;
static uint8_t test_fuel, test_lit, test_ore, test_pose;
static uint8_t test_windup, test_pit;

uint8_t hours_beast_windup(const SimEnemy *enemy) { (void)enemy; return test_windup; }
uint8_t hours_fuel_stock(void) { return test_fuel; }
uint8_t hours_field_active(void) { return test_pit; }
bool world_is_lit(uint8_t x, uint8_t y) { (void)x; (void)y; return test_lit; }
uint8_t world_ore_remaining(uint8_t x, uint8_t y) { (void)x; (void)y; return test_ore; }
uint8_t hours_response_pose(uint8_t station) { (void)station; return test_pose; }

static void start(void)
{
    voices_clear();
    memset(&mine_sim, 0, sizeof mine_sim);
    memset(hours_field_posts, 0, sizeof hours_field_posts);
    memset(&ui, 0, sizeof ui);
    mine_zoom_request.scale = MINE_ZOOM_1X;
    mine_sim.machine_count = 1;
    mine_sim.cash = 44;
    mine_sim.power = 8;
    mine_sim.demand = 2;
    mine_sim.steam_service = mine_sim.labour_service = 1;
    mine_sim.machines[0] = (SimMachine){.x=7, .y=8, .kind=B_DRILL, .hp=12, .max_hp=12,
                                         .phase=MINE_DRILL_RUNNING};
    hours_field_posts[0] = 1;
    hours_field_pay = 4;
    payroll_timer = 20;
    wages_owed = 0;
    test_fuel = 10;
    test_ore = test_lit = 1;
    test_pose = test_windup = test_pit = 0;
    voices_tick(1);
}

static void advance(uint8_t ticks)
{
    while (ticks--) {
        ++mine_sim.tick;
        voices_tick(1);
    }
}

static void expect(uint8_t group)
{
    uint8_t start = voice_lines[group][0];
    uint8_t end = start + voice_lines[group][1];
    if (VOICE.line < start || VOICE.line >= end)
        fprintf(stderr, "tick %u group %u expects [%u,%u), saw %u\n",
                mine_sim.tick, group, start, end, VOICE.line);
    assert(VOICE.line >= start && VOICE.line < end);
}

static void nearby(uint8_t kind)
{
    mine_sim.enemies[0] = (SimEnemy){.x=8, .y=8, .kind=kind, .hp=5,
                                       .phase=MINE_THREAT_ADVANCING};
}

int main(void)
{
    start();
    advance(VOICE_WELCOME);
    expect(VOICE_ROUTINE_CUT);
    uint8_t first_line = VOICE.line;
    advance(VOICE_TICKS + VOICE_BREATH);
    expect(VOICE_ROUTINE_CUT);
    assert(first_line != VOICE.line);
    ++mine_sim.sold;
    advance(VOICE_TICKS);
    expect(VOICE_SALE);
    ui.scroll = 9;
    assert(voices_tick(1) && !VOICE.line);
    ui.scroll = 0;
    advance(VOICE_TICKS + VOICE_BREATH);
    expect(VOICE_ROUTINE_CUT);
    hours_field_posts[0] = 0;
    assert(voices_tick(1) && !VOICE.line);
    advance(24);
    assert(!VOICE.line);

    start();
    mine_sim.machines[0].kind = B_TURRET;
    mine_sim.machines[0].phase = MINE_DEFENCE_DOWN;
    advance(VOICE_WELCOME);
    expect(VOICE_ROUTINE_WATCH);
    uint8_t watch_line = VOICE.line;
    voices_tick(0);
    voices_resume();
    voices_tick(1);
    assert(VOICE.line == watch_line);
    test_pit = 1;
    voices_resume();
    assert(!VOICE.line);
    advance(VOICE_WELCOME + 1u);
    expect(VOICE_ROUTINE_WATCH);
    ++mine_sim.tick;
    assert(voices_tick(0) && !VOICE.line);
    advance(VOICE_WELCOME + 1u);
    expect(VOICE_ROUTINE_WATCH);
    mine_sim.tick += 30;
    assert(voices_tick(1) && !VOICE.line);
    advance(VOICE_WELCOME);
    expect(VOICE_ROUTINE_WATCH);
    ++mine_sim.machines[0].x;
    assert(voices_tick(1) && !VOICE.line);

    start();
    mine_zoom_request = (MineZoomRequest){.scale=MINE_ZOOM_3X, .x_tiles=11, .y_tiles=19};
    advance(VOICE_WELCOME);
    expect(VOICE_ROUTINE_CUT);
    mine_zoom_request.x_tiles = 24;
    assert(voices_tick(1) && !VOICE.line);

    start();
    mine_sim.cash = 1;
    mine_sim.debt = 2;
    advance(VOICE_WELCOME);
    expect(VOICE_CASH_LOW);
    start();
    wages_owed = 1;
    advance(VOICE_WELCOME);
    expect(VOICE_PAY_DUE);
    start();
    test_fuel = 2;
    advance(VOICE_WELCOME);
    expect(VOICE_FUEL_LOW);
    start();
    mine_sim.machines[0].hp -= 2;
    advance(VOICE_WELCOME);
    expect(VOICE_DAMAGE);
    start();
    mine_sim.machines[0].ore = SIM_DRILL_BUFFER;
    advance(VOICE_WELCOME);
    expect(VOICE_HAUL_STALLED);
    start();
    test_lit = 0;
    advance(VOICE_WELCOME);
    expect(VOICE_LIGHT_LOW);

    const uint8_t groups[] = {
        VOICE_FUNGUS, VOICE_VINE, VOICE_OOZE, VOICE_BELL_MITE,
        VOICE_FLINTBACK, VOICE_GIANT_FUNGUS, VOICE_GIANT_OOZE
    };
    for (uint8_t i = 0; i < sizeof groups; ++i) {
        start();
        nearby(i + SIM_THREAT_FUNGUS);
        advance(1);
        expect(groups[i]);
        assert(VOICE.station == 0 && VOICE.x == 7 && VOICE.y == 8);
    }

    start();
    nearby(SIM_THREAT_GIANT_FUNGUS);
    test_windup = 1;
    advance(1);
    expect(VOICE_GIANT_WINDUP);
    test_windup = 0;
    advance(3);
    test_pose = HOURS_RESPONSE_FLASH;
    advance(1);
    expect(VOICE_STRIKE);
    mine_sim.enemies[0].hp = 0;
    mine_sim.enemies[0].phase = MINE_THREAT_DESTROYED;
    test_pose = HOURS_RESPONSE_RETURN;
    advance(VOICE_TICKS);
    expect(VOICE_AFTER_FIGHT);

    start();
    mine_sim.machine_count = 2;
    hours_field_posts[0] = 3;
    mine_sim.machines[1] = mine_sim.machines[0];
    mine_sim.machines[1].x = 9;
    mine_sim.machines[1].phase = MINE_DRILL_NO_POWER;
    voices_tick(1);
    advance(VOICE_WELCOME);
    expect(VOICE_ROUTINE_CUT);
    assert(VOICE.station == 0);
    advance(VOICE_TICKS + VOICE_BREATH);
    expect(VOICE_STOPPED);
    assert(VOICE.station == 1);
    advance(VOICE_TICKS + VOICE_BREATH);
    expect(VOICE_ROUTINE_CUT);
    assert(VOICE.station == 0);

    puts("Passed work, variety, sale, cash, payroll, coal, damage, haulage, lighting, "
         "seven contacts, shove, strike, relief, speaker rotation and stale-line cases.");
}
