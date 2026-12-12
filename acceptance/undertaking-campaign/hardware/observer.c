/* Headless SameBoy 1.0.5 observer. Compile together with the Core sources.
 * This uses the emulator's internal PPU flags and SM83 callback. */
#include "Core/gb.h"
#include <string.h>

static GB_gameboy_t *gb;
static uint32_t pixels[160 * 144];
static bool missing_ram;
static struct {
    uint32_t lowest_sp, rom_bank_max, svbk_mask, svbk_writes, banked_irqs;
    uint32_t vram_writes, blocked_vram, palette_writes, blocked_palette;
    uint32_t ram_reads, ram_writes, ram_enabled, double_speed;
} stats;

static uint32_t rgb(GB_gameboy_t *g, uint8_t r, uint8_t green, uint8_t b)
{
    return r | green << 8 | b << 16 | 0xff000000u;
}

static void execute(GB_gameboy_t *g, uint16_t pc, uint8_t opcode)
{
    if (!g->boot_rom_finished) return;
    if (g->sp < stats.lowest_sp) stats.lowest_sp = g->sp;
    if ((pc == 0x40 || pc == 0x48) && g->cgb_ram_bank >= 3) ++stats.banked_irqs;
}

static uint8_t on_read(GB_gameboy_t *g, uint16_t address, uint8_t value)
{
    /* ModRetro gb.v and emu_system_top.v set fast boot and GBA mode to 0.
     * This MiSTer option register exists only while the boot ROM is active. */
    if (!g->boot_rom_finished && address == 0xff50) return 0;
    if (address >= 0xa000 && address < 0xc000) {
        ++stats.ram_reads;
        if (missing_ram) return 0xff;
    }
    return value;
}

static bool on_write(GB_gameboy_t *g, uint16_t address, uint8_t value)
{
    if (!g->boot_rom_finished) return true;
    if (address >= 0x8000 && address < 0xa000) {
        ++stats.vram_writes;
        if (g->vram_write_blocked) ++stats.blocked_vram;
    }
    if (address == 0xff69 || address == 0xff6b) {
        ++stats.palette_writes;
        if (g->cgb_palettes_blocked) ++stats.blocked_palette;
    }
    if (address >= 0xa000 && address < 0xc000) {
        ++stats.ram_writes;
        if (missing_ram) return false;
    }
    if (address >= 0x2000 && address < 0x3000 && value > stats.rom_bank_max)
        stats.rom_bank_max = value;
    if (address == 0xff70) {
        stats.svbk_mask |= 1u << (value & 7);
        ++stats.svbk_writes;
    }
    return true;
}

void start(const uint8_t *rom, const uint8_t *boot, int missing, const uint8_t *save)
{
    memset(&stats, 0, sizeof(stats));
    stats.lowest_sp = 0xe000;
    missing_ram = missing;
    gb = GB_init(GB_alloc(), GB_MODEL_CGB_E);
    GB_debugger_set_disabled(gb, true);
    GB_set_async_input_callback(gb, NULL);
    GB_load_boot_rom_from_buffer(gb, boot, 2048);
    GB_load_rom_from_buffer(gb, rom, 1048576);
    if (save) GB_load_battery_from_buffer(gb, save, 8192);
    GB_set_pixels_output(gb, pixels);
    GB_set_rgb_encode_callback(gb, rgb);
    GB_set_turbo_mode(gb, true, true);
    GB_set_emulate_joypad_bouncing(gb, false);
    GB_set_write_memory_callback(gb, on_write);
    GB_set_read_memory_callback(gb, on_read);
    GB_set_execution_callback(gb, execute);
}

void tick(int keys)
{
    GB_set_key_mask(gb, keys);
    GB_run_frame(gb);
}

int peek(int address, int bank)
{
    if (bank >= 1 && bank <= 7 && address >= 0xd000 && address < 0xe000)
        return gb->ram[bank * 4096 + address - 0xd000];
    return GB_safe_read_memory(gb, address);
}

int stack_pointer(void) { return gb->sp; }
void copy_pixels(void *dest) { memcpy(dest, pixels, sizeof(pixels)); }
int save_image(uint8_t *dest) { return GB_save_battery_to_buffer(gb, dest, 8192); }

void read_stats(void *dest)
{
    stats.ram_enabled = gb->mbc_ram_enable;
    stats.double_speed = gb->cgb_double_speed;
    memcpy(dest, &stats, sizeof(stats));
}

void finish(void)
{
    GB_free(gb);
    GB_dealloc(gb);
}
