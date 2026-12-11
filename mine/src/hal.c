#include "hal.h"
#include "art_assets.h"
#include <gb/gb.h>
#include <gb/cgb.h>
#include <string.h>

enum { PANEL_ROWS = 8, PANEL_COLUMNS = 18 };
typedef struct {
    uint8_t x, y, count;
    uint8_t tiles[PANEL_COLUMNS], attrs[PANEL_COLUMNS];
} PanelRow;

static volatile uint8_t next_scroll_row, next_panel_phase;
static PanelRow panel_rows[PANEL_ROWS];
static uint8_t staged_panel_rows;
volatile uint8_t mine_panel_rows_pending;
volatile uint8_t mine_window_y;
volatile uint8_t mine_panel_phase;
volatile uint8_t mine_view_scroll;

#ifndef MINE_HOST
enum { SKY_IDLE, SKY_GRADIENT, SKY_FLAT };
static uint16_t sky_staged_palette[4];
static uint16_t sky_staged_ramp[HAL_SKY_BANDS], sky_ramp[HAL_SKY_BANDS];
static volatile uint8_t sky_pending, sky_enabled, sky_next_band;

static void write_sky_color(uint16_t color)
{
    uint8_t prior_index = BCPS_REG;
    BCPS_REG = 0x80u | ART_P_VIOLET * 8u;
    BCPD_REG = (uint8_t)color;
    BCPD_REG = color >> 8u;
    BCPS_REG = prior_index;
}

static void raster_sky(void)
{
    uint8_t band = sky_next_band;
    if (band >= HAL_SKY_BANDS) return;
    /* LYC fires on the last line of this band. Update during its HBlank. */
    while (STAT_REG & STATF_BUSY) { }
    write_sky_color(sky_ramp[band]);
    sky_next_band = ++band;
    LYC_REG = band < HAL_SKY_BANDS ? LYC_REG + HAL_SKY_BAND_HEIGHT : 0xffu;
}

static void present_sky(uint8_t scroll)
{
    uint8_t band = scroll * (8u / HAL_SKY_BAND_HEIGHT);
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
    LYC_REG = sky_next_band < HAL_SKY_BANDS ? HAL_SKY_BAND_HEIGHT - 1u : 0xffu;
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

static void paint_panel_plane(uint8_t bank)
{
    uint8_t rows = mine_panel_rows_pending;
    const PanelRow *row = panel_rows;
    VBK_REG = bank;
    while (rows--) {
        const uint8_t *source = bank ? row->attrs : row->tiles;
        uint8_t *target = (uint8_t *)(0x9800u + (uint16_t)row->y * 32u + row->x);
        paint_panel_bytes(row->count, target, source);
        ++row;
    }
}
#endif

static void present_view(void) {
    uint8_t bank = VBK_REG;
#ifndef MINE_HOST
    uint8_t interrupt_mask = 0u;
    present_sky(next_scroll_row);
    /* A full panel commit can extend into the visible sky. LCD interrupts
     * only touch palette registers and can run between those tilemap writes. */
    if (mine_panel_rows_pending && sky_next_band < HAL_SKY_BANDS && (LCDC_REG & 0x80u)) {
        interrupt_mask = IE_REG;
        IE_REG = interrupt_mask & LCD_IFLAG;
        enable_interrupts();
    }
#endif
#ifdef MINE_HOST
    uint8_t i;
    for (i = 0; i < mine_panel_rows_pending; ++i) {
        const PanelRow *row = &panel_rows[i];
        hal_bg_row(row->x, row->y, row->count, row->tiles, row->attrs);
    }
#else
    /* The renderer stages adjacent rows from top to bottom. Finish both
     * tilemap planes within the onset of the panel's visible scanlines. */
    if (mine_panel_rows_pending) {
        paint_panel_plane(1u);
        paint_panel_plane(0u);
    }
#endif
    VBK_REG = bank;
    move_bkg(0, next_scroll_row * 8u);
    move_win(7, mine_window_y);
    mine_view_scroll = next_scroll_row;
    mine_panel_phase = next_panel_phase;
    mine_panel_rows_pending = 0;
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
    staged_panel_rows = mine_panel_rows_pending = 0;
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
uint8_t hal_pad(void) { return joypad(); }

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
        LYC_REG = 0xffu;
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
    VBK_REG = 1;
    set_bkg_tiles(x, y, count, 1, attrs);
    VBK_REG = 0;
    set_bkg_tiles(x, y, count, 1, tiles);
}

void hal_panel_row(uint8_t x, uint8_t y, uint8_t count, const uint8_t *tiles,
                   const uint8_t *attrs) {
    PanelRow *row = &panel_rows[staged_panel_rows++];
    row->x = x;
    row->y = y;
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

void hal_sprite(uint8_t index, uint8_t x, uint8_t y, uint8_t tile, uint8_t attr) {
    set_sprite_tile(index, tile);
    set_sprite_prop(index, attr);
    move_sprite(index, x, y);
}

void hal_view(uint8_t scroll_row, uint8_t window_y, uint8_t panel_phase) {
    /* Publish the displayed phase alongside the scroll and HUD offsets at VBlank. */
    CRITICAL {
        next_scroll_row = scroll_row;
        mine_window_y = window_y;
        next_panel_phase = panel_phase;
        mine_panel_rows_pending = staged_panel_rows;
        staged_panel_rows = 0;
#ifndef MINE_HOST
        ENABLE_OAM_DMA;
#endif
    }
    if (!(LCDC_REG & 0x80u)) present_view();
}
