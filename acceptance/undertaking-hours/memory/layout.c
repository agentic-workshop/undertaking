#include <stddef.h>
#include <stdint.h>
#include "album.h"
#include "codex/reader/reader.h"

/* Emit SDCC's sizes and offsets without altering the production link. */
#define MEASURE(name, expression) const uint16_t memory_##name = (expression)
MEASURE(realm, sizeof(Realm));
MEASURE(hours, sizeof(Hours));
MEASURE(hours_offset, offsetof(Realm, hours));
MEASURE(house_copy_offset, offsetof(Realm, copy));
MEASURE(album, sizeof(Album));
MEASURE(cache_rows, sizeof(((Album *)0)->printed) / sizeof(((Album *)0)->printed[0]));
MEASURE(cache_bytes, sizeof(((Album *)0)->printed));
MEASURE(claim, sizeof(Claim));
MEASURE(claim_terrain_offset, offsetof(Claim, terrain));
MEASURE(claim_surface_offset, offsetof(Claim, surface));
MEASURE(omitted_bedrock_bytes, (WORLD_H - (WORLD_LAST_LEVEL_Y + 2u)) * WORLD_W);
MEASURE(house_video, sizeof(HouseVideo));
MEASURE(house, sizeof(House));
MEASURE(reading, sizeof(Reading));
MEASURE(machine, sizeof(SimMachine));
MEASURE(machine_offset, offsetof(SimState, machines));
MEASURE(machine_count, SIM_MACHINE_CAPACITY);
MEASURE(mine_seed_offset, offsetof(SimState, seed));
MEASURE(lift_offset, offsetof(SimState, lift));
MEASURE(lift_hp_offset, offsetof(SimLift, hp));
MEASURE(lift_max_hp_offset, offsetof(SimLift, max_hp));
