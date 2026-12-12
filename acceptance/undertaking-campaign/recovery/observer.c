/* Build instead of hardware/observer.c. The same emulator, boot options,
 * memory observers and pixel format are used in both qualifications. */
#include "../hardware/observer.c"

static int blocked, drops;

static bool reject_one(GB_gameboy_t *g, uint16_t address, uint8_t value)
{
    if (address == blocked && g->boot_rom_finished) {
        ++drops;
        return false;
    }
    return on_write(g, address, value);
}

void simulate_loss(int address)
{
    blocked = address >= 0xb000 && address < 0xc000 ? address : -1;
    drops = 0;
    GB_set_write_memory_callback(gb, reject_one);
}

int dropped(void)
{
    return drops;
}
