#include <string.h>
#include "settlement.h"
#include "settlement_art.h"
#include "art_assets.h"
#include "hal.h"

#define RGB5(r,g,b) ((uint16_t)(r) | ((uint16_t)(g) << 5) | ((uint16_t)(b) << 10))
enum { SKY_CELLS = WORLD_W * (WORLD_SURFACE_Y + 1u), SUBSURFACE = WORLD_SURFACE_Y + 1u };
uint8_t settlement_stage;
static uint8_t camera, daylight, buildings, layout[SKY_CELLS];
/* Violet is needed for the deepest rock only. Borrow its four entries while the
 * surface is visible. Celestial light never changes the underground materials. */
static const uint16_t sky_light[][4] = {
    { RGB5(4,5,6), RGB5(22,23,21), RGB5(12,14,14), RGB5(31,26,17) },
    { RGB5(4,4,6), RGB5(27,18,14), RGB5(14,11,13), RGB5(31,24,15) },
    { RGB5(2,3,5), RGB5(6,8,13), RGB5(9,10,14), RGB5(28,23,14) },
    { RGB5(4,5,7), RGB5(18,17,22), RGB5(11,12,16), RGB5(31,25,18) }
};
/* Sun, setting disc, crescent and rising disc, drawn in clear sky only.
 * Signed bank-zero slots 128 through 131 are above the live object patterns. */
enum { CELESTIAL_FIRST = 128u };
static const uint8_t celestial[4][16] = {
    { 255,0,255,0,255,24,255,60,255,60,255,24,255,0,255,0 },
    { 255,0,255,0,255,0,255,24,255,60,255,60,255,0,255,126 },
    { 255,0,255,12,255,24,255,48,255,48,255,57,255,30,255,0 },
    { 255,0,255,0,255,0,255,24,255,60,255,60,255,0,255,60 }
};
static const uint8_t celestial_column[] = { 5u, 16u, 13u, 1u };

static uint8_t growth(const SimState *sim)
{
    uint8_t i, boilers = 0;
    if (!sim->tech || sim->revenue < SETTLEMENT_WORKSHOP_REVENUE) return SETTLEMENT_CAMP;
    if (sim->revenue >= SETTLEMENT_TOWN_REVENUE && (sim->tech & (sim->tech - 1u))) {
        for (i = 0; i < sim->machine_count; ++i) {
            if (sim->machines[i].kind == B_BOILER && ++boilers == SETTLEMENT_TOWN_BOILERS) return SETTLEMENT_TOWN;
        }
    }
    return SETTLEMENT_WORKSHOP;
}

/* Slots 160..255 are above the HUD, 106..127 follow the compact panel,
 * 8..15 follow the foxfire tile. The remaining patterns use free bank-zero BG. */
static void load_art(const SettlementArt *art)
{
    hal_panel_tiles(160, 96, art->ink);
    hal_panel_tiles(106, 22, art->ink + 96u * 16u);
    hal_panel_tiles(8, 8, art->ink + 118u * 16u);
    hal_extra_bg(ART_BG_COUNT, art->count - 126u, art->ink + 126u * 16u);
}

uint8_t settlement_update(const SimState *sim, uint8_t scroll, uint8_t reset) MINE_BANKED
{
    uint8_t light = (sim->tick / SETTLEMENT_LIGHT_TICKS) & 3u;
    uint8_t stage = settlement_stage;
    uint8_t sky_changed = daylight != light;
    const SettlementArt *art;
    if (scroll >= SUBSURFACE) {
        uint8_t restore = camera != SUBSURFACE || reset;
        camera = SUBSURFACE;
        return restore ? YARD_RESTORE_PALETTE : 0u;
    }
    if (reset || stage < SETTLEMENT_TOWN) {
        /* Income and research are monotone over a shift. Skip the machine scan
         * after the town has been built. Restarting recomputes the camp. */
        stage = growth(sim);
    }
    if (reset || camera == SUBSURFACE || daylight != light) {
        hal_sky_palette(sky_light[light]);
        daylight = light;
    }
    art = &settlement_art[stage];
    if (reset == 2u) hal_extra_bg(CELESTIAL_FIRST, 4u, &celestial[0][0]);
    if (reset == 2u || !buildings || stage != settlement_stage) {
        load_art(art);
        buildings = 1;
    } else if (!reset && camera == scroll) {
        return sky_changed ? YARD_SKY : 0u;
    }
    settlement_stage = stage;
    camera = scroll;
    memcpy(layout, art->layout, SKY_CELLS);
    if (scroll) {
        const uint8_t *change = art->relief[scroll - 1u];
        while (*change != 255u) {
            layout[change[0]] = change[1];
            change += 2;
        }
    }
    return 1;
}

void settlement_row(uint8_t y, uint8_t *tiles, uint8_t *attrs) MINE_BANKED
{
    uint8_t x;
    const uint8_t *source = &layout[y * WORLD_W];
    for (x = 0; x < WORLD_W; ++x) {
        uint8_t id = source[x];
        attrs[x] = ART_P_VIOLET | 8u;
        if (id < 96u) tiles[x] = 160u + id;
        else if (id < 118u) tiles[x] = 106u + id - 96u;
        else if (id < 126u) tiles[x] = 8u + id - 118u;
        else {
            attrs[x] = ART_P_VIOLET;
            tiles[x] = ART_BG_COUNT + id - 126u;
        }
    }
    if (!y) {
        x = celestial_column[daylight];
        tiles[x] = CELESTIAL_FIRST + daylight;
        attrs[x] = ART_P_VIOLET;
    }
}
