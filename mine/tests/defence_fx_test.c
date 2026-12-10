#include <assert.h>
#include <stdio.h>

#include "art_assets.h"
#include "fake_gbdk.h"
#include "render.h"
#include "sim_internal.h"
#include "ui.h"

enum { DEFENCE_X = 13, DEFENCE_Y = WORLD_FIRST_LEVEL_Y };

static SimMachine *prepare(uint8_t arc)
{
    const SimState *sim = sim_state();
    uint16_t starting_spent;
    uint8_t x;

    fake_gbdk_reset();
    sim_init(0x51a7);
    while (sim->cash < 160u && sim->tick < 435u) sim_tick();
    assert(sim->cash >= 160u && sim->sold && !sim->wave);
    starting_spent = sim->spent;
    for (x = SHAFT_X + 1u; x <= DEFENCE_X + 1u; ++x) {
        assert(sim_build(x, DEFENCE_Y, B_TUNNEL) == P_OK);
    }
    assert(sim_build(DEFENCE_X, DEFENCE_Y, B_LAMP) == P_OK);
    assert(sim_build(DEFENCE_X, DEFENCE_Y, B_TURRET) == P_OK);
    if (arc) {
        assert(sim_research(SIM_EXTRACTION) == P_OK);
        assert(sim_research(SIM_GUNNERY) == P_OK);
        assert(sim_build(DEFENCE_X, DEFENCE_Y, B_ARC) == P_OK);
    }
    assert(sim->spent > starting_spent);
    ui_init();
    render_init();
    return &mine_sim.machines[mine_sim.machine_count - 1u];
}

static SimEnemy *threat(uint8_t slot, uint8_t x, uint8_t y)
{
    SimEnemy *enemy = &mine_sim.enemies[slot];
    *enemy = (SimEnemy){ .x = x, .y = y, .kind = SIM_THREAT_OOZE,
                        .hp = 12, .phase = MINE_THREAT_ENTERING, .timer = 64 };
    return enemy;
}

static const FakeSprite *sprite_at(uint8_t tile, unsigned x, unsigned y)
{
    for (unsigned i = 0; i < 40; ++i) {
        const FakeSprite *sprite = &fake_gbdk.sprites[i];
        if (sprite->tile == tile && sprite->x == x + 8u && sprite->y == y + 16u) return sprite;
    }
    return NULL;
}

static void attack_and_render(uint8_t arc)
{
    SimMachine *machine = prepare(arc);
    SimEnemy *enemy = threat(0, 10, 10);
    SimEnemy *tie = threat(1, 11, 11);
    uint8_t lift_tile = arc ? ART_S_ARC_LIFT_R : ART_S_TURRET_LIFT_R;
    uint8_t shot_tile = arc ? ART_S_ARC_PULSE0 : ART_S_SHOT0;
    uint8_t damage = arc ? 5 : 2;
    uint8_t cycle = arc ? 8 : 12;
    uint16_t acquired_tick, impact_tick;
    const FakeSprite *effect;

    render_frame();
    assert(sprite_at(arc ? ART_S_ARC_L : ART_S_TURRET_L, 104, 64));
    sim_tick();
    assert(machine->phase == MINE_DEFENCE_RISING && machine->connected == 1);
    acquired_tick = mine_sim.tick;
    assert(enemy->hp == 12 && tie->hp == 12);
    render_frame();
    effect = sprite_at(lift_tile, 104, 64);
    assert(effect && (effect->prop & 0x20u));

    /* An even closer threat does not redirect the already raised turret. */
    threat(2, 12, 8);
    sim_tick();
    assert(machine->phase == MINE_DEFENCE_FIRING && machine->timer == 2);
    render_frame();
    assert(sprite_at(lift_tile + 1, 104, 64));
    effect = sprite_at(shot_tile, 98, 68);
    assert(effect && effect->prop == ((arc ? ART_O_ICE : ART_O_BONE) | 0x60u));
    assert(enemy->hp == 12);

    enemy->y = 9;
    sim_tick();
    assert(machine->phase == MINE_DEFENCE_FIRING && machine->timer == 1);
    render_frame();
    assert(sprite_at(shot_tile + 1, 86, 70));
    if (arc) assert(sprite_at(ART_S_ARC_PULSE0, 92, 68));
    assert(enemy->hp == 12);

    mine_sim.enemies[2] = (SimEnemy){0};
    enemy->phase = MINE_THREAT_ADVANCING;
    enemy->target = 2u; /* The starter drill. */
    enemy->timer = 1;
    sim_tick();
    impact_tick = mine_sim.tick;
    assert(impact_tick == acquired_tick + 3u);
    assert(machine->phase == MINE_DEFENCE_IMPACT);
    assert(machine->connected == ((10u << SIM_DEFENCE_CONTACT_SHIFT) | 1u));
    assert(machine->tier == 9 && enemy->y == 8);
    assert(enemy->hp == 12u - damage && tie->hp == 12);
    render_frame();
    effect = sprite_at(ART_S_SPARK0 + (mine_sim.tick & 1u), 80, 72);
    assert(effect && effect->prop == (arc ? ART_O_ICE : ART_O_BRASS));
    enemy->phase = MINE_THREAT_ENTERING;
    enemy->timer = 64;
    do {
        sim_tick();
        assert(enemy->hp == 12u - damage);
    } while (mine_sim.tick < impact_tick + cycle - 1u);
    sim_tick();
    assert(machine->phase == MINE_DEFENCE_IMPACT && enemy->hp == 12u - damage * 2u);
    printf("%s contact at x10 y9 on tick %u for %u damage. Repeat interval %u.\n",
           arc ? "Arc" : "Basic", impact_tick, damage, cycle);
}

