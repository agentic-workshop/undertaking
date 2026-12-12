/* Compile with the SameBoy 1.0.5 Core. Reuse the cartridge observer so
 * the CPU, joypad, boot options and startup timings are the same. */
#include <stdlib.h>
#include "../hardware/observer.c"

static struct {
    uint32_t samples, peak, clipped, lcd_off, direct_oam, blocked_oam;
    uint32_t active_scroll, dma, active_dma, active_lcdc;
} extra;

static unsigned window_peak;

static void sample(GB_gameboy_t *g, GB_sample_t *s)
{
    int a = abs((int)s->left), b = abs((int)s->right);
    int peak = a > b ? a : b;
    if (peak > extra.peak) extra.peak = peak;
    if (peak > window_peak) window_peak = peak;
    extra.clipped += peak >= 32767;
    extra.samples++;
}

static bool display_write(GB_gameboy_t *g, uint16_t a, uint8_t v)
{
    if (!g->boot_rom_finished) return true;
    /* SameBoy calls its write hook just before memory.c synchronizes
     * the PPU. Advance to that same point to sample the actual gates. */
    if ((a >= 0x8000 && a < 0xa000) || (a >= 0xfe00 && a < 0xfea0) ||
        a == 0xff69 || a == 0xff6b || a == 0xff40 || a == 0xff46 ||
        a == 0xff42 || a == 0xff43) GB_display_sync(g);
    bool visible = (g->io_registers[GB_IO_LCDC] & 0x80) &&
                   g->current_line < 144;
    if (a == 0xff40) {
        extra.lcd_off += !(v & 0x80);
        extra.active_lcdc += visible && g->io_registers[GB_IO_LCDC] != v;
    }
    if (a == 0xff42 || a == 0xff43)
        extra.active_scroll += visible && g->io_registers[a & 0xff] != v;
    if (a == 0xff46) {
        extra.dma++;
        extra.active_dma += visible;
    }
    if (a >= 0xfe00 && a < 0xfea0) {
        extra.direct_oam++;
        extra.blocked_oam += g->oam_write_blocked;
    }
    return on_write(g, a, v);
}

void monitor(void)
{
    memset(&extra, 0, sizeof(extra));
    GB_set_write_memory_callback(gb, display_write);
    GB_set_color_correction_mode(gb, GB_COLOR_CORRECTION_DISABLED);
    GB_set_sample_rate(gb, 48000);
    GB_set_highpass_filter_mode(gb, GB_HIGHPASS_ACCURATE);
    GB_apu_set_sample_callback(gb, sample);
}

void extra_stats(void *dst) { memcpy(dst, &extra, sizeof(extra)); }
unsigned take_peak(void)
{
    unsigned value = window_peak;
    window_peak = 0;
    return value;
}

/* Read the second video plane for native compact-menu decoding. */
void read_vram(void *dst, int bank, int start, int size)
{
    if ((unsigned)bank > 1 || start < 0x8000 || start+size > 0xa000 || size < 0) return;
    memcpy(dst, gb->vram + bank*0x2000 + (start-0x8000), size);
}
