#include "hal.h"
#ifdef MINE_CAMPAIGN
#include "transfer.h"
#endif
#if defined(MINE_HOURS) && !defined(MINE_HOST)
#include "hud.h"
#endif
#include "art_assets.h"
#include <gb/gb.h>
#include <gb/cgb.h>
#include <string.h>

#ifdef MINE_HOST
#include "fake_gbdk.h"
#define detail_cursor_entry(index) (fake_gbdk.sprites[index])
#else
#define detail_cursor_entry(index) (shadow_OAM[index])
#endif

enum { PANEL_ROWS = 8, PANEL_COLUMNS = 18, MAP_SIDE = 32, MAP_MASK = MAP_SIDE - 1 };
enum { ALTERNATE_BG = 0x08u, OBJECTS = 0x02u };
#define OVERVIEW_MAP 0x9800u
#ifdef MINE_CAMPAIGN
/* The same storage used for nine sky rows can also service a whole
 * sixteen-row field. A foreground panel always owns this union alone. */
enum { RELIEF_ROWS = 16u, RELIEF_FLAG = 0x80u };
#else
enum { RELIEF_ROWS = 9u, RELIEF_FLAG = 0x80u };
#endif
typedef struct {
    uint8_t x, y, count;
    uint8_t tiles[PANEL_COLUMNS], attrs[PANEL_COLUMNS];
} PanelRow;

typedef struct {
    uint16_t address;
    uint8_t tile, attr;
} ZoomCell;

static volatile uint8_t next_scroll_row, next_panel_phase;
static volatile uint8_t next_scroll_x, next_scroll_y, next_window_y, next_view_serial;
static volatile uint8_t next_view_type, overlap_pending;
typedef struct {
    uint8_t x, y, count;
    const uint8_t *tiles, *attrs;
} ReliefRow;

static union {
    PanelRow panel[PANEL_ROWS];
    ReliefRow relief[RELIEF_ROWS];
} pending_rows;
static ZoomCell zoom_cells[HAL_ZOOM_OVERLAP_MAX];
static uint8_t staged_panel_rows, staged_overlap;
volatile uint8_t mine_panel_rows_pending;
volatile uint8_t mine_window_y;
volatile uint8_t mine_panel_phase;
volatile uint8_t mine_view_scroll;
volatile uint8_t mine_view_serial;
volatile uint8_t mine_view_pending;

#if defined(MINE_HOURS) && !defined(MINE_HOST)
enum { OVERVIEW_DIRECTIONS = 0x0fu, OVERVIEW_INPUT_IDLE = 0xffu };
/* A busy redraw can span more than one foreground pad poll. VBlank can
 * clear a held direction, but can never add a new direction or action. */
static volatile uint8_t overview_held;

static void sample_overview_release(void)
{
    uint8_t held = overview_held;
    if (!held || held == OVERVIEW_INPUT_IDLE) return;
    P1_REG = P1F_GET_DPAD;
    /* Let the contacts settle before reading active-low directions. */
    (void)P1_REG;
    (void)P1_REG;
    (void)P1_REG;
    (void)P1_REG;
    uint8_t released = P1_REG;
    P1_REG = P1F_GET_NONE;
    overview_held = held & (uint8_t)~released;
}
#endif

#ifndef MINE_HOST
enum { SKY_IDLE, SKY_GRADIENT, SKY_FLAT };
static uint16_t sky_staged_palette[4];
static uint16_t sky_staged_ramp[HAL_SKY_BANDS], sky_ramp[HAL_SKY_BANDS];
static volatile uint8_t sky_pending, sky_enabled, sky_next_band, sky_band_height;

#ifdef MINE_HOURS
enum {
    PIT_DIAL_TOP_END = 27u, PIT_DETAIL_METER_LOW_START = 95u,
    PIT_METER_TOP_START = 47u, PIT_METER_TOP_END = 79u,
    PIT_DIAL_X = 143u, PIT_METER_X = 159u, PIT_WINDOW_HIDDEN_X = 167u,
    PIT_DETAIL_DIAL_TOP_END = 0x80u | PIT_DIAL_TOP_END
};
static uint8_t next_dial_start;
static volatile uint8_t sky_next_line, dial_next_line;
/* WX, WY and the little-endian RGB555 colour. Bit 15 means no sky change. */
static volatile uint8_t raster_edge[4];
static volatile uint8_t raster_next_dial;