static void cancellations(void)
{
    SimMachine *machine = prepare(0);
    SimEnemy *enemy = threat(0, 10, 9);
    SimEnemy *attacker;
    uint8_t slot = mine_sim.machine_count - 1u;

    sim_tick();
    assert(machine->phase == MINE_DEFENCE_RISING && enemy->hp == 12);
    sim_tick_with_utilities(0, 1);
    assert(machine->phase == MINE_DEFENCE_DOWN && !machine->connected && enemy->hp == 12);
    sim_tick();
    sim_tick();
    assert(machine->phase == MINE_DEFENCE_FIRING && enemy->hp == 12);
    sim_tick_with_utilities(0, 1);
    assert(machine->phase == MINE_DEFENCE_DOWN && !machine->connected && enemy->hp == 12);

    /* A withdrawing threat reaches the mouth before the simulated shot hits. */
    sim_tick();
    sim_tick();
    assert(machine->phase == MINE_DEFENCE_FIRING);
    enemy->x = SHAFT_X;
    enemy->y = world_shaft_bottom();
    enemy->phase = MINE_THREAT_RETREATING;
    sim_tick();
    assert(enemy->phase == MINE_THREAT_IDLE);
    assert(machine->phase == MINE_DEFENCE_DOWN && !machine->connected);
    enemy = threat(0, 10, 9);
    sim_tick();
    assert(machine->phase == MINE_DEFENCE_RISING && enemy->hp == 12);

    /* A different attacker disables the emplacement during the launch tick. */
    machine->hp = 1;
    attacker = threat(1, DEFENCE_X - 1, DEFENCE_Y);
    attacker->phase = MINE_THREAT_ATTACKING;
    attacker->target = slot;
    attacker->timer = 1;
    sim_tick();
    assert(!machine->hp && machine->phase == MINE_DEFENCE_DOWN && !machine->connected);
    assert(enemy->hp == 12 && attacker->hp == 12);
    assert(sim_repair(DEFENCE_X, DEFENCE_Y) == P_OK);
    sim_tick();
    assert(machine->phase == MINE_DEFENCE_RISING && enemy->hp == 12);
}

static void panel_and_crowding(void)
{
    SimMachine *machine = prepare(1);
    uint8_t turret_slot = mine_sim.machine_count - 1u;
    uint8_t lines = 0;

    threat(0, 10, 10);
    sim_tick();
    sim_tick();
    assert(machine->phase == MINE_DEFENCE_FIRING);
    render_frame();
    assert(sprite_at(ART_S_ARC_PULSE0, 98, 68));
    ui_input(UI_SELECT);
    render_frame();
    while (render_animating()) render_frame();
    assert(ui_paused() && machine->phase == MINE_DEFENCE_FIRING);
    assert(!sprite_at(ART_S_ARC_PULSE0, 98, 68));
    ui_input(UI_B);
    render_frame();
    assert(sprite_at(ART_S_ARC_PULSE0, 98, 68));

    /* Existing actors consume the ten results on the projectile's first row. */
    while (mine_sim.machine_count < SIM_MACHINE_CAPACITY) {
        SimMachine *extra = &mine_sim.machines[mine_sim.machine_count++];
        *extra = (SimMachine){ .kind = B_TURRET, .hp = 10, .y = DEFENCE_Y,
                              .x = mine_sim.machine_count % WORLD_W };
    }
    assert(mine_sim.machines[turret_slot].phase == MINE_DEFENCE_FIRING);
    render_frame();
    assert(!sprite_at(ART_S_ARC_PULSE0, 98, 68));
    for (unsigned y = 0; y < 144; ++y) {
        uint8_t active = 0;
        for (unsigned i = 0; i < 40; ++i) {
            const FakeSprite *entry = &fake_gbdk.sprites[i];
            if (entry->x && entry->y <= y + 16u && entry->y > y + 8u) ++active;
        }
        assert(active <= 10);
        if (active == 10) ++lines;
    }
    assert(lines >= 8);
    assert(mine_sim.enemies[0].hp == 12);
}

