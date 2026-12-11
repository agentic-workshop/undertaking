#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "art_assets.h"
#include "fake_gbdk.h"
#include "game.h"
#include "render.h"
#include "settlement.h"
#include "sim_internal.h"
#include "ui.h"
#include "world_internal.h"

static uint8_t pixel(unsigned x, unsigned y)
{
    uint8_t tile = fake_gbdk.bg_tiles[y / 8][x / 8];
    uint8_t attr = fake_gbdk.bg_attributes[y / 8][x / 8];
    const uint8_t *data = attr & 8u ? fake_gbdk.bg_data_bank_1[tile] : fake_gbdk.bg_data[tile];
    unsigned bit = 7u - x % 8u;
    return ((data[(y % 8u) * 2u] >> bit) & 1u) |
           (((data[(y % 8u) * 2u + 1u] >> bit) & 1u) << 1);
}

static void test_working_settlement(void)
{
    uint8_t skyline[5][32];
    uint16_t daylight[4], cycle[4][4];
    unsigned i, y;
    fake_gbdk_reset();
    sim_init(0x51a7);
    ui_init();
    render_init();
    render_frame();
    memcpy(skyline, fake_gbdk.bg_tiles, sizeof skyline);
    memcpy(daylight, fake_gbdk.bg_palettes[ART_P_VIOLET], sizeof daylight);
    assert(settlement_stage == SETTLEMENT_CAMP && pixel(0,25) == 0 && pixel(0,26) == 2);
    ui.scroll = 1;
    render_frame();
    assert(pixel(0,29) == 0 && pixel(0,30) == 2);
    ui.scroll = 0;
    render_frame();
    assert(memcmp(skyline, fake_gbdk.bg_tiles, sizeof skyline) == 0);
    /* The physical sale, then the first research order, transform the town. */
    for (i = 0; mine_sim.sold < 6; ++i) {
        assert(i < 150);
        sim_tick();
        render_frame();
        for (y = WORLD_SURFACE_Y * 8u; y < mine_sim.lift.y * 8u; ++y) {
            assert(pixel(84,y) == 3);
        }
    }
    assert(mine_sim.revenue == SETTLEMENT_WORKSHOP_REVENUE && settlement_stage == SETTLEMENT_CAMP);
    assert(sim_research(SIM_EXTRACTION) == P_OK);
    render_frame();
    assert(settlement_stage == SETTLEMENT_WORKSHOP);
    assert(memcmp(skyline, fake_gbdk.bg_tiles, sizeof skyline) != 0);
    for (i = 0; mine_sim.revenue < SETTLEMENT_TOWN_REVENUE; ++i) {
        assert(i < 600);
        sim_tick();
    }
    assert(sim_research(SIM_GUNNERY) == P_OK);
    render_frame();
    assert(settlement_stage == SETTLEMENT_WORKSHOP);
    assert(sim_build(7, WORLD_SURFACE_Y, B_BOILER) == P_OK);
    render_frame();
    assert(settlement_stage == SETTLEMENT_TOWN);
    for (i = 0; i < 4; ++i) {
        mine_sim.tick = i * SETTLEMENT_LIGHT_TICKS;
        render_frame();
        memcpy(cycle[i], fake_gbdk.bg_palettes[ART_P_VIOLET], sizeof daylight);
        if (i) assert(memcmp(cycle[i], cycle[i-1], sizeof daylight) != 0);
    }
    mine_sim.tick = 4u * SETTLEMENT_LIGHT_TICKS;
    render_frame();
    assert(memcmp(daylight, fake_gbdk.bg_palettes[ART_P_VIOLET], sizeof daylight) == 0);
    ui.scroll = 48;
    render_frame();
    assert(memcmp(fake_gbdk.bg_palettes[ART_P_VIOLET],
                  &mine_bg_palettes[ART_P_VIOLET*4u], sizeof daylight) == 0);
    sim_init(0x51a7);
    ui_init();
    render_frame();
    assert(settlement_stage == SETTLEMENT_CAMP);
    assert(memcmp(skyline, fake_gbdk.bg_tiles, sizeof skyline) == 0);
}

static void test_offscreen_growth(void)
{
    fake_gbdk_reset();
    sim_init(0x51a7u);
    ui_init();
    render_init();
    render_frame();
    assert(settlement_stage == SETTLEMENT_CAMP);
    assert(sim_research(SIM_HAULAGE) == P_OK);
    render_frame();
    assert(settlement_stage == SETTLEMENT_CAMP);

    ui.scroll = 48u;
    render_frame();
    while (mine_sim.revenue < SETTLEMENT_TOWN_REVENUE) {
        assert(mine_sim.tick < 500u);
        sim_tick();
        render_frame();
        assert(settlement_stage == SETTLEMENT_CAMP);
    }
    assert(sim_research(SIM_EXTRACTION) == P_OK);
    assert(sim_build(7u, WORLD_SURFACE_Y, B_BOILER) == P_OK);
    render_frame();
    assert(settlement_stage == SETTLEMENT_CAMP);
    ui.scroll = 0;
    render_frame();
    assert(settlement_stage == SETTLEMENT_TOWN);
}

