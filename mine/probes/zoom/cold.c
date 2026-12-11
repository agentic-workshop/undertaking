#include <gb/gb.h>
#include <gb/cgb.h>
#include <stdint.h>
#include <string.h>

#include "cold_data.h"

enum {
    FIELD_COLUMNS = 20u, FIELD_ROWS = 16u, HUD_ROWS = 2u, MAP_COLUMNS = 32u,
    MASK_TILE = 61u, GUARD_TILE = 62u, HUD_FIRST = 128u,
    LCD_VISIBLE = LCDCF_ON | LCDCF_WIN9C00 | LCDCF_WINON | LCDCF_BGON,
    LCD_MASKED = LCD_VISIBLE | LCDCF_BG9C00
};
enum { IDLE, LOADING_COLD, READY, LOADING_STRIP, STRIP_READY };

volatile uint8_t cold_state, cold_generation, cold_batch;

static const uint8_t blank[] = {
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
};
static const uint8_t guard[] = {
    0x55, 0xaa, 0xaa, 0x55, 0x55, 0xaa, 0xaa, 0x55,
    0x55, 0xaa, 0xaa, 0x55, 0x55, 0xaa, 0xaa, 0x55
};

/* SM83 ABI: count in A, destination in DE, source on stack.
 * The repeating sequence uses 24 T-cycles/byte and 16 T-cycles/tile for
 * the loop branch. In double speed 20 tiles cost at most 4000 LCD dots.
 * The replay hooks all sixteen stores and checks the whole packet in mode 1. */
static void copy_tiles(uint8_t count, uint8_t *destination, const uint8_t *source) __naked
{
    count; destination; source;
    __asm
        .globl _cold_store_base
        ld c, a
        ldhl sp, #2
        ld a, (hl+)
        ld h, (hl)
        ld l, a
    cold_tile_loop:
        ld a, (hl+)
    _cold_store_base::
        ld (de), a
        inc de
        .rept 15
        ld a, (hl+)
        ld (de), a
        inc de
        .endm
        dec c
        jr nz, cold_tile_loop
        pop hl
        inc sp
        inc sp
        jp (hl)
    __endasm;
}

#include "cold_plan.inc"

/* Poll the transition to mode 1, including the LY=0 portion of line 153. */
static void start_blank(void)
{
    while ((STAT_REG & 3u) == 1u) {}
    while ((STAT_REG & 3u) != 1u) {}
    __asm
        .globl _cold_blank_edge
    _cold_blank_edge::
        nop
    __endasm;
}

static void setup_maps(void)
{
    uint8_t x, y, bank;
    for (bank = 0u; bank != 2u; ++bank) {
        VBK_REG = bank;
        for (y = 0u; y != FIELD_ROWS + HUD_ROWS; ++y) {
            volatile uint8_t *dest = (volatile uint8_t *)(0x9c00u + y * MAP_COLUMNS);
            for (x = 0u; x != MAP_COLUMNS; ++x) {
                if (y < HUD_ROWS && x < FIELD_COLUMNS) {
                    *dest++ = bank ? 0x8fu : cold_hud_map[y * FIELD_COLUMNS + x];
                } else {
                    *dest++ = bank ? 0x00u : MASK_TILE;
                }
            }
        }
        for (y = 0u; y != FIELD_ROWS; ++y) {
            volatile uint8_t *dest = (volatile uint8_t *)(0x9800u + y * MAP_COLUMNS);
            const uint8_t *row = (bank ? cold_map_attrs : cold_map_ids) + y * MAP_WIDTH;
            for (x = 0u; x != MAP_WIDTH; ++x) *dest++ = *row++;
        }
    }
}

static void prepare(void)
{
    cpu_fast();
    DISPLAY_OFF;
    disable_interrupts();
    SWITCH_ROM_MBC5(7u);
    LCDC_REG = LCD_MASKED & ~LCDCF_ON;
    SCX_REG = 0u;
    SCY_REG = 16u;
    WX_REG = 7u;
    WY_REG = 128u;
    set_bkg_palette(0u, 8u, cold_palettes);
    VBK_REG = 0u;
    memset((void *)0x8800u, 0xa5u, 0x1000u);
    set_bkg_data(MASK_TILE, 1u, blank);
    set_bkg_data(GUARD_TILE, 1u, guard);
    VBK_REG = 1u;
    memset((void *)0x8a00u, 0xa5u, 0x0600u);
    set_bkg_data(HUD_FIRST, HUD_TILE_COUNT, cold_hud);
    setup_maps();
    VBK_REG = 0u;
    LCDC_REG = LCD_MASKED;
}

void cold_present(uint8_t control) __naked
{
    control;
    __asm
        ldh (_LCDC_REG), a
        ret
    __endasm;
}

/* The 9C00 map holds the HUD in rows 0 and 1 and the mask in 2..17. Set
 * SCY=16 while it supplies the field. The window always begins at WY=128. */
static void present_cold(void)
{
    SCY_REG = 0u;
    cold_present(LCD_VISIBLE);
    ++cold_generation;
    cold_state = READY;
}

void cold_request(void) __naked
{
    __asm
        ret
    __endasm;
}

void strip_prepared(uint8_t scroll) __naked
{
    scroll;
    __asm
        ldh (_SCX_REG), a
        ret
    __endasm;
}

void strip_request(void) __naked
{
    __asm
        ret
    __endasm;
}

void strip_present(uint8_t scroll) __naked
{
    scroll;
    __asm
        ldh (_SCX_REG), a
        ret
    __endasm;
}

void main(void)
{
    uint8_t pad, previous_pad = 0u;
    prepare();
    while (1) {
        pad = joypad();
        start_blank();
        if (cold_state == IDLE && (pad & ~previous_pad & J_A)) {
            cold_state = LOADING_COLD;
            cold_batch = 0u;
            cold_request();
        } else if (cold_state == READY && (pad & ~previous_pad & J_B)) {
            /* Retire the two IDs that will be replaced, by taking the
             * prepared resident pan before starting the offscreen update. */
            cold_state = LOADING_STRIP;
            cold_batch = 0u;
            strip_prepared(16u);
            start_blank();
            strip_request();
        }
        previous_pad = pad;
        if (cold_state == LOADING_COLD) {
            cold_batches[cold_batch]();
            if (++cold_batch == COLD_BATCHES) present_cold();
        } else if (cold_state == LOADING_STRIP) {
            strip_batches[cold_batch]();
            if (++cold_batch == STRIP_BATCHES) {
                strip_present(32u);
                ++cold_generation;
                cold_state = STRIP_READY;
            }
        }
    }
}
