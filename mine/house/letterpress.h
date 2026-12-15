#ifndef HOUSE_LETTERPRESS_H
#define HOUSE_LETTERPRESS_H
#ifdef HOUSE_LETTERPRESS_MARKS
#include "hours/marks.h"

static uint8_t letter(const char **s)
{
    uint8_t c=(uint8_t)*(*s)++;
    if (c=='[') {
        if ((*s)[0]=='i' && (*s)[1]==']') { *s+=2; return INFO_MARK; }
        return OPEN_MARK;
    }
    if (c==']') return CLOSE_MARK;
    if ((c>=32u && c<32u+sizeof advance) || (c>=WARE_MARK && c<=CLOSE_MARK)) return c;
    return '?';
}

static uint8_t letter_width(uint8_t c)
{
    return c>=WARE_MARK ? mark_advance[c-WARE_MARK] : advance[c-32u];
}

static uint8_t measure_run(const char *s,uint8_t wares)
{
    uint16_t x=0;
    while (*s) {
        uint8_t c=letter(&s);
        if (wares || c<WARE_MARK || c>=INFO_MARK) x+=letter_width(c);
    }
    return x>255u ? 255u : x ? (uint8_t)x-1u : 0u;
}
#endif

/* A row of twenty 2bpp tiles. Lay out text using the exact widths of the
 * Codex capitals and new lowercase letters. No text bitmap lives in the ROM. */
static uint8_t measure(const char *s)
{
#ifdef HOUSE_LETTERPRESS_MARKS
    return measure_run(s,1u);
#else
    uint8_t x = 0;
    while (*s) x += advance[(uint8_t)*s++ - 32u];
    return x ? x - 1u : 0u;
#endif
}

static void ink(uint8_t x, uint8_t y, uint8_t color)
{
    uint8_t *p = v.line + (uint16_t)(x & 0xf8u) * 2u + y * 2u;
    uint8_t bit = 128u >> (x & 7u);
    if (color & 1u) *p |= bit;
    if (color & 2u) p[1] |= bit;
}

#ifdef HOUSE_LETTERPRESS_MARKS
static void print_run(uint8_t x,const char *s,uint8_t color,uint8_t wares)
#else
static void print(uint8_t x, const char *s, uint8_t color)
#endif
{
    while (*s) {
#ifdef HOUSE_LETTERPRESS_MARKS
        uint8_t c=letter(&s);
        if (c>=WARE_MARK) {
            if (!wares && c<INFO_MARK) continue;
            uint8_t mark=c-WARE_MARK;
            uint8_t width=mark_advance[mark];
            if ((uint16_t)x+width>161u) { v.invalid=1; return; }
            for (uint8_t r=0;r<7u;++r) {
                uint8_t bits=mark_face[mark][r];
                for (uint8_t i=0;bits;++i,bits<<=1u)
                    if (bits&128u) ink(x+i,r,color);
            }
            x+=width;
            continue;
        }
        uint8_t index=c-32u;
#else
        uint8_t index = (uint8_t)*s++ - 32u;
#endif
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

#ifdef HOUSE_LETTERPRESS_MARKS
static void print(uint8_t x,const char *s,uint8_t color)
{
    print_run(x,s,color,1u);
}
#endif

#endif