static void schedule_raster(void)
{
    uint8_t dial = dial_next_line;
    uint8_t line = dial == RASTER_IDLE ? RASTER_IDLE : (dial & PIT_FIELD_LAST_LINE);
    uint8_t x = 0u, y = 0u;
    if (line != RASTER_IDLE && line <= sky_next_line) {
        y = line + 1u;
        switch (dial) {
            case PIT_DIAL_TOP_START:
            case PIT_DETAIL_DIAL_TOP:
                x = PIT_DIAL_X;
                dial = (dial & 0x80u) | PIT_DIAL_TOP_END;
                break;
            case PIT_DETAIL_DIAL_LOW_START:
                x = PIT_DIAL_X;
                dial = PIT_DETAIL_METER_LOW_START;
                break;
            case PIT_DIAL_LOW_START:
                x = PIT_DIAL_X;
                dial = PIT_FIELD_LAST_LINE;
                break;
            case PIT_DETAIL_DIAL_TOP_END:
                x = PIT_WINDOW_HIDDEN_X;
                y = 0u;
                dial = PIT_METER_TOP_START;
                break;
            case PIT_DIAL_TOP_END:
            case PIT_METER_TOP_END:
                x = PIT_WINDOW_HIDDEN_X;
                y = 0u;
                dial = PIT_FIELD_LAST_LINE;
                break;
            case PIT_METER_TOP_START:
                x = PIT_METER_X;
                dial = PIT_METER_TOP_END;
                break;
            case PIT_DETAIL_METER_LOW_START:
                x = PIT_METER_X;
                dial = PIT_FIELD_LAST_LINE;
                break;
            default:
                x = 7u;
                dial = RASTER_IDLE;
                break;
        }
        raster_next_dial = dial;
    } else {
        line = sky_next_line;
    }
    uint16_t color = line != RASTER_IDLE && line == sky_next_line ? sky_ramp[sky_next_band] : 0x8000u;
    raster_edge[0] = x;
    raster_edge[1] = y;
    raster_edge[2] = (uint8_t)color;
    raster_edge[3] = color >> 8u;
    LYC_REG = line;
}
#endif

static void write_sky_color(uint16_t color)
{
    uint8_t prior_index = BCPS_REG;
    BCPS_REG = 0x80u | ART_P_VIOLET * 8u;
    BCPD_REG = (uint8_t)color;
    BCPD_REG = color >> 8u;
    BCPS_REG = prior_index;
}

#ifdef MINE_HOURS
/* SDCC passes the sky palette index in A. Keep the scanline's prepared
 * register values in the CPU so Window and sky can share a short HBlank. */
static void write_raster_edge(uint8_t index) __naked
{
    index;
    __asm
        ld h, a
        ldh a, (_BCPS_REG)
        ld l, a
        push hl
        ld hl, #_raster_edge
        ld a, (hl+)
        ld b, a
        ld a, (hl+)
        ld c, a
        ld a, (hl+)
        ld d, a
        ld e, (hl)
        pop hl
        bit 7, e
        jr nz, 1$
        ld a, h
        ldh (_BCPS_REG), a
    1$:
        ldh a, (_STAT_REG)
        bit 1, a
        jr nz, 1$
        ld a, b
        or a, a
        jr z, 2$
        ldh (_WX_REG), a
        ld a, c
        or a, a
        jr z, 2$
        ldh (_WY_REG), a
    2$:
        bit 7, e
        ret nz
        ld a, d
        ldh (_BCPD_REG), a
        ld a, e
        ldh (_BCPD_REG), a
        ld a, l
        ldh (_BCPS_REG), a
        ret
    __endasm;
}
#endif

static void raster_sky(void)
{
#ifdef MINE_HOURS
    uint8_t line = LYC_REG;
    write_raster_edge(0x80u | ART_P_VIOLET * 8u);
    if (line == sky_next_line) {
        sky_next_line = ++sky_next_band < HAL_SKY_BANDS ? line + sky_band_height : RASTER_IDLE;
    }
    if (raster_edge[0]) dial_next_line = raster_next_dial;
    schedule_raster();
#else
    uint8_t band = sky_next_band;
    if (band >= HAL_SKY_BANDS) return;
    /* LYC fires on the last line of this band. Update during its HBlank. */
    while (STAT_REG & STATF_BUSY) { }
    write_sky_color(sky_ramp[band]);
    sky_next_band = ++band;
    LYC_REG = band < HAL_SKY_BANDS ? LYC_REG + sky_band_height : 0xffu;
#endif
}

