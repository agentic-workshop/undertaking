#ifndef MINE_ZOOM_OBJECTS_H
#define MINE_ZOOM_OBJECTS_H

#include <stdint.h>

#include "banking.h"
#include "render.h"

enum {
    ZOOM_OAM_CAPACITY = 40,
    ZOOM_OAM_LINE_LIMIT = 10,
    ZOOM_OAM_FIELD_HEIGHT = 128
};

typedef struct {
    uint8_t count;
    uint8_t scanline[ZOOM_OAM_FIELD_HEIGHT];
} ZoomObjectBudget;

typedef struct {
    uint8_t slot, x, y;
} ZoomObjectPosition;

typedef struct {
    uint8_t y, x, tile, attr;
} ZoomObject;

typedef struct {
    int8_t x, y;
    uint8_t tile, attr;
} ZoomObjectPiece;

typedef struct {
    int16_t x, y;
    const ZoomObjectPiece *pieces;
    uint8_t count;
} ZoomObjectStamp;

/* Zero the budget at frame start. Reserve cues before decoration.
 * A null panel leaves the whole field available. Positions are screen pixels
 * at input and native OAM coordinates at output. */
uint8_t zoom_object_reserve(ZoomObjectBudget *budget, const PanelBounds *panel,
                            int16_t x, int16_t y, ZoomObjectPosition *position) MINE_BANKED;

/* Append an ordered stamp to a 40-entry OAM staging buffer. Clip individual
 * pieces. If any visible piece exceeds a cap, roll back the entire stamp so
 * the same anchor can retry with its compact art. Read only [0, budget->count)
 * from oam. Returns the number of pieces appended. */
uint8_t zoom_object_stamp(ZoomObjectBudget *budget, const PanelBounds *panel,
                          const ZoomObjectStamp *stamp, ZoomObject *oam) MINE_BANKED;

#endif
