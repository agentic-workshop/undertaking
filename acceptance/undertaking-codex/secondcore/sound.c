/* Extends the existing SameBoy observer. Count writes and note triggers
 * separately, so silencing the hardware never registers as a new note. */
#include "../../undertaking-campaign/secondcore/monitor.c"

static uint32_t apu[4];

static bool audio_write(GB_gameboy_t *g, uint16_t a, uint8_t v)
{
    if (g->boot_rom_finished && a>=0xff10 && a<=0xff3f) {
        ++apu[0];
        if (a==0xff26 && !(v & 0x80)) ++apu[1];
        if ((a==0xff14 || a==0xff19 || a==0xff1e || a==0xff23) && (v&0x80))
            ++apu[2];
    }
    uint32_t before=extra.active_lcdc;
    bool result=display_write(g,a,v);
    /* Changing only OBJ enable with all sprite Y positions hidden cannot
     * affect a scanline. Count those separately from all other changes. */
    if (extra.active_lcdc!=before && (g->io_registers[GB_IO_LCDC]^v)==2) {
        for (unsigned i=0;i<160;i+=4) {
            if (g->oam[i] && g->oam[i]<160) return result;
        }
        ++apu[3];
    }
    return result;
}

void watch_audio(void)
{
    memset(apu,0,sizeof(apu));
    monitor();
    take_peak();
    GB_set_write_memory_callback(gb,audio_write);
}

void apu_stats(void *dst) { memcpy(dst,apu,sizeof(apu)); }