static void present_sky(uint8_t scroll)
{
    uint8_t band, first_line;
    if (!sky_enabled && sky_pending == SKY_IDLE) {
#ifdef MINE_HOURS
        sky_next_line = RASTER_IDLE;
        schedule_raster();
#endif
        return;
    }
    if (next_view_type == ZOOM_VIEW) {
        /* Detail cameras move in 8-pixel steps through 12-pixel sky bands. */
        static const uint8_t detail_bands[] = { 0, 0, 1, 2, 2, 3, 4, 4, 5, 6, 6, 7, 8, 8, 9 };
        static const uint8_t detail_lines[] = { 11, 3, 7, 11, 3, 7, 11, 3, 7, 11, 3, 7, 11, 3, 7 };
        uint8_t tile_y = next_scroll_y >> 3u;
        sky_band_height = HAL_SKY_BAND_HEIGHT * 3u;
        band = tile_y < sizeof detail_bands ? detail_bands[tile_y] : HAL_SKY_BANDS;
        first_line = band < HAL_SKY_BANDS ? detail_lines[tile_y] : 0xffu;
    } else {
        sky_band_height = HAL_SKY_BAND_HEIGHT;
        band = scroll * (8u / HAL_SKY_BAND_HEIGHT);
        first_line = HAL_SKY_BAND_HEIGHT - 1u;
    }
    if (sky_pending == SKY_FLAT) {
        set_bkg_palette(ART_P_VIOLET, 1u, sky_staged_palette);
        sky_enabled = 0u;
    } else if (sky_pending == SKY_GRADIENT) {
        memcpy(sky_ramp, sky_staged_ramp, sizeof sky_ramp);
        if (band < HAL_SKY_BANDS) sky_staged_palette[0] = sky_ramp[band];
        set_bkg_palette(ART_P_VIOLET, 1u, sky_staged_palette);
        sky_enabled = 1u;
    } else if (sky_enabled && band < HAL_SKY_BANDS) {
        write_sky_color(sky_ramp[band]);
    }
    sky_pending = SKY_IDLE;
    sky_next_band = sky_enabled && band < HAL_SKY_BANDS ? band + 1u : HAL_SKY_BANDS;
#ifdef MINE_HOURS
    sky_next_line = sky_next_band < HAL_SKY_BANDS ? first_line : RASTER_IDLE;
    schedule_raster();
#else
    LYC_REG = sky_next_band < HAL_SKY_BANDS ? first_line : 0xffu;
#endif
}

/* SDCC passes the count in A, destination in DE and source on the stack.
 * Copy a contiguous map row with immediate STAT-to-store timing. */
void paint_panel_bytes(uint8_t count, uint8_t *target, const uint8_t *source) __naked
{
    count;
    target;
    source;
    __asm
        ld c, a
        ldhl sp, #2
        ld a, (hl+)
        ld h, (hl)
        ld l, a
    1$:
        ldh a, (_STAT_REG)
        bit 1, a
        jr nz, 1$
        ld a, (hl+)
        ld (de), a
        inc de
        dec c
        jr nz, 1$
        pop hl
        inc sp
        inc sp
        jp (hl)
    __endasm;
}

/* Each fixed WRAM entry contains the little-endian address, tile and attr.
 * Keep the two planes in the same VBlank even for non-contiguous cells. */
static void paint_overlap(uint8_t count) __naked
{
    count;
    __asm
        ld b, a
        ld hl, #_zoom_cells
    1$:
        ld a, (hl+)
        ld e, a
        ld a, (hl+)
        ld d, a
        xor a
        ldh (_VBK_REG), a
    2$:
        ldh a, (_STAT_REG)
        bit 1, a
        jr nz, 2$
        ld a, (hl+)
        ld (de), a
        ld a, #1
        ldh (_VBK_REG), a
    3$:
        ldh a, (_STAT_REG)
        bit 1, a
        jr nz, 3$
        ld a, (hl+)
        ld (de), a
        dec b
        jr nz, 1$
        ret
    __endasm;
}
#endif

