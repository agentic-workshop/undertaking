#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "art_assets.h"
#include "fake_gbdk.h"
#include "render.h"
#include "settlement.h"
#include "sim_internal.h"
#include "ui.h"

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
    assert(settlement_stage == SETTLEMENT_CAMP && pixel(0,25) == 1 && pixel(0,26) == 2);
    ui.scroll = 1;
    render_frame();
    assert(pixel(0,29) == 1 && pixel(0,30) == 2);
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

int main(void)
{
    test_working_settlement();
    test_offscreen_growth();
    puts("Paid camp, workshop and town, direct offscreen growth, ridge parallax, cage cable, day cycle and reset passed.");
    return 0;
}
