/* The engravings stay in their own cartridge bank. Panning the camera
 * changes the references to the plates, without a pattern upload. */
#include "atlas.h"
#include "hal.h"
#define ATLAS_PLATES
#include "atlas_ink.inc"

enum { TILE_BYTES=16, FOLD_CAP=256, DETAIL_CAP=343 };
typedef char DetailFits[sizeof survey_face<=DETAIL_CAP*TILE_BYTES ? 1 : -1];
typedef char FoldFits[sizeof survey_fold<=FOLD_CAP*TILE_BYTES ? 1 : -1];

void atlas_load(uint8_t fold) MINE_BANKED
{
    hal_bg_palettes(8u,survey_inks);
    for (uint8_t i=0;i<3u;++i) hal_obj_palette(i+3u,survey_lamps+i*4u);
    hal_extra_obj(16u,sizeof survey_objects/TILE_BYTES,survey_objects);
    const uint8_t *ink=fold ? survey_fold : survey_face;
    hal_zoom_bg_pattern(0,0,128u,ink);
    hal_zoom_bg_pattern(0,128u,fold ? sizeof survey_fold/TILE_BYTES-128u : 128u,ink+128u*TILE_BYTES);
    if (!fold) {
#ifdef MINE_HOURS
        hal_zoom_bg_pattern(1,0,AT_CAMEO-256u,survey_face+256u*TILE_BYTES);
        hal_zoom_bg_pattern(1,SURVEY_CAMEOS-256u,sizeof survey_face/TILE_BYTES-AT_CAMEO,
                            survey_face+AT_CAMEO*TILE_BYTES);
#else
        hal_zoom_bg_pattern(1,0,sizeof survey_face/TILE_BYTES-256u,survey_face+256u*TILE_BYTES);
#endif
    }
}

/* The survey is dotted on open ground and solid over paid track.
 * Darken a pixel either side to separate it from crossing traffic.
 * Two sets of quote tiles keep the previous survey visible until the
 * new map is ready. A mirrored plate takes the mirrored mask. */
void atlas_project(uint8_t tile,uint8_t plate,uint8_t mask) MINE_BANKED
{
    uint8_t proof[TILE_BYTES];
    const uint8_t *base=survey_fold+(uint16_t)plate*TILE_BYTES;
    const uint8_t *pins=survey_fold+(uint16_t)(AT_GRID+mask)*TILE_BYTES;
    for (uint8_t i=0;i<16;i+=2u) {
        uint8_t path=pins[i+1u];
        uint8_t pin=i==6u ? 0xeeu : (i&6u)==2u ? 0u : 0xffu;
        uint8_t bits=path&(pin|base[i+1u]);
        uint8_t erase=plate>=AT_GRID+64u ? 0 : path|(path<<1)|(path>>1);
        proof[i]=(base[i]&~erase)|bits;
        /* A complete switch has six arms. Only those on the quoted
         * route should light up. Keep the station ring intact. */
        uint8_t keep=plate>=AT_GRID+64u ? base[i] : 0u;
        if (plate>=AT_GRID+128u) keep=i==4u || i==10u ? 0xf0u : 0u;
        proof[i+1u]=(base[i+1u]&keep)|bits;
    }
    hal_zoom_bg_pattern(1,tile,1,proof);
}