static void full_oam(void)
{
    uint8_t active = 0;

    prepare(1);
    for (uint8_t i = 0; i < SIM_ENEMY_CAPACITY; ++i) threat(i, 10u, 9u + i);
    for (uint8_t i = 0; i < SIM_CART_COUNT; ++i) {
        mine_sim.carts[i].x = SHAFT_X;
        mine_sim.carts[i].y = WORLD_SURFACE_Y + i;
    }
    mine_sim.crane_load = 2;
    mine_sim.machine_count = SIM_MACHINE_CAPACITY;
    for (uint8_t i = 0; i < SIM_MACHINE_CAPACITY; ++i) {
        SimMachine *machine = &mine_sim.machines[i];
        *machine = (SimMachine){ .kind = B_ARC, .hp = 10, .phase = MINE_DEFENCE_FIRING,
                                .x = i % 9u, .y = 1u + i % 14u,
                                .connected = 1u + i % SIM_ENEMY_CAPACITY, .timer = 1 };
    }
    render_frame();
    for (unsigned i = 0; i < 40; ++i) active += fake_gbdk.sprites[i].x != 0;
    assert(active == 40);
}

static void simultaneous_fire(void)
{
    SimMachine *machine = prepare(0);
    SimEnemy *enemy = threat(0, 11, 8);
    SimMachine *other;
    uint8_t cooldown;

    enemy->hp = 2;
    assert(sim_build(DEFENCE_X + 1, DEFENCE_Y, B_TURRET) == P_OK);
    other = &mine_sim.machines[mine_sim.machine_count - 1u];
    for (unsigned i = 0; i < 3; ++i) sim_tick_with_services(1, 0, 0);
    assert(machine->phase == MINE_DEFENCE_FIRING && other->phase == MINE_DEFENCE_FIRING);
    sim_tick_with_services(1, 0, 0);
    assert(machine->phase == MINE_DEFENCE_IMPACT);
    assert(enemy->phase == MINE_THREAT_DESTROYED);
    assert(other->phase == MINE_DEFENCE_DOWN && !other->connected);
    cooldown = machine->timer;
    sim_tick_with_utilities(0, 0);
    assert(machine->phase == MINE_DEFENCE_DOWN && !machine->connected);
    assert(machine->timer == cooldown);
}

static void slot_reused_at_wave_start(void)
{
    SimMachine *machine = prepare(0);
    SimEnemy *enemy;

    while (mine_sim.tick < 448) sim_tick();
    assert(!mine_sim.wave);
    enemy = threat(0, SHAFT_X, world_shaft_bottom());
    sim_tick();
    assert(machine->phase == MINE_DEFENCE_RISING);
    enemy->phase = MINE_THREAT_RETREATING;
    sim_tick();
    assert(mine_sim.tick == 450 && mine_sim.wave == 1);
    assert(enemy->kind == SIM_THREAT_FUNGUS && enemy->hp == 6);
    assert(machine->phase == MINE_DEFENCE_DOWN && !machine->connected);
    sim_tick();
    assert(machine->phase == MINE_DEFENCE_RISING && enemy->hp == 6);
}

static void replace_turret(uint8_t before, unsigned ticks)
{
    SimMachine *machine = prepare(0);
    SimEnemy *enemy = threat(0, SHAFT_X, DEFENCE_Y);

    assert(sim_research(SIM_EXTRACTION) == P_OK);
    assert(sim_research(SIM_GUNNERY) == P_OK);
    for (unsigned i = 0; i < ticks; ++i) sim_tick();
    assert(machine->phase == before);
    uint8_t hp = enemy->hp;
    assert(sim_build(DEFENCE_X, DEFENCE_Y, B_ARC) == P_OK);
    assert(machine->kind == B_ARC && machine->phase == MINE_DEFENCE_DOWN);
    assert(!machine->connected && !machine->timer);
    sim_tick();
    assert(machine->phase == MINE_DEFENCE_RISING && enemy->hp == hp);
}

int main(void)
{
    attack_and_render(0);
    attack_and_render(1);
    cancellations();
    panel_and_crowding();
    full_oam();
    simultaneous_fire();
    slot_reused_at_wave_start();
    replace_turret(MINE_DEFENCE_FIRING, 2);
    replace_turret(MINE_DEFENCE_IMPACT, 4);
    puts("Defence acquisition, shot travel, impact, cadence, interruptions and OAM limits passed.");
    return 0;
}
