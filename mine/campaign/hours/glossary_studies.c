#include "type.h"
#include "menu/layout.h"
#include "menu/metrics.h"
#include "glossary_print.h"
#include "research.h"
#include "hours/workers.h"
#include "hours/field.h"
#include "hours/beasts.h"
#include "hal.h"
#include "bestiary.inc"

/* Caption links use the same reticle and bookmark as body terms.
 * Keep the plate in place and highlight only the name of the stat. */
static void stat_link(uint8_t y,uint8_t target,uint8_t x,const char *name)
{
    uint8_t i=U.choices;
    if (i>=12u) { U.invalid=248; return; }
    ++U.choices;
    while (i && U.row[i-1u]>y) {
        U.row[i]=U.row[i-1u];
        U.opcode[i]=U.opcode[i-1u];
        U.param[i]=U.param[i-1u];
        MC.x[i]=MC.x[i-1u];
        MC.width[i]=MC.width[i-1u];
        --i;
    }
    U.style[y]=8u;
    U.row[i]=y;
    U.opcode[i]=PG_MANUAL;
    U.param[i]=target;
    MC.x[i]=x;
    MC.width[i]=menu_width(name)+7u;
}

void hours_manual_rank(uint8_t tech) MINE_BANKED
{
    if (!R.ready || tech>=HX_TOTAL) return;
    uint8_t level=hours_level(tech);
    caption(2,"\207Rank ",level); add(2,"/5");
    stat_link(2,HI_TECH,5u,"Rank");
    if (level==HOURS_LEVELS) { add(2,"    Complete"); return; }
    add(2,"    Next "); money(2,hours_research_cost(tech));
    uint8_t need=hours_research_prereq(tech);
    if (need!=NONE) {
        char name[12];
        hours_research_name(need,name);
        row(15,"Requires \207"); add(15,name); add(15," rank ");
        stat_link(15,HI_TECH_BASE+need,5u+menu_width("Requires "),name);
        num(15,hours_research_minimum(tech));
    }
}

void hours_creature_caption(uint8_t kind) MINE_BANKED
{
    static const uint8_t hp[]={6,5,12,4,9,13,19};
    static const uint8_t blows[]={2,1,4,1,3,3,5};
    static const char *const gait[]={"Steady pace","Fast","Slow","Very fast","Slow","Shove 1 square","Shove 2 squares"};
    MN.paint=MENU_PLATE;
    U.art=CREATURE_ART+kind;
    gold(0,"BESTIARY");
    U.style[1]=2;
    uint8_t enemy=hours_creature_slot();
    if (enemy<SIM_ENEMY_CAPACITY && U.flags && mine_sim.enemies[enemy].kind==kind+1u) {
        caption(3,"\207Health ",mine_sim.enemies[enemy].hp);
        add(3,"/"); num(3,hp[kind]);
    } else caption(3,"\207Max health ",hp[kind]);
    caption(4,"\207Hit strength ",blows[kind]);
    stat_link(3,HI_HEALTH,63u,U.line[3][1]=='M' ? "Max health" : "Health");
    stat_link(4,HI_HIT_STRENGTH,63u,"Hit strength");
    row(5,gait[kind]);
    if (U.leaves>1u) {
        gold(6,"Page 1 of "); num(6,U.leaves);
    }
}

/* The creature picture uses six rows of spare bank-one BG patterns
 * below the clock face. Type and the moving pointer use no portrait OAM. */
void menu_creature_picture(uint8_t kind) MINE_BANKED
{
    static const uint16_t paper[]={4130,10509,10909,23455};
    uint16_t palettes[20];
    uint8_t ids[6],attr[6];
    uint8_t slot=hours_creature_slot();
    uint8_t varied=U.flags && slot<SIM_ENEMY_CAPACITY &&
        mine_sim.enemies[slot].kind==kind+1u && HOURS_CHASM(mine_sim.seed,slot);
    const uint8_t *attributes=varied ? chasm_attrs[kind] : creature_attrs[kind];
    memcpy(palettes,paper,sizeof paper);
    memcpy(palettes+4,varied ? chasm_palettes[kind] : creature_palettes[kind],32u);
    hal_bg_palettes(5u,palettes);
    hal_zoom_bg_pattern(1u,0,36u,varied ? chasm_tiles[kind] : creature_tiles[kind]);
    for (uint8_t y=0;y<6u;++y) {
        for (uint8_t x=0;x<6u;++x) {
            uint8_t i=y*6u+x;
            ids[x]=i;
            attr[x]=9u+attributes[i];
        }
        hal_window_row(1u,1u+y,6u,ids,attr);
    }
}
