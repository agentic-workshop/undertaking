#include "hud.h"

#include <string.h>

#include "art_assets.h"
#include "hal.h"
#include "render.h"

enum HudTextTile {
    HUD_CASH_TILES, HUD_ORE_TILES = HUD_CASH_TILES + 3,
    HUD_CREW_TILES = HUD_ORE_TILES + 4, HUD_THREAT_TILES = HUD_CREW_TILES + 4,
    HUD_STEAM_TILES = HUD_THREAT_TILES + 3, HUD_FUEL_TILES = HUD_STEAM_TILES + 3,
    HUD_DEPTH_TILES = HUD_FUEL_TILES + 4, HUD_LOAD_TILES = HUD_DEPTH_TILES + 4,
    HUD_TEXT_COUNT = HUD_LOAD_TILES + 4
};

enum {
    /* Signed BG tile IDs 128 and above start at $8800. The panel uses $9000+. */
    HUD_TEXT_FIRST = 128,
    HUD_TEXT_ATTR = ART_P_HUD | 8u,
    HUD_ALERT_X = WORLD_W - 1u,
    TILE_ROWS = 8
};

enum HudReadout {
    HUD_CASH, HUD_ORE, HUD_CREW, HUD_THREATS, HUD_SUPPLY, HUD_DEMAND,
    HUD_FUEL, HUD_DEPTH, HUD_LOAD, HUD_READOUT_COUNT
};

typedef struct {
    uint8_t offset;
    uint8_t width;
    uint16_t max;
} HudNumber;

static const HudNumber numbers[HUD_READOUT_COUNT] = {
    [HUD_CASH]    = { HUD_CASH_TILES * 2 + 1,   5, UINT16_MAX },
    [HUD_ORE]     = { HUD_ORE_TILES * 2 + 4,    3, 999 },
    [HUD_CREW]    = { HUD_CREW_TILES * 2 + 5,   2, 99 },
    [HUD_THREATS] = { HUD_THREAT_TILES * 2 + 5, 1, 9 },
    [HUD_SUPPLY]  = { HUD_STEAM_TILES * 2 + 1,  2, 99 },
    [HUD_DEMAND]  = { HUD_STEAM_TILES * 2 + 4,  2, 99 },
    [HUD_FUEL]    = { HUD_FUEL_TILES * 2 + 5,   2, 99 },
    [HUD_DEPTH]   = { HUD_DEPTH_TILES * 2 + 6,  2, 99 },
    [HUD_LOAD]    = { HUD_LOAD_TILES * 2 + 5,   2, 99 }
};

static const uint8_t initial_text[] =
    " 00000" "ORE 000 " "CREW 00 " "FOES 0"
    " 00/00" "FUEL 00 " "DEPTH 00" "LOAD 00 ";

#define TEXT_TILE(first, offset) ((uint8_t)(HUD_TEXT_FIRST + (first) + (offset)))
#define TEXT_THREE(first) TEXT_TILE(first, 0), TEXT_TILE(first, 1), TEXT_TILE(first, 2)
#define TEXT_FOUR(first) TEXT_THREE(first), TEXT_TILE(first, 3)
static const uint8_t map[2][WORLD_W] = {
    {
        ART_ICON_CASH, TEXT_THREE(HUD_CASH_TILES), ART_HUD_DIVIDER,
        ART_ICON_ORE, TEXT_FOUR(HUD_ORE_TILES),
        ART_ICON_CREW, TEXT_FOUR(HUD_CREW_TILES),
        ART_ICON_THREAT, TEXT_THREE(HUD_THREAT_TILES), ART_HUD_EDGE
    },
    {
        ART_ICON_POWER, TEXT_THREE(HUD_STEAM_TILES),
        ART_ICON_CLOCK, TEXT_FOUR(HUD_FUEL_TILES),
        ART_ICON_ARROW, TEXT_FOUR(HUD_DEPTH_TILES),
        ART_ICON_WORK, TEXT_FOUR(HUD_LOAD_TILES), ART_HUD_FILL
    }
};
#undef TEXT_FOUR
#undef TEXT_THREE
#undef TEXT_TILE

static uint8_t characters[HUD_TEXT_COUNT * 2];
static uint16_t displayed[HUD_READOUT_COUNT];
static uint8_t alerts[2];

static void upload(uint8_t first, uint8_t count)
{
    uint8_t packed[3 * TILE_ROWS];
    render_pack_text(&characters[first * 2u], count, packed);
    hal_panel_text_tiles(HUD_TEXT_FIRST + first, count, packed);
}

static uint8_t update_digits(uint8_t readout, uint16_t value)
{
    static const uint16_t places[] = { 1u, 10u, 100u, 1000u, 10000u };
    const HudNumber *number = &numbers[readout];
    uint8_t *destination = &characters[number->offset];
    uint8_t width = number->width;
    if (value > number->max) value = number->max;
    if (value == displayed[readout]) return 0;
    displayed[readout] = value;
    while (width) {
        uint16_t place = places[--width];
        uint8_t digit = '0';
        while (value >= place) {
            value -= place;
            ++digit;
        }
        *destination++ = digit;
    }
    return 1;
}

static void draw_number(uint8_t readout, uint16_t value)
{
    const HudNumber *number = &numbers[readout];
    if (update_digits(readout, value)) {
        uint8_t first = number->offset / 2u;
        uint8_t count = (number->offset % 2u + number->width + 1u) / 2u;
        upload(first, count);
    }
}

static void draw_alert(uint8_t row, uint8_t active)
{
    if (alerts[row] != active) {
        uint8_t tile = active ? ART_HUD_ALERT : map[row][HUD_ALERT_X];
        uint8_t attr = mine_bg_default_palettes[tile];
        alerts[row] = active;
        hal_window_row(HUD_ALERT_X, row, 1, &tile, &attr);
    }
}

void hud_init(void)
{
    uint8_t attrs[WORLD_W];
    uint8_t first, row, x;
    memcpy(characters, initial_text, sizeof characters);
    memset(displayed, 0, sizeof displayed);
    memset(alerts, 0, sizeof alerts);
    for (first = 0; first < HUD_TEXT_COUNT; first += 3u) {
        uint8_t remaining = HUD_TEXT_COUNT - first;
        upload(first, remaining < 3u ? remaining : 3u);
    }
    for (row = 0; row < 2u; ++row) {
        for (x = 0; x < WORLD_W; ++x) {
            attrs[x] = map[row][x] >= HUD_TEXT_FIRST ? HUD_TEXT_ATTR : ART_P_HUD;
        }
        hal_window_row(0, row, WORLD_W, map[row], attrs);
    }
}

void hud_draw(const SimState *sim, uint8_t depth, uint8_t threats)
{
    uint8_t steam = update_digits(HUD_SUPPLY, sim->power);
    steam |= update_digits(HUD_DEMAND, sim->demand);
    if (steam) upload(HUD_STEAM_TILES, 3);
    draw_number(HUD_CASH, sim->cash);
    draw_number(HUD_ORE, sim->extracted);
    draw_number(HUD_CREW, sim->crew);
    draw_number(HUD_THREATS, threats);
    draw_number(HUD_FUEL, sim->fuel);
    draw_number(HUD_DEPTH, depth);
    draw_number(HUD_LOAD, sim->truck_load);
    draw_alert(0, threats != 0);
    draw_alert(1, sim->debt != 0);
}
