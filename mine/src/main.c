#include "game.h"
#include "hal.h"

void main(void) {
    game_boot();
    while (hal_running()) game_frame();
}
