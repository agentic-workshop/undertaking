#include <string.h>
#include "settlement.h"
#include "settlement_art.h"
#include "art_assets.h"
#include "game.h"
#include "hal.h"

enum {
    SKY_CELLS = WORLD_W * (WORLD_SURFACE_Y + 1u),
    SUBSURFACE = WORLD_SURFACE_Y + 1u,
    LIGHT_FRAMES = SETTLEMENT_LIGHT_TICKS * MINE_FRAMES_PER_TICK,
    ARC_FRAMES = LIGHT_FRAMES * 2u
};
uint8_t settlement_stage;
static uint8_t camera, buildings, layout[SKY_CELLS];
static uint8_t sky_step, detail_step;

uint8_t settlement_stage_for(const SimState *sim) MINE_BANKED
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

/* Slots 160..255 are above the HUD, 106..127 follow the compact panel.
 * The original yard also borrows 8..15 and free bank-zero BG. The
 * campaign atlas fits in 118 patterns, leaving the moth intact. */
static void load_art(const SettlementArt *art)
{
    hal_panel_tiles(160, 96, art->ink);
#ifdef MINE_CAMPAIGN
    if (art->count > 96u) hal_panel_tiles(106, art->count - 96u, art->ink + 96u * 16u);
#else
    hal_panel_tiles(106, 22, art->ink + 96u * 16u);
    hal_panel_tiles(8, 8, art->ink + 118u * 16u);
    hal_extra_bg(ART_BG_COUNT, art->count - 126u, art->ink + 126u * 16u);
#endif
}

uint8_t settlement_update(const SimState *sim, uint8_t scroll, uint8_t reset) MINE_BANKED
{
    uint8_t stage = settlement_stage;
    const SettlementArt *art;

    if (reset == 2u) {
        hal_extra_obj(SETTLEMENT_SUN, 4u, &settlement_sky_obj_tiles[0][0]);
        hal_obj_palette(SETTLEMENT_SKY_OBJ_PALETTE, settlement_sky_obj_palette);
    }
    if (reset || camera != scroll) settlement_invalidate_light();
#ifdef MINE_CAMPAIGN
    /* A field rebuilt below ground has surrendered these slots to the
     * other camera or a House page. Reload on the first trip to daylight. */
    if (reset == 2u) buildings = 0u;
#endif
    if (scroll >= SUBSURFACE) {
        uint8_t restore = camera != SUBSURFACE || reset;
        camera = SUBSURFACE;
        return restore ? YARD_RESTORE_PALETTE : 0u;
    }
    if (reset || stage < SETTLEMENT_TOWN) {
        /* Income and research are monotone over a shift. Skip the machine scan
         * after the town has been built. Restarting recomputes the camp. */
        stage = settlement_stage_for(sim);
    }
    art = &settlement_art[stage];
    if (reset == 2u || !buildings || stage != settlement_stage) {
        load_art(art);
        buildings = 1;
    } else if (!reset && camera == scroll) {
        return 0u;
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
    return YARD_LAYOUT;
}

static void illuminate(uint8_t phase, uint8_t step, uint8_t band)
{
    const uint16_t *colors = settlement_sky_colors[phase][step];
    const uint16_t *ramp = colors + 3u;
    uint16_t palette[4];
    palette[0] = ramp[band];
    memcpy(palette + 1u, colors, 3u * sizeof *colors);
    hal_sky_frame(palette, ramp);
}

#ifdef MINE_CAMPAIGN
void weather_light(uint8_t district, uint8_t step, uint8_t band) MINE_BANKED;
#endif

static void sky_motion(const SimState *sim, uint8_t subframe, SettlementDisc *disc,
                       uint8_t band, uint8_t *previous_step)
{
    uint8_t time, phase, shade, step, column, distance;
    uint16_t travel;

    disc->tile = 0u;
    disc->x = disc->y = 0;
    if (band >= HAL_SKY_BANDS) return;
    time = (uint8_t)sim->tick;
    phase = time / SETTLEMENT_LIGHT_TICKS;
    travel = (uint16_t)(time & (SETTLEMENT_LIGHT_TICKS - 1u)) * MINE_FRAMES_PER_TICK + subframe;
    shade = travel / (LIGHT_FRAMES / SETTLEMENT_LIGHT_STEPS);
    step = phase * SETTLEMENT_LIGHT_STEPS + shade;
#ifdef MINE_CAMPAIGN
    uint8_t district = (sim->seed >> 14u) ^ 1u;
#endif
    if (*previous_step != step) {
        *previous_step = step;
#ifdef MINE_CAMPAIGN
        /* The other two leases flip different high seed bits. */
        if (district) weather_light(district, step, band);
        else
#endif
            illuminate(phase, shade, band);
    }
    disc->tile = phase == 0u || phase == 3u ? SETTLEMENT_SUN : SETTLEMENT_MOON;
    if (!(phase & 1u)) travel += LIGHT_FRAMES;
    column = travel / (ARC_FRAMES / 160u);
    distance = column < 80u ? 80u - column : column - 80u;
    disc->x = (int16_t)column - 4;
    disc->y = 2u + ((uint16_t)distance * distance >> 8u);
}

void settlement_sky(const SimState *sim, uint8_t subframe, SettlementDisc *disc) MINE_BANKED
{
    sky_motion(sim, subframe, disc, camera * (8u / HAL_SKY_BAND_HEIGHT), &sky_step);
}

uint8_t settlement_zoom_sky(const SimState *sim, uint8_t subframe, uint8_t camera_y,
                            SettlementDisc *disc) MINE_BANKED
{
    uint8_t band = camera_y < SUBSURFACE * 3u
                 ? ((uint8_t)(camera_y * 8u)) / (HAL_SKY_BAND_HEIGHT * 3u) : HAL_SKY_BANDS;
    if (band >= HAL_SKY_BANDS && detail_step != 0xffu) {
        detail_step = 0xffu;
        disc->tile = 0u;
        return 1u;
    }
    sky_motion(sim, subframe, disc, band, &detail_step);
    return 0u;
}

void settlement_invalidate_light(void) MINE_BANKED
{
    sky_step = detail_step = 0xffu;
}

void settlement_row(uint8_t y, uint8_t *tiles, uint8_t *attrs) MINE_BANKED
{
    uint8_t x;
    const uint8_t *source = &layout[y * WORLD_W];
#ifdef MINE_CAMPAIGN
    const uint8_t *colors = settlement_art[settlement_stage].attributes + y * WORLD_W;
#endif
    for (x = 0; x < WORLD_W; ++x) {
        uint8_t id = source[x];
#ifdef MINE_CAMPAIGN
        attrs[x] = colors[x] | 8u;
        tiles[x] = id < 96u ? 160u + id : 106u + id - 96u;
#else
        attrs[x] = ART_P_VIOLET | 8u;
        if (id < 96u) tiles[x] = 160u + id;
        else if (id < 118u) tiles[x] = 106u + id - 96u;
        else if (id < 126u) tiles[x] = 8u + id - 118u;
        else {
            attrs[x] = ART_P_VIOLET;
            tiles[x] = ART_BG_COUNT + id - 126u;
        }
#endif
    }
}
