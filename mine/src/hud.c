#include "hud.h"

#include <string.h>

#include "art_assets.h"
#include "hal.h"
#if defined(MINE_HOURS) && !defined(MINE_HOST)
#include "shift_dial.h"
#include "ui.h"
#endif

enum HudMeter {
    HUD_TILL, HUD_EXTRACTED, HUD_CREW, HUD_THREATS,
    HUD_STEAM, HUD_FUEL, HUD_DEPTH, HUD_TRUCK, HUD_METER_COUNT
};

enum {
    /* Signed BG tile IDs 128 and above start at $8800. The panel uses $9000+. */
    HUD_ATTR = ART_P_HUD | 8u,
    HUD_DEBT_X = 1u,
    HUD_THREAT_X = 16u,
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
static uint8_t threat_alert;
#if !defined(MINE_HOURS) || defined(MINE_HOST)
static uint8_t debt_alert;
#endif

#if defined(MINE_HOURS) && !defined(MINE_HOST)
static uint8_t till_glint;

void hud_paint_alert(uint8_t x, uint8_t active) MINE_BANKED
{
    uint8_t tile = active ? ART_HUD_WARNING : ART_HUD_FILL;
    uint8_t attr = active ? ART_P_COPPER : ART_P_HUD;
    hal_window_row(x, HAL_PIT_HUD_MAP_ROW, 1u, &tile, &attr);
    hal_window_row(x, HAL_PIT_DETAIL_HUD_MAP_ROW, 1u, &tile, &attr);
}

static void restore_dial(void)
{
    static const uint8_t tiles[3][3] = {
        { ART_SHIFT_DIAL_FIRST, ART_SHIFT_DIAL_FIRST + 1u, ART_SHIFT_DIAL_FIRST + 2u },
        { ART_SHIFT_DIAL_FIRST + 3u, ART_SHIFT_DIAL_FIRST + 4u, ART_SHIFT_DIAL_FIRST + 5u },
        { ART_SHIFT_DIAL_FIRST + 6u, ART_SHIFT_DIAL_FIRST + 7u, ART_SHIFT_DIAL_FIRST + 8u }
    };
    static const uint8_t attrs[3] = { HUD_ATTR, HUD_ATTR, HUD_ATTR };
    for (uint8_t y = 0u; y < HAL_PIT_HUD_MAP_ROW; ++y)
        hal_window_row(0u, y, 3u, tiles[y], attrs);
    shift_dial_pit_restore();
}
#endif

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

static void paint_meter(uint8_t meter, uint16_t value, uint8_t red)
{
    uint8_t characters[HUD_MAX_PAIRS * 2u];
    uint8_t first = starts[meter];
    uint8_t count = starts[meter + 1u] - first;
    uint8_t width = count * 2u - 1u;

    memset(characters, ' ', sizeof characters);
    if (meter == HUD_STEAM || meter == HUD_TRUCK) {
        uint8_t denominator = meter == HUD_STEAM ? displayed_demand : SIM_TRUCK_CAPACITY;
        uint8_t *slash = digits(characters + 4u, width - 4u, denominator) - 1;
        *slash = '/';
        digits(slash - 3u, 3u, value);
    } else {
        digits(characters, width, value);
    }

    hud_paint_ink(characters, first, count, red);
}

static void draw_number(uint8_t meter, uint16_t value)
{
    if (displayed[meter] != value) {
        displayed[meter] = value;
        paint_meter(meter, value, 0u);
    }
}

static void draw_alert(uint8_t x, uint8_t *previous, uint8_t active)
{
    if (*previous != active) {
        *previous = active;
        hud_paint_alert(x, active);
    }
}

void hud_restore(void) MINE_BANKED
{
    uint8_t attrs[WORLD_W];
    uint8_t row, x;
    for (row = 0; row < 2u; ++row) {
        for (x = 0; x < WORLD_W; ++x) {
            attrs[x] = map[row][x] >= ART_HUD_TEXT_FIRST ? HUD_ATTR : ART_P_HUD;
        }
        hal_window_row(0, row + HAL_PIT_HUD_MAP_ROW, WORLD_W, map[row], attrs);
#if defined(MINE_HOURS) && !defined(MINE_HOST)
        hal_window_row(0, row + HAL_PIT_DETAIL_HUD_MAP_ROW, WORLD_W, map[row], attrs);
#endif
    }
#if !defined(MINE_HOURS) || defined(MINE_HOST)
    if (debt_alert) hud_paint_alert(HUD_DEBT_X, 1u);
#endif
    if (threat_alert) hud_paint_alert(HUD_THREAT_X, 1u);
#if defined(MINE_HOURS) && !defined(MINE_HOST)
    restore_dial();
    hud_cash_reset();
    if (till_glint) hud_paint_till_glint(1u);
#endif
}

void hud_init(void) MINE_BANKED
{
    uint8_t meter;
    memset(displayed, 0, sizeof displayed);
    displayed_demand = 0;
#if !defined(MINE_HOURS) || defined(MINE_HOST)
    debt_alert = 0;
#endif
    threat_alert = 0;

#if defined(MINE_HOURS) && !defined(MINE_HOST)
    till_glint = 0;
#endif
    hud_paint_icons();
    for (meter = 0; meter < HUD_METER_COUNT; ++meter) paint_meter(meter, 0, 0u);
    hud_restore();
}

void hud_draw(const SimState *sim, uint8_t depth, uint8_t threats) MINE_BANKED
{
#if defined(MINE_HOURS) && !defined(MINE_HOST)
    uint8_t dirty = shift_dial_dirty;
    if (dirty && dirty != SHIFT_DIAL_COMPLETE) shift_dial_pit_update(dirty);
    uint8_t glint = ui_first_load_recent();
    if (till_glint != glint) {
        till_glint = glint;
        hud_paint_till_glint(glint);
    }
#endif
    if (displayed[HUD_STEAM] != sim->power || displayed_demand != sim->demand) {
        displayed[HUD_STEAM] = sim->power;
        displayed_demand = sim->demand;
        paint_meter(HUD_STEAM, sim->power, 0u);
    }
#if defined(MINE_HOURS) && !defined(MINE_HOST)
    uint8_t cash_render = hud_cash_update(sim->cash, sim->debt != 0u);
    if (cash_render & HUD_CASH_REINK || displayed[HUD_TILL] != sim->cash) {
        displayed[HUD_TILL] = sim->cash;
        paint_meter(HUD_TILL, sim->cash, (cash_render & (uint8_t)~HUD_CASH_REINK) == 0u);
    }
#else
    draw_number(HUD_TILL, sim->cash);
#endif
    draw_number(HUD_EXTRACTED, sim->extracted);
    draw_number(HUD_CREW, sim->crew);
    draw_number(HUD_THREATS, threats);
    draw_number(HUD_FUEL, sim->fuel);
    draw_number(HUD_DEPTH, depth);
    draw_number(HUD_TRUCK, sim->truck_load);
#if !defined(MINE_HOURS) || defined(MINE_HOST)
    draw_alert(HUD_DEBT_X, &debt_alert, sim->debt != 0);
#endif
    draw_alert(HUD_THREAT_X, &threat_alert, threats != 0);
}

#if defined(MINE_HOURS) && !defined(MINE_HOST)
void hud_cash_lens(uint8_t detail) MINE_BANKED
{
    const uint8_t attr = HUD_ATTR;
    uint8_t rows = detail ? HAL_PIT_METER_ROWS : 2u;
    for (uint8_t i = 0u; i < rows; ++i) {
        uint8_t tile = detail ? HUD_CASH_METER_FIRST + i : map[i][0];
        hal_window_row(0u, HAL_PIT_HUD_MAP_ROW + i, 1u, &tile, &attr);
    }
}
#endif