static FakeSprite creature(uint8_t first, uint8_t last)
{
    uint8_t index;
    FakeSprite absent = {0};
    for (index = 0; index < 40u; ++index) {
        FakeSprite sprite = fake_gbdk.sprites[index];
        if (sprite.y && sprite.tile >= first && sprite.tile <= last) return sprite;
    }
    return absent;
}

static void assert_bat_clear(FakeSprite bat)
{
    unsigned x, y;
    const uint8_t *art = fake_gbdk.obj_data[bat.tile];
    for (y = 0; y < 8u; ++y) {
        uint8_t mask = art[y * 2u] | art[y * 2u + 1u];
        for (x = 0; x < 8u; ++x) {
            uint8_t bit = bat.prop & 0x20u ? x : 7u - x;
            if (mask & (1u << bit)) {
                uint8_t col = (bat.x - 8u + x) / 8u;
                uint8_t row = (bat.y - 16u + y) / 8u;
                uint8_t terrain = world_terrain_cells[row][col];
                assert(terrain == WORLD_CELL_SHAFT || terrain == WORLD_CELL_HEADROOM);
            }
        }
    }
}

static void test_continuous_ambient_frames(void)
{
    FakeSprite previous_bird = {0}, previous_bat = {0}, previous_disc = {0};
    unsigned birds = 0, bats = 0, faint = 0, moves = 0, frame;
    uint32_t bg_writes;
    uint16_t initial_light;

    fake_gbdk_reset();
    sim_init(MINE_DEFAULT_SEED);
    ui_init();
    render_init();
    render_frame();
    bg_writes = fake_gbdk.bg_writes;
    initial_light = fake_gbdk.bg_palettes[ART_P_VIOLET][0];
    for (frame = 0; frame <= 3u * MINE_FRAMES_PER_TICK * SETTLEMENT_LIGHT_TICKS; ++frame) {
        FakeSprite bird, bat, disc;
        mine_sim.tick = frame / MINE_FRAMES_PER_TICK;
        render_ambient(frame % MINE_FRAMES_PER_TICK);
        assert(fake_gbdk.bg_writes == bg_writes);
        bird = creature(ART_S_ROOK0, ART_S_ROOK1);
        bat = creature(ART_S_BAT0, ART_S_BAT1);
        disc = creature(SETTLEMENT_SUN, SETTLEMENT_MOON);
        if (!bat.y) {
            bat = creature(SETTLEMENT_BAT_FAINT0, SETTLEMENT_BAT_FAINT0 + 1u);
            faint += bat.y != 0;
        }
        if (frame <= 300u) {
            birds += bird.y != 0;
            bats += bat.y != 0;
            if (!frame || frame == 300u) assert(!bird.y && !bat.y);
        }
        if (previous_bird.y && bird.y) {
            int dx = (int)bird.x - previous_bird.x;
            assert(-1 <= dx && dx <= 1);
        }
        if (bat.y) {
            assert_bat_clear(bat);
            if (previous_bat.y) {
                int dx = (int)bat.x - previous_bat.x;
                int dy = (int)bat.y - previous_bat.y;
                assert(-1 <= dx && dx <= 1 && -1 <= dy && dy <= 1);
            }
        }
        if (disc.y && previous_disc.y && disc.tile == previous_disc.tile) {
            assert(disc.x - previous_disc.x <= 1 && disc.x >= previous_disc.x);
            moves += disc.x != previous_disc.x;
        }
        previous_bird = bird;
        previous_bat = bat;
        previous_disc = disc;
    }
    assert(birds > 150u && bats > 50u && faint > 10u && moves > 200u);
    assert(fake_gbdk.bg_palettes[ART_P_VIOLET][0] != initial_light);
    mine_sim.tick = 4u * SETTLEMENT_LIGHT_TICKS;
    render_ambient(0);
    assert(fake_gbdk.bg_palettes[ART_P_VIOLET][0] == initial_light);
}

int main(void)
{
    test_working_settlement();
    test_offscreen_growth();
    test_continuous_ambient_frames();
    puts("Camp, workshop, town, parallax, cage cable, day cycle, continuous wildlife and reset passed.");
    return 0;
}
