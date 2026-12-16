#ifndef HOUSE_TYPE_H
#define HOUSE_TYPE_H
#include "album.h"
#include "hours/marks.h"
#include <string.h>
#ifdef MINE_BANKED_ROM
#define LOCAL static
#else
#define LOCAL static inline
#endif
/* Keep the string and its compositor in the same ROM bank. Only the
 * finished lines cross banks, in the album above the three mine records. */
static const char *const pit_names[]={
    "Widow's Cut","Greyfriar","Nine Bells","Old Mercy",
    "Red Abbey","Crown Drift","Black Mill","Saint Jude",
    "Vesper Deep","Orphan Hill","The Narrows","Winterhall"
};
static const char *const place_names[]={
    "Iron Depot","Dove Relay","Saint Orra","Ash Chapel","Mount Orra"
};
static const char *const wards[]={"Glassworks","Physic Row","Engine Hall","Seal Court"};
static const char *const wares[]={WARE_CINDER,WARE_SALT,WARE_ICHOR,WARE_GLASS,WARE_TONIC,WARE_COIL,WARE_SEAL};
static const char *const powers[]={"The Bell Below","The Hollow Stag","The Moth Queen"};
static const char *const families[]={"Morel","Falk","Duval","Eberl","Lutz","Weiss","Grau","Sorel"};
static const char *const people[]={
    "Inez Shaw","Mlle. Voss","Herr Kurz","Dame Aster","Abbe Rill","Miss Cato",
    "Lord Fenn","Miss Finch","Sir Ames","Frau Kohl","Dr. Moss","Mme. Arno","Freiherr Eck"
};
#ifdef MINE_HOURS
/* A filed DRY means no connected, intact rig has stock. Only the local
 * survey may say whether the cause was damage, access, or exhaustion. */
static const char *const faults[]={"Open","Lift out","Plant damage","Arrears","Rigs idle","Raid","Fallen"};
#else
static const char *const faults[]={"Open","Lift out","Breach","Arrears","Seam dry","Raid","Fallen"};
#endif
static const char *const agents[]={"Mine","Rail","Ward"};
static const char *const districts[]={"Exchange","Council","College","Exchange Bank","Cinder Club"};
static const char *const loans[]={"None","Repair","Growth","Club","Tithe"};

LOCAL const char *site(uint8_t id)
{
    if (id==CITY_COUNCIL) return "City Regent";
    if (id>=DISTRICT) return wards[id-DISTRICT];
    return id<PITS ? pit_names[R.name[id]] : place_names[id-PITS];
}
LOCAL const char *place(uint8_t p)
{
    if (p==NONE) return "Wild country";
    return p<PITS ? site(p) : place_names[p-PITS];
}
LOCAL const char *person(uint8_t index)
{
#ifdef MINE_HOURS
    return index ? hours_person(index) : "Vacant";
#else
    return index ? people[R.officer[index-1u].name] : "Vacant";
#endif
}
LOCAL const char *ward_name(uint8_t cell)
{
    return cell<WARDS ? wards[cell] : districts[cell-WARDS];
}
LOCAL void add(uint8_t y,const char *s)
{
    char *d=U.line[y];
    uint8_t n=(uint8_t)strlen(d);
    while (*s && n<39u) d[n++]=*s++;
    if (*s) U.invalid=y+1u;
    d[n]=0;
}
LOCAL void row(uint8_t y,const char *s)
{
    U.line[y][0]=0;
    add(y,s);
}
LOCAL void num(uint8_t y,uint16_t n)
{
    char word[6];
    uint8_t i=5;
    word[i]=0;
    do {
        word[--i]='0'+n%10u;
        n/=10u;
    } while (n);
    add(y,word+i);
}
LOCAL void money(uint8_t y,uint16_t n)
{
    add(y,"$");
    num(y,n);
}
LOCAL void gold(uint8_t y,const char *s)
{
    row(y,s);
    U.style[y]=2;
}
LOCAL void headline(uint8_t y,const char *s)
{
    row(y,s);
    U.style[y]=3;
}
LOCAL void art(uint8_t image,uint8_t rows,const char *s)
{
    U.art=image;
    U.start=rows;
    if (s) headline(rows,s);
}
LOCAL void option(uint8_t y,uint8_t op,uint8_t p,const char *s)
{
#ifdef MINE_HOURS
    /* An extra row used to overwrite the first destination in the
     * neighbouring array. Fail layout validation without corrupting it. */
    if (U.choices>=sizeof U.row || y>=18u) { U.invalid=247u; return; }
#endif
    uint8_t i=U.choices++;
    U.row[i]=y;
    U.opcode[i]=op;
    U.param[i]=p;
    U.style[y]=4;
    row(y,s);
}
LOCAL void order(uint8_t y,uint8_t code,uint8_t arg,const char *s)
{
    option(y,OP_ACTION+code,arg,s);
}
LOCAL void review(uint8_t y,uint8_t code,uint8_t arg,const char *s)
{
    option(y,OP_REVIEW+code,arg,s);
}
/* An instant order in a legacy book now uses part of the owner's shift.
 * Show a ticket before debiting materials, time or money. */
#ifdef MINE_HOURS
#define timed_order review
#else
#define timed_order order
#endif
LOCAL void status_line(uint8_t y)
{
#ifdef MINE_HOURS
    gold(y,"House "); money(y,R.cash);
    if (R.crisis && !R.ending) {
        add(y,"  "); num(y,R.clock);
        add(y,R.clock==1u ? " shift left" : " shifts left");
    }
#else
    gold(y,"Shift "); num(y,R.turn);
    add(y,"  House ");
    money(y,R.cash);
    if (R.crisis && !R.ending) { add(y,"  T"); num(y,R.clock); }
#endif
}
LOCAL void caption(uint8_t y,const char *s,uint16_t n)
{
    row(y,s); num(y,n);
}
LOCAL void seed_text(uint8_t y)
{
    char hex[5];
    for (uint8_t i=0;i<4;++i) hex[i]="0123456789ABCDEF"[(R.seed>>(12u-i*4u))&15u];
    hex[4]=0;
    add(y,hex);
}
LOCAL void footer(const char *s)
{
    gold(17,s);
}
LOCAL void hint(uint8_t y,const char *s)
{
    row(y,s); U.style[y]=1;
}
#endif
