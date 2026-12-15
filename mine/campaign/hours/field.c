#include "album.h"
#include "field.h"
#include "workers.h"

enum { FIELD_PENDING = H_CAMPAIGN + 1u };

uint8_t hours_field_open(uint8_t link) MINE_BANKED
{
    if (link >= FIELD_LINK_COUNT || house.page != H_FIELD || house.condition != WORKING)
        return 0;

    uint8_t old = campaign_bank(BOOK_BANK, 0);
    uint8_t ready = R.ready && !R.ending && R.where == R.active &&
                    R.active < PITS && R.site[R.active].owned;
    campaign_bank(old, 0);
    if (!ready) return 0;

    /* Enter through the normal closing of the mine's live accounts. The
     * return byte is consumed before the shared register accepts input. */
    house_enter();
    house.return_page = FIELD_PENDING + link;
    return 1;
}

uint8_t hours_field_route(uint8_t *ref) MINE_BANKED
{
    static const struct { uint8_t page, ref; } routes[FIELD_LINK_COUNT] = {
        {PG_SCIENCE, 0}, {PG_CREWS, NONE}, {PG_SUPPLY, NONE}, {PG_MANUAL, HI_COST},
        {PG_MANUAL, HI_ORDERS}, {PG_MANUAL, HI_STAFFED}, {PG_MANUAL, HI_FUEL}
    };
    uint8_t pending = house.return_page;
    if (pending < FIELD_PENDING || pending >= FIELD_PENDING + FIELD_LINK_COUNT)
        return PG_NONE;

    house.return_page = H_FIELD;
    uint8_t link = pending - FIELD_PENDING;
    *ref = routes[link].ref == NONE ? R.active : routes[link].ref;
    return routes[link].page;
}

uint8_t hours_field_station(const SimMachine *machine) MINE_BANKED
{
    if (!machine || (machine->kind != B_DRILL && machine->kind != B_HEAVY_DRILL &&
                     machine->kind != B_TURRET && machine->kind != B_ARC))
        return FIELD_NO_STATION;
    return hours_worker((uint8_t)(machine - mine_sim.machines)) ? FIELD_STAFFED : FIELD_MISSING;
}

void hours_field_crews(uint8_t *staffed, uint8_t *missing) MINE_BANKED
{
    *staffed = *missing = 0;
    for (uint8_t i = 0; i < mine_sim.machine_count; ++i) {
        uint8_t state = hours_field_station(&mine_sim.machines[i]);
        if (state == FIELD_STAFFED) ++*staffed;
        else if (state == FIELD_MISSING) ++*missing;
    }
}
