extern uint8_t trial_slow_field;

/* The field runs with the lens bank mapped. Derive its pace in the book
 * bank on entry, on pit swaps and after a truck sells. */
void trial_set_pace(void) MINE_BANKED
{
    trial_slow_field=TRIAL_ON(T_SEAMS) && mine_sim.sold;
}

static void extend_stock(uint8_t x,uint8_t y)
{
    uint8_t *stock=&world_terrain_cells[y+1u][x];
    if (*stock && *stock<WORLD_CELL_FLOOR) {
        uint8_t larger=*stock+(*stock>>1);
        *stock=larger<WORLD_CELL_FLOOR ? larger : WORLD_CELL_FLOOR-1u;
    }
}

/* Recovery can use any of the three charted eastern pads. Extend each
 * candidate once, before the owner chooses an excavation route. */
static void extend_recovery(void)
{
    extend_stock(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y);
    for (uint8_t y=WORLD_FIRST_LEVEL_Y;y<=WORLD_FIRST_LEVEL_Y+2u;++y)
        extend_stock(WORLD_BACKUP_DRILL_X,y);
    world_revise_rows(WORLD_FIRST_LEVEL_Y+1u,WORLD_FIRST_LEVEL_Y+3u);
    world_revise_render();
}
