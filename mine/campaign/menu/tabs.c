#include <string.h>
#include "menu/layout.h"
#include "advances.inc"

static uint8_t width_of(const char *s)
{
    uint8_t w=0;
    while (*s) {
        uint8_t c=*s++;
        w+=(c<32u || c>=32u+sizeof advance) ? 7u : advance[c-32u];
    }
    return w;
}

/* Unpack contextual labels once, before painting either row. A two-space
 * separator leaves a normal word space intact in "Standing bid" and
 * "Permanent works". Legacy short tab sets have no compound labels. */
void menu_tabs(void) MINE_BANKED
{
    char *s=MC.bar;
    uint8_t limit=MC.tabs_y<3u ? 132u : 156u;
    uint8_t after=0;
    uint8_t single=U.page==PG_SCIENCE || U.page==PG_OFFICE;
    for (uint8_t t=0;t<U.tabs && t<MENU_TABS;++t) {
        while (*s==' ' || *s=='[') ++s;
        uint8_t n=0;
        while (*s && *s!=']' && !(*s==' ' && (single || s[1]==' '))) {
            if (n<19u) MC.tab[t][n++]=*s;
            ++s;
        }
        if (*s==']') ++s;
        MC.tab[t][n]=0;
        if (!n) {
            MC.tab[t][0]='1'+t;
            MC.tab[t][1]=0;
        }
    }
    uint16_t total=0;
    for (uint8_t i=0;i<U.tabs && i<MENU_TABS;++i) {
        uint8_t w=width_of(MC.tab[i]);
        MC.slots[i]=w+6u;
        total+=w+6u;
    }
    if (total>limit) {
        for (uint8_t i=0;i<U.tabs;++i) {
            if (i==U.tab) continue;
            uint8_t w=MC.slots[i];
            uint8_t len=strlen(MC.tab[i]);
            while (total>limit && len>3u) {
                MC.tab[i][--len]=0;
                uint8_t now=width_of(MC.tab[i])+6u;
                total-=w-now;
                w=now;
            }
            MC.slots[i]=w;
        }
    }
    uint8_t left=2u;
    for (uint8_t i=0;i<U.tabs && i<MENU_TABS;++i) {
        uint8_t space=total<limit ? (limit-total)/(U.tabs-i) : 0;
        MC.slots[i]+=space;
        MC.positions[i]=left;
        total+=space;
        left+=MC.slots[i];
        after=i+1u;
    }
    if (after!=U.tabs || left>160u) U.invalid=252u;
}

/* The tab rises into its seat. The moving brass point approaches from
 * the side the player pressed. Navigation is live during the motion. */
void menu_turn(void) MINE_BANKED
{
    if (!MN.tab_wave || MC.tabs_y==NONE) return;
    --MN.tab_wave;
    if (MN.tab_wave==3u || !MN.tab_wave) menu_tab_pulse();
    if (!MN.tab_wave) MN.turn=0;
}
