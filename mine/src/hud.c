#include "hud.h"

#include <string.h>

#include "art_assets.h"
#include "hal.h"
#include "render.h"

enum HudMeter {
    HUD_TILL, HUD_EXTRACTED, HUD_CREW, HUD_THREATS,
    HUD_STEAM, HUD_FUEL, HUD_DEPTH, HUD_TRUCK, HUD_METER_COUNT
};

enum {
    /* Signed BG tile IDs 128 and above start at $8800. The panel uses $9000+. */
    HUD_ATTR = ART_P_HUD | 8u,
    HUD_DEBT_X = 1u,
    HUD_THREAT_X = 16u,
    TILE_ROWS = 8u,
    HUD_MAX_PAIRS = 4u,
    HUD_TILL_TILES = ART_HUD_TEXT_FIRST,
    HUD_EXTRACTED_TILES = HUD_TILL_TILES + 3u,
    HUD_CREW_TILES = HUD_EXTRACTED_TILES + 3u,
    HUD_THREAT_TILES = HUD_CREW_TILES + 2u,
    HUD_STEAM_TILES = HUD_THREAT_TILES + 2u,
    HUD_FUEL_TILES = HUD_STEAM_TILES + 4u,
    HUD_DEPTH_TILES = HUD_FUEL_TILES + 2u,
    HUD_TRUCK_TILES = HUD_DEPTH_TILES + 2u
};
typedef char HudTextBeforeIcons[(HUD_TRUCK_TILES + 3u == ART_HUD_ICON_FIRST) ? 1 : -1];

static const uint8_t starts[HUD_METER_COUNT + 1u] = {
    HUD_TILL_TILES, HUD_EXTRACTED_TILES, HUD_CREW_TILES, HUD_THREAT_TILES,
    HUD_STEAM_TILES, HUD_FUEL_TILES, HUD_DEPTH_TILES, HUD_TRUCK_TILES, ART_HUD_ICON_FIRST
};

#define ICON(meter) ((uint8_t)(ART_HUD_ICON_FIRST + (meter)))
#define PAIR(first) ((uint8_t)(first)), ((uint8_t)((first) + 1u))
#define THREE(first) PAIR(first), ((uint8_t)((first) + 2u))
#define FOUR(first) THREE(first), ((uint8_t)((first) + 3u))

static const uint8_t map[2][WORLD_W] = {
    {
        ICON(HUD_TILL), ART_HUD_FILL, THREE(HUD_TILL_TILES),
        ICON(HUD_EXTRACTED), ART_HUD_FILL, THREE(HUD_EXTRACTED_TILES),
        ICON(HUD_CREW), ART_HUD_FILL, ART_HUD_FILL, PAIR(HUD_CREW_TILES),
        ICON(HUD_THREATS), ART_HUD_FILL, ART_HUD_FILL, PAIR(HUD_THREAT_TILES)
    },
    {
        ICON(HUD_STEAM), FOUR(HUD_STEAM_TILES),
        ICON(HUD_FUEL), ART_HUD_FILL, ART_HUD_FILL, PAIR(HUD_FUEL_TILES),
        ICON(HUD_DEPTH), ART_HUD_FILL, ART_HUD_FILL, PAIR(HUD_DEPTH_TILES),
        ICON(HUD_TRUCK), ART_HUD_FILL, THREE(HUD_TRUCK_TILES)
    }
};

#undef FOUR
#undef THREE
#undef PAIR
#undef ICON

static uint16_t displayed[HUD_METER_COUNT];
static uint8_t displayed_demand;
static uint8_t debt_alert, threat_alert;

/* Write digits into the fixed-width field and return its first printed digit. */
static uint8_t *digits(uint8_t *destination, uint8_t width, uint16_t value)
{
    static const uint16_t places[] = { 1u, 10u, 100u, 1000u, 10000u };
    uint8_t *first = NULL;

    while (width) {
        uint16_t place = places[--width];
        uint8_t digit = '0';
        while (value >= place) {
            value -= place;
            ++digit;
        }
        if (digit != '0' || width == 0) {
            if (!first) first = destination;
        }
        *destination++ = first ? digit : ' ';
    }
    return first;
}

