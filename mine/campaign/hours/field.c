#include "album.h"
#include "field.h"
#include "glossary.h"
#include "workers.h"
#include <string.h>

enum {
    FIELD_PENDING = H_CAMPAIGN + 1u, FIELD_POST = FIELD_PENDING + FIELD_LINK_COUNT,
    FIELD_CREATURE = FIELD_POST + SIM_MACHINE_CAPACITY,
    FIELD_REQUEST_END = FIELD_CREATURE + SIM_ENEMY_CAPACITY,
    CREATURE_FOCUS = 0x80u
};
static uint8_t field_focus;

static uint8_t open_field(uint8_t request)
{
    if (house.page != H_FIELD || house.condition != WORKING)
        return 0;

    uint8_t old = campaign_bank(BOOK_BANK, 0);
    /* A field detour has a return address of its own. Let it open
     * immediately after the repair, even if the player has not yet
     * taken the regular trip to meet Inez. Only that trip sets shown. */
    uint8_t ready = R.ready && !R.ending && R.where == R.active &&
                    R.active < PITS && R.site[R.active].owned;
    if (!R.shown && request == FIELD_PENDING + FIELD_BOOKS) ready = 0;
    campaign_bank(old, 0);
    if (!ready) return 0;

    /* Enter through the normal closing of the mine's live accounts. The
     * return byte is consumed before the shared register accepts input. */
    house_enter();
    house.return_page = request;
    return 1;
}

uint8_t hours_field_open(uint8_t link) MINE_BANKED
{
    return link < FIELD_LINK_COUNT && open_field(FIELD_PENDING + link);
}

uint8_t hours_field_study_link(uint8_t kind) MINE_BANKED
{
    static const uint8_t links[] = {FIELD_EXTRACTION, FIELD_GUNNERY, FIELD_HAULAGE, FIELD_ARMOUR};
    if (kind < B_HEAVY_DRILL || kind > B_ARMOURED_LIFT) return FIELD_LINK_COUNT;
    return links[kind - B_HEAVY_DRILL];
}

uint8_t hours_field_installation(uint8_t tech) MINE_BANKED
{
    uint8_t kind = ui_build_kind();
    if (tech > HX_GUNNERY || hours_field_study_link(kind) != FIELD_HAULAGE + tech)
        return 0u;
    return sim_build_price(ui.x, ui.y, kind);
}

uint8_t hours_field_post(const SimMachine *machine) MINE_BANKED
{
    return machine && open_field(FIELD_POST + (uint8_t)(machine - mine_sim.machines));
}

static uint8_t living(const SimEnemy *enemy)
{
    return enemy->kind && enemy->kind <= SIM_THREAT_GIANT_OOZE && enemy->hp &&
        enemy->phase != MINE_THREAT_DESTROYED;
}

uint8_t hours_field_creature(uint8_t slot) MINE_BANKED
{
    return slot < SIM_ENEMY_CAPACITY && living(&mine_sim.enemies[slot]) &&
           open_field(FIELD_CREATURE + slot);
}

uint8_t hours_creatures_at(uint8_t x, uint8_t y) MINE_BANKED
{
    uint8_t mask = 0u;
    for (uint8_t slot = 0u; slot < SIM_ENEMY_CAPACITY; ++slot) {
        const SimEnemy *enemy = &mine_sim.enemies[slot];
        /* The giant's head occupies the row directly above its anchor. */
        if (enemy->x == x && (enemy->y == y ||
            (enemy->kind >= SIM_THREAT_GIANT_FUNGUS && enemy->y == y + 1u)) && living(enemy))
            mask |= 1u << slot;
    }
    return mask;
}

void hours_creature_name(uint8_t slot, uint8_t targets, char *text) MINE_BANKED
{
    static const char *const names[] = {
        "FUNGUS", "VINE", "OOZE", "BELL MITE", "FLINTBACK", "GIANT FUNGUS", "GIANT OOZE"
    };
    uint8_t kind = mine_sim.enemies[slot].kind;
    strcpy(text, names[kind - 1u]);
    uint8_t copies = 0u, ordinal = 1u;
    for (uint8_t i = 0u; i < SIM_ENEMY_CAPACITY; ++i) {
        if ((targets & (1u << i)) && mine_sim.enemies[i].kind == kind) {
            ++copies;
            if (i < slot) ++ordinal;
        }
    }
    if (copies > 1u) {
        text += strlen(text);
        *text++ = ' ';
        *text++ = '#';
        *text++ = '0' + ordinal;
        *text = '\0';
    }
}

uint8_t hours_field_active(void) MINE_BANKED
{
    uint8_t old = campaign_bank(BOOK_BANK, 0);
    uint8_t pit = R.active;
    campaign_bank(old, 0);
    return pit;
}

uint8_t hours_field_departure(void) MINE_BANKED
{
    uint8_t pending = house.return_page;
    return pending >= FIELD_PENDING && pending < FIELD_REQUEST_END ? hours_field_active() : NONE;
}

uint8_t hours_field_home(void) MINE_BANKED
{
    uint8_t old = campaign_bank(BOOK_BANK, 0);
    uint8_t home = R.active == HOME_PIT && R.where == HOME_PIT;
    campaign_bank(old, 0);
    return home;
}

uint8_t hours_field_crew_focus(void) MINE_BANKED
{
    return field_focus && field_focus < CREATURE_FOCUS ? field_focus - 1u : NONE;
}

uint8_t hours_creature_slot(void) MINE_BANKED
{
    return field_focus >= CREATURE_FOCUS ? field_focus - CREATURE_FOCUS : NONE;
}

uint8_t hours_field_route(uint8_t *ref) MINE_BANKED
{
    static const struct { uint8_t page, ref; } routes[FIELD_LINK_COUNT] = {
        {PG_SCIENCE, 0}, {PG_CREWS, NONE}, {PG_SUPPLY, NONE}, {PG_MANUAL, HI_COST},
        {PG_MANUAL, HI_ORDERS}, {PG_MANUAL, HI_STAFFED}, {PG_MANUAL, HI_FUEL},
        {PG_DESK, 0}, {PG_GUIDE, 0}, {PG_MINE, NONE}, {PG_CODEX, 0},
        {PG_TECHNIQUE, HX_HAULAGE}, {PG_TECHNIQUE, HX_EXTRACTION},
        {PG_TECHNIQUE, HX_ARMOUR}, {PG_TECHNIQUE, HX_GUNNERY},
        {PG_TECHNIQUE, HX_BOILERS}, {PG_TOWN, 0}
    };
    uint8_t pending = house.return_page;
    field_focus = 0;
    if (pending >= FIELD_CREATURE && pending < FIELD_REQUEST_END) {
        uint8_t slot = pending - FIELD_CREATURE;
        house.return_page = H_FIELD;
        if (!living(&mine_sim.enemies[slot])) return PG_NONE;
        field_focus = CREATURE_FOCUS + slot;
        *ref = HI_CREATURE_0 + mine_sim.enemies[slot].kind - 1u;
        return PG_MANUAL;
    }
    if (pending >= FIELD_POST && pending < FIELD_CREATURE) {
        house.return_page = H_FIELD;
        field_focus = pending - FIELD_POST + 1u;
        *ref = R.active;
        return PG_CREWS;
    }
    if (pending < FIELD_PENDING || pending >= FIELD_POST) return PG_NONE;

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
