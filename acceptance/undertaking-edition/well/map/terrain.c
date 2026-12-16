/* Exercise the actual seeded deeds and street model without the renderer. */
#include <assert.h>
#include <stdio.h>
#include "streets.h"
#include "hours/hours.h"

Realm realm;
Claim claims[PITS];

/* The survey initializes street geometry before these unrelated systems. */
void hours_init(uint8_t legacy) { (void)legacy; }
void campaign_market(void) { }

static void canal(uint8_t cell,uint8_t links)
{
    StreetTile t;
    street_tile(cell,&t);
    assert(t.id==NONE && street_at(cell)==NONE && t.kind==ST_CANAL);
    assert(t.river==links && t.roads==0);
    assert(!t.held && !street_held(cell) && !t.active && !t.contested);

    StreetRoute route;
    street_approach(cell,&route);
    assert(!route.count && route.from==NONE);

    /* A folio with a forged title on this bend cannot be a loaded deed. */
    R.city_data[t.ward]=1;
    R.blocks[cell>>3]=1u<<(cell&7u);
    assert(!street_sane());
    R.blocks[cell>>3]=0;
    R.city_data[t.ward]=0;
}

int main(void)
{
    assert(ST_WELL_CELL+STREET_COLS==71 && ST_CENTRAL_CELL-STREET_COLS==71);
    unsigned well_east=0,station_east=0;
    for (unsigned seed=0;seed<65536u;++seed) {
        campaign_start(seed);
        R.where=CITY;
        for (uint8_t ward=0;ward<WARDS;++ward) {
            R.site[DISTRICT+ward].owned=1;
            R.votes[ward]=1;
        }
        assert(street_address(ST_EXCHANGE)==71 && street_sane());
        for (uint8_t id=0;id<=ST_CLUB;++id) {
            uint8_t cell=street_address(id);
            assert(cell<STREET_CELLS && street_at(cell)==id);
        }
        assert(street_address(ST_CLUB+1)==NONE);
        uint8_t well=seed&2048u ? ST_E : ST_W;
        uint8_t station=seed&8192u ? ST_E : ST_W;
        well_east+=well==ST_E;
        station_east+=station==ST_E;
        for (R.city_stage=0;R.city_stage<3u;++R.city_stage) {
            canal(ST_WELL_CELL,well|ST_S);
            canal(ST_CENTRAL_CELL,station|ST_N);
            assert(street_sane());
        }
    }
    printf("{\"seeds\":65536,\"development_stages\":3,\"civic_ids\":9,"
           "\"well_east\":%u,\"station_east\":%u,\"passed\":true}\n",well_east,station_east);
    return 0;
}
