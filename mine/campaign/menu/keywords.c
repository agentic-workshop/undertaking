#include "menu/layout.h"
#include "aliases.inc"

/* Terms on a generated order or work sheet can include amounts, names
 * and live states. Match full words only and take the longest phrase.
 * The static Codex uses the same spelling table at build time. */
static uint8_t lower(uint8_t c)
{
    return c>='A' && c<='Z' ? c+32u : c;
}
static uint8_t word_character(uint8_t c)
{
    c=lower(c);
    return (c>='a' && c<='z') || (c>='0' && c<='9');
}
uint8_t menu_keyword(const char *s,uint8_t *ref) MINE_BANKED
{
    uint8_t c=lower(*s);
    if (c<'a' || c>'z') return 0;
    c-='a';
    uint16_t end=buckets[c+1u];
    for (uint16_t i=buckets[c];i<end;++i) {
        const char *name=keywords[i];
        if ((uint8_t)name[1]!=lower(s[1])) continue;
        uint8_t n=2;
        while (name[n] && (uint8_t)name[n]==lower(s[n])) ++n;
        if (!name[n] && !word_character(s[n])) {
            *ref=destinations[i];
            return n;
        }
    }
    return 0;
}
