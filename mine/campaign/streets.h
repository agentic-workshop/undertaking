#ifndef UNDERTAKING_STREETS_H
#define UNDERTAKING_STREETS_H

#include "campaign.h"

/* Block numbers run west to east, north to south. The canal crosses
 * under the covered Exchange. Road and water masks meet at cell edges. */
enum { STREET_COLS=13, STREET_ROWS=11, STREET_CELLS=143,
       ST_N=1, ST_E=2, ST_S=4, ST_W=8 };
#ifdef MINE_HOURS
/* Fixed public landmarks on the canal bends north and south of the
 * Exchange. They keep their canal terrain and have no street IDs. */
enum { ST_WELL_CELL=58, ST_CENTRAL_CELL=84 }; /* E7 and G7 */
#endif
enum StreetKind {
    ST_HALL, ST_CANAL, ST_BRIDGE, ST_PARK, ST_MARSH, ST_TERRACE,
    ST_GUILD, ST_MARKET, ST_WATCH, ST_QUAY, ST_AVENUE
};

typedef struct {
    uint8_t id, ward, kind, held, stalled, roads, river, variant, active, contested;
} StreetTile;

/* id is 0..8 for a landmark, NONE otherwise. ward is always 0..3.
 * held marks a House block including the lease itself. stalled denotes
 * a shutdown or loss of political support. active marks a funded service.
 * A contested block has a rival offer and remains available. */
uint8_t street_at(uint8_t cell) MINE_BANKED;
uint8_t street_address(uint8_t id) MINE_BANKED;
uint8_t street_ward(uint8_t cell) MINE_BANKED;
uint8_t street_held(uint8_t cell) MINE_BANKED;
uint8_t street_kind(uint8_t cell) MINE_BANKED;
void street_tile(uint8_t cell,StreetTile *t) MINE_BANKED;
/* One concession per district. Control and civic investment are separate. */
enum StreetService { ST_TRAM, ST_GAS, ST_ARCADE, ST_HOSPICE, ST_PRINTER, ST_PATROL };
enum { ST_SERVICE_COST=6 };
typedef struct {
    StreetTile tile;
    uint8_t service, good, cost, sides, support, rent, after;
    uint8_t office, earns, loses;
#ifdef MINE_TRIAL
    uint8_t upkeep, after_upkeep;
#endif
} StreetQuote;
void street_quote(uint8_t cell,StreetQuote *q) MINE_BANKED;
uint8_t street_rent(uint8_t ward) MINE_BANKED;
#ifdef MINE_TRIAL
/* Return the ward's block and concession rent after idle upkeep. */
uint8_t street_idle_rent(uint8_t ward,uint8_t *upkeep) MINE_BANKED;
#endif
uint8_t street_next(uint8_t ward) MINE_BANKED;
/* A ward fits in six rows on one side of the river (at most eight
 * columns including the bridges). The held edge is not a purchase.
 * Lots run from the next deed through the target. Zero means no route. */
enum { ST_ROUTE_MAX=6*8 };
typedef struct {
    uint8_t from, count, lots[ST_ROUTE_MAX];
} StreetRoute;
void street_approach(uint8_t goal,StreetRoute *route) MINE_BANKED;
uint8_t street_order(uint8_t code,uint8_t arg) MINE_BANKED;
uint8_t street_sane(void) MINE_BANKED;
void street_shift(void) MINE_BANKED;
uint8_t street_guard(uint8_t ward) MINE_BANKED;
/* Two healthy sides and an operating service on either earn the
 * privilege. The directory uses the same count and service flag. */
enum StreetOffice { ST_EXCHANGE=4, ST_COUNCIL, ST_COLLEGE, ST_BANK, ST_CLUB };
enum { ST_SIDES=7, ST_LIT=8, ST_PRIVILEGED=16 };
uint8_t street_progress(uint8_t id) MINE_BANKED;
uint8_t street_privilege(uint8_t id) MINE_BANKED;
uint8_t street_office(uint8_t cell) MINE_BANKED;
void page_blocks(void) MINE_BANKED;
void page_approach(void) MINE_BANKED;

#endif
