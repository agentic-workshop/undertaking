#include "zoom_objects.h"

/* Compile in bank 7 with the renderer. */
enum {
    OBJECT_PIXELS = 8,
    FIELD_WIDTH = 160,
    OAM_X_BIAS = 8,
    OAM_Y_BIAS = 16
};

enum {
    OBJECT_CLIPPED,
    OBJECT_FULL,
    OBJECT_RESERVED
};

static uint8_t first_scanline(int16_t y)
{
    return y < 0 ? 0u : (uint8_t)y;
}

static uint8_t reserve(ZoomObjectBudget *budget, const PanelBounds *panel,
                       int16_t x, int16_t y, ZoomObjectPosition *position)
{
    uint16_t biased_x = (uint16_t)x + OAM_X_BIAS, biased_y = (uint16_t)y + OAM_Y_BIAS;
    uint8_t oam_x, oam_y;
    uint8_t first, last, lines;
    uint8_t *start, *line;

    /* Test in native OAM coordinates so all remaining bounds fit in bytes. */
    if (biased_x - 1u >= FIELD_WIDTH + OBJECT_PIXELS - 1u ||
        biased_y - 9u >= ZOOM_OAM_FIELD_HEIGHT) return OBJECT_CLIPPED;
    oam_x = (uint8_t)biased_x;
    oam_y = (uint8_t)biased_y;
    if (panel && panel->width && panel->height &&
        x < (panel->x + panel->width) * OBJECT_PIXELS &&
        x + OBJECT_PIXELS > panel->x * OBJECT_PIXELS &&
        y < (panel->y + panel->height) * OBJECT_PIXELS &&
        y + OBJECT_PIXELS > panel->y * OBJECT_PIXELS) return OBJECT_CLIPPED;
    if (budget->count >= ZOOM_OAM_CAPACITY) return OBJECT_FULL;
    first = oam_y <= OAM_Y_BIAS ? 0u : oam_y - OAM_Y_BIAS;
    last = oam_y - OBJECT_PIXELS;
    lines = last - first;
    line = start = &budget->scanline[first];
    do {
        if (*line++ >= ZOOM_OAM_LINE_LIMIT) return OBJECT_FULL;
    } while (--lines);
    lines = last - first;
    do {
        ++*start++;
    } while (--lines);
    position->slot = budget->count++;
    position->x = oam_x;
    position->y = oam_y;
    return OBJECT_RESERVED;
}

uint8_t zoom_object_reserve(ZoomObjectBudget *budget, const PanelBounds *panel,
                            int16_t x, int16_t y, ZoomObjectPosition *position)
{
    return reserve(budget, panel, x, y, position) == OBJECT_RESERVED;
}

static void unreserve_stamp(ZoomObjectBudget *budget, uint8_t start,
                            const ZoomObject *oam)
{
    while (budget->count > start) {
        int16_t y = (int16_t)oam[--budget->count].y - OAM_Y_BIAS;
        uint8_t line = first_scanline(y);
        uint8_t last = (uint8_t)(y + OBJECT_PIXELS);
        for (; line < last; ++line) --budget->scanline[line];
    }
}

uint8_t zoom_object_stamp(ZoomObjectBudget *budget, const PanelBounds *panel,
                          const ZoomObjectStamp *stamp, ZoomObject *oam)
{
    uint8_t start = budget->count;
    uint8_t i;

    /* Reject anchors too far away for any signed piece offset to be visible.
     * This also bounds addition on the 16-bit native C compiler. */
    if (stamp->x <= -OBJECT_PIXELS - INT8_MAX || stamp->x >= FIELD_WIDTH - INT8_MIN ||
        stamp->y <= -OBJECT_PIXELS - INT8_MAX ||
        stamp->y > ZOOM_OAM_FIELD_HEIGHT - OBJECT_PIXELS - INT8_MIN) return 0u;

    for (i = 0; i < stamp->count; ++i) {
        const ZoomObjectPiece *piece = &stamp->pieces[i];
        ZoomObjectPosition position;
        uint8_t result = reserve(budget, panel, stamp->x + piece->x,
                                 stamp->y + piece->y, &position);
        if (result == OBJECT_FULL) {
            unreserve_stamp(budget, start, oam);
            return 0u;
        }
        if (result == OBJECT_RESERVED) {
            ZoomObject *object = &oam[position.slot];
            object->y = position.y;
            object->x = position.x;
            object->tile = piece->tile;
            object->attr = piece->attr;
        }
    }
    return budget->count - start;
}