static void paint_meter(uint8_t meter, uint16_t value)
{
    uint8_t characters[HUD_MAX_PAIRS * 2u];
    uint8_t text[HUD_MAX_PAIRS * TILE_ROWS];
    uint8_t packed[HUD_MAX_PAIRS * TILE_ROWS * 2u];
    uint8_t first = starts[meter];
    uint8_t count = starts[meter + 1u] - first;
    uint8_t width = count * 2u - 1u;
    uint8_t *out = packed;
    const uint8_t *glyphs = text;
    uint8_t pair;

    memset(characters, ' ', sizeof characters);
    if (meter == HUD_STEAM || meter == HUD_TRUCK) {
        uint8_t denominator = meter == HUD_STEAM ? displayed_demand : SIM_TRUCK_CAPACITY;
        uint8_t *slash = digits(characters + 4u, width - 4u, denominator) - 1;
        *slash = '/';
        digits(slash - 3u, 3u, value);
    } else {
        digits(characters, width, value);
    }

    /* Index 3 is font ink. Source tiles define the fill and closing bevel. */
    render_pack_text(characters, count, text);
    for (pair = 1u; pair <= count; ++pair) {
        uint8_t tile = pair == count ? ART_HUD_EDGE : ART_HUD_FILL;
        const uint8_t *frame = &mine_bg_tiles[tile * 16u];
        uint8_t row;
        for (row = 0; row < TILE_ROWS; ++row) {
            uint8_t ink = *glyphs++;
            *out++ = *frame++ | ink;
            *out++ = *frame++ | ink;
        }
    }
    hal_panel_tiles(first, count, packed);
}

static void draw_number(uint8_t meter, uint16_t value)
{
    if (displayed[meter] != value) {
        displayed[meter] = value;
        paint_meter(meter, value);
    }
}

static void draw_alert(uint8_t x, uint8_t *previous, uint8_t active)
{
    if (*previous != active) {
        uint8_t tile = active ? ART_HUD_WARNING : ART_HUD_FILL;
        uint8_t attr = mine_bg_default_palettes[tile];
        *previous = active;
        hal_window_row(x, 0, 1, &tile, &attr);
    }
}

void hud_restore(void)
{
    uint8_t attrs[WORLD_W];
    uint8_t row, x;
    for (row = 0; row < 2u; ++row) {
        for (x = 0; x < WORLD_W; ++x) {
            attrs[x] = map[row][x] >= ART_HUD_TEXT_FIRST ? HUD_ATTR : ART_P_HUD;
        }
        hal_window_row(0, row, WORLD_W, map[row], attrs);
    }
    const uint8_t warning = ART_HUD_WARNING;
    const uint8_t attr = mine_bg_default_palettes[ART_HUD_WARNING];
    if (debt_alert) hal_window_row(HUD_DEBT_X, 0, 1, &warning, &attr);
    if (threat_alert) hal_window_row(HUD_THREAT_X, 0, 1, &warning, &attr);
}

void hud_init(void)
{
    uint8_t meter;
    memset(displayed, 0, sizeof displayed);
    displayed_demand = 0;
    debt_alert = 0;
    threat_alert = 0;

    hal_panel_tiles(ART_HUD_ICON_FIRST, ART_HUD_ICON_COUNT, mine_hud_icons);
    for (meter = 0; meter < HUD_METER_COUNT; ++meter) paint_meter(meter, 0);
    hud_restore();
}

void hud_draw(const SimState *sim, uint8_t depth, uint8_t threats)
{
    if (displayed[HUD_STEAM] != sim->power || displayed_demand != sim->demand) {
        displayed[HUD_STEAM] = sim->power;
        displayed_demand = sim->demand;
        paint_meter(HUD_STEAM, sim->power);
    }
    draw_number(HUD_TILL, sim->cash);
    draw_number(HUD_EXTRACTED, sim->extracted);
    draw_number(HUD_CREW, sim->crew);
    draw_number(HUD_THREATS, threats);
    draw_number(HUD_FUEL, sim->fuel);
    draw_number(HUD_DEPTH, depth);
    draw_number(HUD_TRUCK, sim->truck_load);
    draw_alert(HUD_DEBT_X, &debt_alert, sim->debt != 0);
    draw_alert(HUD_THREAT_X, &threat_alert, threats != 0);
}
