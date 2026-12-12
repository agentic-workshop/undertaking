#ifndef HOUSE_LETTERPRESS_H
#define HOUSE_LETTERPRESS_H
/* A row of twenty 2bpp tiles. Lay out text using the exact widths of the
 * Codex capitals and new lowercase letters. No text bitmap lives in the ROM. */
static uint8_t measure(const char *s)
{
    uint8_t x = 0;
    while (*s) x += advance[(uint8_t)*s++ - 32u];
    return x ? x - 1u : 0u;
}

static void ink(uint8_t x, uint8_t y, uint8_t color)
{
    uint8_t *p = v.line + (uint16_t)(x & 0xf8u) * 2u + y * 2u;
    uint8_t bit = 128u >> (x & 7u);
    if (color & 1u) *p |= bit;
    if (color & 2u) p[1] |= bit;
}

static void print(uint8_t x, const char *s, uint8_t color)
{
    while (*s) {
        uint8_t index = (uint8_t)*s++ - 32u;
        uint8_t width = advance[index], shift = x & 7u;
        const uint8_t *glyph = face[index][shift];
        uint8_t *p = v.line + (uint16_t)(x & 0xf8u) * 2u;
        if ((uint16_t)x + width > 161u) { v.invalid = 1; return; }
        uint8_t keep = 255u >> shift;
        for (uint8_t r = 0; r < 8u; ++r) {
            uint8_t bits = *glyph++;
            if (bits) {
                uint8_t left = bits & keep;
                if (color & 1u) p[0] |= left;
                if (color & 2u) p[1] |= left;
                uint8_t right = bits ^ left;
                if (right) {
                    if (color & 1u) p[16] |= right;
                    if (color & 2u) p[17] |= right;
                }
            }
            p += 2;
        }
        x += width;
    }
}

#endif