static void paint_bg_plane(uint8_t x, uint8_t y, uint8_t count, const uint8_t *source)
{
#ifdef MINE_HOST
    /* The fixture exposes $9800 directly as bg_tiles and bg_attributes. */
    set_bkg_tiles(x, y, count, 1u, source);
#else
    uint8_t first = MAP_SIDE - x;
    uint8_t *row = (uint8_t *)(OVERVIEW_MAP + (uint16_t)y * MAP_SIDE);
    if (count > first) {
        paint_panel_bytes(first, row + x, source);
        paint_panel_bytes(count - first, row, source + first);
    } else {
        paint_panel_bytes(count, row + x, source);
    }
#endif
}

static void paint_panel_plane(uint8_t bank)
{
    uint8_t rows = mine_panel_rows_pending;
    const PanelRow *row = pending_rows.panel;
    VBK_REG = bank;
    while (rows--) {
        const uint8_t *source = bank ? row->attrs : row->tiles;
#ifndef MINE_HOST
        if (row->count <= (uint8_t)(MAP_SIDE - row->x)) {
            uint8_t *target = (uint8_t *)(OVERVIEW_MAP + (uint16_t)row->y * MAP_SIDE + row->x);
            paint_panel_bytes(row->count, target, source);
        } else
#endif
        {
            paint_bg_plane(row->x, row->y, row->count, source);
        }
        ++row;
    }
}

static void paint_zoom_panel_rows(void)
{
    uint8_t rows = mine_panel_rows_pending;
    const PanelRow *row = pending_rows.panel;
    /* The panel begins below the top of the field. Paint both planes of each
     * row ahead of that row's first scanline after latching the camera. */
    while (rows--) {
        VBK_REG = 1u;
        paint_bg_plane(row->x, row->y, row->count, row->attrs);
        VBK_REG = 0u;
        paint_bg_plane(row->x, row->y, row->count, row->tiles);
        ++row;
    }
}

static void paint_zoom_relief(void)
{
    uint8_t rows = mine_panel_rows_pending & (uint8_t)~RELIEF_FLAG;
    const ReliefRow *row = pending_rows.relief;
    while (rows--) {
        VBK_REG = 1u;
        paint_bg_plane(row->x, row->y, row->count, row->attrs);
        VBK_REG = 0u;
        paint_bg_plane(row->x, row->y, row->count, row->tiles);
        ++row;
    }
}

static void latch_view_registers(void)
{
    uint8_t lcdc = LCDC_REG;
    move_bkg(next_scroll_x, next_scroll_y);
    move_win(7u, next_window_y);
    if (next_view_type == ZOOM_TRANSITION) {
        LCDC_REG = (lcdc | ALTERNATE_BG) & (uint8_t)~OBJECTS;
    } else {
        lcdc &= (uint8_t)~ALTERNATE_BG;
        if (next_view_type != LEGACY_VIEW) lcdc |= OBJECTS;
        LCDC_REG = lcdc;
    }
}

