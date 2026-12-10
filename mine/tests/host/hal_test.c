#include <assert.h>

#include "fake_gbdk.h"
#include "gb/gb.h"
#include "hal.h"

int main(void) {
    fake_gbdk_reset();
    hal_boot();
    assert(!(LCDC_REG & 0x80u) && VBK_REG == 0);
    hal_bg_cell(31, 31, 19, 5);
    assert(fake_gbdk.bg_tiles[31][31] == 19 && fake_gbdk.bg_attributes[31][31] == 5);
    assert(fake_gbdk.bg_tiles[31][30] == 0 && fake_gbdk.bg_attributes[31][30] == 0);
    assert(fake_gbdk.bg_writes == 2 && VBK_REG == 0);
    hal_enable();
    assert(LCDC_REG & 0x80u);
    hal_view(33, 128, 1);
    assert(SCY_REG == 0 && mine_panel_phase == 0);
    hal_vsync();
    assert(SCY_REG == 8 && WY_REG == 128 && mine_panel_phase == 1 && mine_view_scroll == 33);
    return 0;
}