static void present_view(void) {
#if defined(MINE_HOURS) && !defined(MINE_HOST)
    dial_next_line = next_dial_start;
    sample_overview_release();
#endif
    uint8_t bank = VBK_REG;
#ifndef MINE_HOST
    uint8_t interrupt_mask = 0u;
    /* Reserve the start of VBlank for detail overlap and camera registers. */
    uint8_t detail = mine_view_pending && next_view_type == ZOOM_VIEW;
    if (!detail) present_sky(next_scroll_row);
#endif
    if (!mine_view_pending) return;
#ifdef MINE_HOST
    uint8_t i;
    for (i = 0; i < overlap_pending; ++i) {
        const ZoomCell *cell = &zoom_cells[i];
        hal_zoom_bg_span((uint8_t)cell->address & MAP_MASK,
                         (cell->address - OVERVIEW_MAP) / MAP_SIDE, 1u, &cell->tile, &cell->attr);
    }
#else
    if (overlap_pending) paint_overlap(overlap_pending);
#endif
    if (next_view_type != LEGACY_VIEW) latch_view_registers();
#ifndef MINE_HOST
    if (detail) present_sky(next_scroll_row);
    /* A full panel commit can extend into the visible field. LCD interrupts
     * can run between these tilemap writes, including the Window split. */
#ifdef MINE_HOURS
    if (mine_panel_rows_pending && LYC_REG != 0xffu && (LCDC_REG & 0x80u)) {
#else
    if (mine_panel_rows_pending && sky_next_band < HAL_SKY_BANDS && (LCDC_REG & 0x80u)) {
#endif
        interrupt_mask = IE_REG;
        IE_REG = interrupt_mask & LCD_IFLAG;
        enable_interrupts();
    }
#endif
    if (mine_panel_rows_pending & RELIEF_FLAG) {
        paint_zoom_relief();
    } else if (mine_panel_rows_pending) {
        if (next_view_type == LEGACY_VIEW) {
            paint_panel_plane(1u);
            paint_panel_plane(0u);
        } else {
            paint_zoom_panel_rows();
        }
    }
    VBK_REG = bank;
    if (next_view_type == LEGACY_VIEW) latch_view_registers();
    if (next_view_type == LEGACY_VIEW || next_view_type == ZOOM_OVERVIEW) {
        mine_view_scroll = next_scroll_row;
    }
    mine_window_y = next_window_y;
    mine_panel_phase = next_panel_phase;
    mine_panel_rows_pending = 0;
    overlap_pending = 0;
    mine_view_serial = next_view_serial;
    mine_view_pending = 0;
#ifndef MINE_HOST
    if (interrupt_mask) {
        disable_interrupts();
        IE_REG = interrupt_mask;
    }
#endif
}

void hal_boot(void) {
    cpu_fast();
    DISPLAY_OFF;
#if defined(MINE_HOURS) && !defined(MINE_HOST)
    overview_held = OVERVIEW_INPUT_IDLE;
    next_dial_start = sky_next_line = dial_next_line = RASTER_IDLE;
#endif
    staged_panel_rows = mine_panel_rows_pending = 0;
    staged_overlap = overlap_pending = 0;
    next_scroll_row = next_panel_phase = next_scroll_x = next_scroll_y = 0;
    next_window_y = next_view_serial = next_view_type = 0;
    mine_window_y = mine_panel_phase = mine_view_scroll = mine_view_serial = 0;
    mine_view_pending = 1;
    /* Window on map 9C00, BG on 9800, signed BG tiles and 8x8 objects. */
    LCDC_REG = 0x63u;
    VBK_REG = 0;
    CRITICAL {
        add_VBL(present_view);
#ifndef MINE_HOST
        add_LCD(raster_sky);
        STAT_REG = STATF_LYC;
        sky_pending = SKY_IDLE;
        sky_enabled = 0u;
        sky_next_band = HAL_SKY_BANDS;
        LYC_REG = 0xffu;
#endif
    }
#ifndef MINE_HOST
    set_interrupts(VBL_IFLAG | LCD_IFLAG);
#endif
}

uint8_t hal_suspend(void) {
    if (!(LCDC_REG & 0x80u)) return 0u;
    DISPLAY_OFF;
    return 1u;
}

void hal_enable(void) { DISPLAY_ON; }
void hal_show_objects(uint8_t visible) {
    if (visible) LCDC_REG |= 0x02u;
    else LCDC_REG &= (uint8_t)~0x02u;
}
void hal_vsync(void) { vsync(); }
uint8_t hal_pad(void) {
#if defined(MINE_HOURS) && !defined(MINE_HOST)
    /* The normal poll disarms the sampler first. Keep any incidental
     * foreground read from sharing the selection lines with VBlank. */
    if (overview_held != OVERVIEW_INPUT_IDLE) {
        uint8_t pad;
        CRITICAL { pad = joypad(); }
        return pad;
    }
#endif
    return joypad();
}

#if defined(MINE_HOURS) && !defined(MINE_HOST)
uint8_t hal_overview_hold_mask(void)
{
    uint8_t held;
    CRITICAL {
        held = overview_held;
        overview_held = OVERVIEW_INPUT_IDLE;
    }
    /* Action buttons keep their original foreground edge semantics. */
    return held | (uint8_t)~OVERVIEW_DIRECTIONS;
}

void hal_watch_overview_hold(uint8_t pad)
{
    uint8_t held = pad & OVERVIEW_DIRECTIONS;
    overview_held = held ? held : OVERVIEW_INPUT_IDLE;
}
#endif

uint8_t hal_running(void) {
#ifdef MINE_HOST
    extern uint8_t mine_host_running(void);
    return mine_host_running();
#else
    return 1u;
#endif
}

void hal_load_bg(uint8_t count, const uint8_t *data) { set_bkg_data(0, count, data); }
void hal_extra_bg(uint8_t first, uint8_t count, const uint8_t *data) { set_bkg_data(first, count, data); }
void hal_sky_frame(const uint16_t *palette, const uint16_t *ramp)
{
#ifdef MINE_HOST
    (void)ramp;
    set_bkg_palette(ART_P_VIOLET, 1u, palette);
#else
    sky_pending = SKY_IDLE;
    memcpy(sky_staged_palette, palette, sizeof sky_staged_palette);
    memcpy(sky_staged_ramp, ramp, sizeof sky_staged_ramp);
    sky_pending = SKY_GRADIENT;
#endif
}

void hal_sky_palette(const uint16_t *colors)
{
#ifdef MINE_HOST
    set_bkg_palette(ART_P_VIOLET, 1u, colors);
#else
    sky_pending = SKY_IDLE;
    memcpy(sky_staged_palette, colors, sizeof sky_staged_palette);
    sky_pending = SKY_FLAT;
#endif
}

void hal_sky_disable(void)
{
#ifndef MINE_HOST
    CRITICAL {
        sky_pending = SKY_IDLE;
        sky_enabled = 0u;
        sky_next_band = HAL_SKY_BANDS;
#ifdef MINE_HOURS
        sky_next_line = RASTER_IDLE;
        schedule_raster();
#else
        LYC_REG = 0xffu;
#endif
    }
#endif
}

void hal_extra_obj(uint8_t first, uint8_t count, const uint8_t *data)
{
    set_sprite_data(first, count, data);
}

void hal_obj_palette(uint8_t index, const uint16_t *colors)
{
    set_sprite_palette(index, 1u, colors);
}
void hal_panel_tiles(uint8_t first, uint8_t count, const uint8_t *data) {
    VBK_REG = 1;
    set_bkg_data(first, count, data);
    VBK_REG = 0;
}
void hal_panel_text_tiles(uint8_t first, uint8_t count, const uint8_t *data) {
    VBK_REG = 1;
    set_bkg_1bpp_data(first, count, data);
    VBK_REG = 0;
}
void hal_load_obj(uint8_t count, const uint8_t *data) { set_sprite_data(0, count, data); }
void hal_bg_palettes(uint8_t count, const uint16_t *colors) { set_bkg_palette(0, count, colors); }
void hal_obj_palettes(uint8_t count, const uint16_t *colors) { set_sprite_palette(0, count, colors); }

void hal_bg_row(uint8_t x, uint8_t y, uint8_t count, const uint8_t *tiles, const uint8_t *attrs) {
    if (LCDC_REG & ALTERNATE_BG) {
        hal_zoom_bg_span(x, y, count, tiles, attrs);
        return;
    }
    VBK_REG = 1;
    set_bkg_tiles(x, y, count, 1, attrs);
    VBK_REG = 0;
    set_bkg_tiles(x, y, count, 1, tiles);
}

void hal_zoom_bg_span(uint8_t x, uint8_t y, uint8_t count, const uint8_t *tiles,
                      const uint8_t *attrs)
{
    uint8_t bank = VBK_REG;
    if (!count || count > MAP_SIDE) return;
    x &= MAP_MASK;
    y &= MAP_MASK;
    VBK_REG = 1u;
    paint_bg_plane(x, y, count, attrs);
    VBK_REG = 0u;
    paint_bg_plane(x, y, count, tiles);
    VBK_REG = bank;
}

void hal_zoom_bg_pattern(uint8_t bank, uint8_t first, uint8_t count, const uint8_t *data)
{
    uint8_t previous = VBK_REG;
    VBK_REG = bank & 1u;
    set_bkg_data(first, count, data);
    VBK_REG = previous;
}

void hal_zoom_obj_pattern(uint8_t bank, uint8_t first, uint8_t count, const uint8_t *data)
{
    uint8_t previous = VBK_REG;
    VBK_REG = bank & 1u;
    set_sprite_data(first, count, data);
    VBK_REG = previous;
}

void hal_panel_row(uint8_t x, uint8_t y, uint8_t count, const uint8_t *tiles,
                   const uint8_t *attrs) {
    PanelRow *row;
    if (!count || count > PANEL_COLUMNS || staged_panel_rows >= PANEL_ROWS) return;
    row = &pending_rows.panel[staged_panel_rows++];
    row->x = x & MAP_MASK;
    row->y = y & MAP_MASK;
    row->count = count;
    memcpy(row->tiles, tiles, count);
    memcpy(row->attrs, attrs, count);
}

void hal_window_row(uint8_t x, uint8_t y, uint8_t count, const uint8_t *tiles, const uint8_t *attrs) {
    if (attrs) {
        VBK_REG = 1;
        set_win_tiles(x, y, count, 1, attrs);
        VBK_REG = 0;
    }
    if (tiles) set_win_tiles(x, y, count, 1, tiles);
}

void hal_bg_cell(uint8_t x, uint8_t y, uint8_t tile, uint8_t attr) {
    hal_bg_row(x, y, 1, &tile, &attr);
}

void hal_hold_sprites(void) {
#ifndef MINE_HOST
    DISABLE_OAM_DMA;
#endif
}

void hal_sprites(const uint8_t *native_objects, uint8_t count, uint8_t prior_count)
{
#ifdef MINE_HOST
    uint8_t i = 0u;
    while (i < count) {
        hal_sprite(i++, native_objects[1], native_objects[0], native_objects[2], native_objects[3]);
        native_objects += 4u;
    }
    while (i < prior_count) hal_sprite(i++, 0u, 0u, 0u, 0u);
#else
    uint8_t bytes = count * sizeof(OAM_item_t);
    uint8_t *shadow = (uint8_t *)shadow_OAM;
    memcpy(shadow, native_objects, bytes);
    if (count < prior_count)
        memset(shadow + bytes, 0, (prior_count - count) * sizeof(OAM_item_t));
#endif
}

void hal_hide_sprite(uint8_t index)
{
#ifdef MINE_HOST
    hal_sprite(index, 0u, 0u, 0u, 0u);
#else
    shadow_OAM[index].y = 0u;
#endif
}

void hal_sprite(uint8_t index, uint8_t x, uint8_t y, uint8_t tile, uint8_t attr) {
    set_sprite_tile(index, tile);
    set_sprite_prop(index, attr);
    move_sprite(index, x, y);
}

uint8_t hal_zoom_queue_span(uint8_t x, uint8_t y, uint8_t count, const uint8_t *tiles,
                           const uint8_t *attrs)
{
    uint16_t row;
    if (overlap_pending || count > HAL_ZOOM_OVERLAP_MAX - staged_overlap) return 0u;
    row = OVERVIEW_MAP + (uint16_t)(y & MAP_MASK) * MAP_SIDE;
    while (count--) {
        ZoomCell *cell = &zoom_cells[staged_overlap++];
        cell->address = row + (x++ & MAP_MASK);
        cell->tile = *tiles++;
        cell->attr = *attrs++;
    }
    return 1u;
}

uint8_t hal_zoom_queue_cell(uint8_t x, uint8_t y, uint8_t tile, uint8_t attr)
{
    return hal_zoom_queue_span(x, y, 1u, &tile, &attr);
}

uint8_t hal_zoom_stage_relief(uint8_t x, uint8_t y, uint8_t count,
                              const uint8_t *tiles, const uint8_t *attrs)
{
    uint8_t rows = staged_panel_rows & (uint8_t)~RELIEF_FLAG;
    if (mine_panel_rows_pending || (rows && !(staged_panel_rows & RELIEF_FLAG)) || rows >= RELIEF_ROWS)
        return 0u;
    ReliefRow *row = &pending_rows.relief[rows];
    row->x = x;
    row->y = y;
    row->count = count;
    row->tiles = tiles;
    row->attrs = attrs;
    staged_panel_rows = RELIEF_FLAG | (rows + 1u);
    return 1u;
}

void hal_zoom_discard(void)
{
    staged_overlap = 0;
    staged_panel_rows = 0;
}

/* Publish camera, HUD offset, panel, objects and telemetry as one view. */
static void stage_view(uint8_t type, uint8_t scroll_row, uint8_t scroll_x, uint8_t scroll_y,
                       uint8_t window_y, uint8_t panel_phase, uint8_t serial)
{
#if defined(MINE_HOURS) && !defined(MINE_HOST)
    uint8_t dial_start = hud_pit_window(type, next_view_type, window_y);
#endif
    CRITICAL {
        next_view_type = type;
        next_scroll_row = scroll_row;
        next_scroll_x = scroll_x;
        next_scroll_y = scroll_y;
        next_window_y = window_y;
        next_panel_phase = panel_phase;
        next_view_serial = serial;
#if defined(MINE_HOURS) && !defined(MINE_HOST)
        next_dial_start = dial_start;
#endif
        mine_panel_rows_pending = staged_panel_rows;
        overlap_pending = staged_overlap;
        staged_panel_rows = 0;
        staged_overlap = 0;
        mine_view_pending = 1u;
#ifndef MINE_HOST
        if (type == ZOOM_TRANSITION) {
            DISABLE_OAM_DMA;
        } else {
            ENABLE_OAM_DMA;
        }
#endif
    }
    if (!(LCDC_REG & 0x80u)) present_view();
}

void hal_view(uint8_t scroll_row, uint8_t window_y, uint8_t panel_phase)
{
    staged_overlap = 0;
    stage_view(LEGACY_VIEW, scroll_row, 0u, scroll_row * 8u, window_y, panel_phase, 0u);
}

void hal_zoom_view(uint8_t scroll_x_px, uint8_t scroll_y_px, uint8_t window_y,
                   uint8_t panel_phase, uint8_t display_serial)
{
    stage_view(ZOOM_VIEW, 0u, scroll_x_px, scroll_y_px, window_y, panel_phase, display_serial);
}

void hal_zoom_overview_view(uint8_t scroll_row, uint8_t window_y, uint8_t panel_phase,
                            uint8_t display_serial)
{
    stage_view(ZOOM_OVERVIEW, scroll_row, 0u, scroll_row * 8u, window_y, panel_phase, display_serial);
}

void hal_zoom_prepare_transition(void)
{
    uint8_t bank = VBK_REG;
    /* The alternate BG starts below the live instrument rows.
     * On return from a book the bottom two rows also cover the HUD
     * while its glyphs and actual meter readings are being rebuilt. */
#ifdef MINE_CAMPAIGN
    enum { SHUTTER_ROWS = 18 };
#else
    enum { SHUTTER_ROWS = 16 };
#endif
    VBK_REG = 1u;
    fill_win_rect(0u, HAL_PIT_SHUTTER_MAP_ROW, 20u, SHUTTER_ROWS, ART_P_PANEL | 0x08u);
    VBK_REG = 0u;
    fill_win_rect(0u, HAL_PIT_SHUTTER_MAP_ROW, 20u, SHUTTER_ROWS, ART_PANEL_EMPTY);
#ifdef MINE_CAMPAIGN
    passage_lens();
#endif
    VBK_REG = bank;
}

void hal_zoom_transition(void)
{
    hal_zoom_discard();
#ifdef MINE_CAMPAIGN
    /* A lens change keeps its live gauges. A House or Codex return
     * keeps them hidden until the completed scene latches in VBlank. */
    uint8_t window_y = mine_window_y == 144u ? 144u : 128u;
#else
    const uint8_t window_y = 128u;
#endif
    stage_view(ZOOM_TRANSITION, 0u, 0u, HAL_PIT_SHUTTER_MAP_ROW * 8u, window_y, 0u, 0u);
}

void hal_zoom_pan_intent(uint8_t old_x, uint8_t old_y, int8_t dx, int8_t dy)
{
    /* A cursor preview must leave any staged map or panel writes for the
     * complete view submission. */
    if (staged_overlap || staged_panel_rows || mine_view_pending || mine_panel_phase ||
        (LCDC_REG & (ALTERNATE_BG | OBJECTS)) != OBJECTS ||
        SCX_REG != old_x || SCY_REG != old_y) return;
    hal_hold_sprites();
    /* The first four detail objects are the reticle corners. Keep each stamp
     * in the field, so the trailing pair can lean even at an edge. */
    for (uint8_t i = 0u; i < 4u; ++i) {
        uint8_t x = detail_cursor_entry(i).x + dx;
        uint8_t y = detail_cursor_entry(i).y + dy;
        detail_cursor_entry(i).x = x < 8u ? 8u : x > 160u ? 160u : x;
        detail_cursor_entry(i).y = y < 16u ? 16u : y > 136u ? 136u : y;
    }
    /* Serial zero keeps a partial cursor preview out of settled readback. */
    hal_zoom_view(old_x, old_y, 128u, 0u, 0u);
}
