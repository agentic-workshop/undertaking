#include <string.h>
#include "menu/layout.h"
#include "hal.h"
#include "face.h"
#if defined(MINE_BANKED_ROM) && !defined(MINE_HOST)
#include <gb/hardware.h>
#endif
#define v house_video
#define HOUSE_LETTERPRESS_MARKS
#include "letterpress.h"
#include "menu/icons.h"
#include "plates.inc"

static void track(uint8_t y)
{
    if (!U.bar || y==17u) return;
    uint8_t pos=y*8u;
    uint8_t scroll=U.scroll,marker=U.marker;
    if (pos<U.first_row) return;
    uint8_t *edge=v.line+19u*16u;
    for (uint8_t r=0;r<8u;++r,++pos,edge+=2) {
        edge[0]|=4u;
        if (pos>=scroll && pos<marker) edge[1]|=14u;
    }
}

static void space_words(char *s)
{
    char *out=s;
    while (*s) {
        char c=*s++;
        if (c==' ') while (*s==' ') ++s;
        *out++=c;
    }
    *out=0;
}

static uint8_t fit(char *s,uint8_t maximum)
{
    uint8_t w=measure(s);
    if (w>maximum) { space_words(s); w=measure(s); }
    return w;
}

/* The plate already contains the button fill. Ink the four visible
 * glyph rows directly into their final tile positions. */
static const uint8_t masks[8]={255u,127u,63u,31u,15u,7u,3u,1u};

#if defined(MINE_BANKED_ROM) && !defined(MINE_HOST)
/* SDCC passes the glyph in DE, the tile in BC and the mask and mode on
 * its stack. One pass per tile avoids recalculating the 16-byte stride. */
static void glyph(const uint8_t *bits,uint8_t *p,uint8_t keep,uint8_t cut) __naked
{
    bits; p; keep; cut;
    __asm
        ldhl sp, #2
        push de
        ld e, c
        ld d, b
        ld c, (hl)
        inc hl
        ld a, (hl)
        pop hl
        or a
        jr nz, 00305$

        ld a, c
        inc a
        jr z, 00304$
        push hl
        push de
        call 00302$
        pop de
        pop hl
        ld a, e
        add #16
        ld e, a
        jr nc, 00301$
        inc d
    00301$:
        ld a, c
        cpl
        ld c, a
        call 00302$
        jr 00310$
    00304$:
        call 00302$
        jr 00310$
    00302$:
        ld b, #4
    00303$:
        ld a, (hl+)
        and c
        push bc
        ld c, a
        ld a, (de)
        or c
        ld (de), a
        inc de
        ld a, (de)
        or c
        ld (de), a
        inc de
        pop bc
        dec b
        jr nz, 00303$
        ret

    00305$:
        ld a, c
        inc a
        jr z, 00311$
        push hl
        push de
        call 00307$
        pop de
        pop hl
        ld a, e
        add #16
        ld e, a
        jr nc, 00306$
        inc d
    00306$:
        ld a, c
        cpl
        ld c, a
        call 00307$
        jr 00310$
    00311$:
        call 00307$
        jr 00310$
    00307$:
        ld b, #4
    00308$:
        ld a, (hl+)
        and c
        cpl
        push bc
        ld c, a
        ld a, (de)
        and c
        ld (de), a
        inc de
        ld a, (de)
        and c
        ld (de), a
        inc de
        pop bc
        dec b
        jr nz, 00308$
        ret
    00310$:
        pop hl
        pop af
        jp (hl)
    __endasm;
}

/* Skip the slow general 16-bit multiply for the 64-byte glyph array. */
static const uint8_t *letter_face(uint8_t index,uint8_t offset) __naked
{
    index; offset;
    __asm
        ld b, a
        ld a, e
        ld c, a
        ld a, b
        rrca
        rrca
        ld b, a
        and #0xc0
        or c
        ld e, a
        ld a, b
        and #0x3f
        ld d, a
        ld hl, #_face
        add hl, de
        ld c, l
        ld b, h
        ret
    __endasm;
}
#else
static void glyph(const uint8_t *bits,uint8_t *p,uint8_t keep,uint8_t cut)
{
    for (uint8_t r=0;r<4u;++r,p+=2) {
        uint8_t a=*bits++;
        uint8_t l=a&keep,h=a&~keep;
        if (cut) {
            p[0]&=~l; p[1]&=~l;
            if (h) { p[16]&=~h; p[17]&=~h; }
        } else {
            p[0]|=l; p[1]|=l;
            if (h) { p[16]|=h; p[17]|=h; }
        }
    }
}

static const uint8_t *letter_face(uint8_t index,uint8_t offset)
{
    return face[index][offset>>3]+(offset&7u);
}
#endif

static void split_text(uint8_t x,const char *s,uint8_t lower,uint8_t cut)
{
    uint8_t line=lower ? 0u : 8u;
    uint8_t skip=lower ? 4u : 0u;
    for (;;) {
        uint8_t c=(uint8_t)*s;
        if (!c) break;
        if (c==' ') { x+=advance[0]; ++s; continue; }
        uint8_t shift=x&7u;
        uint8_t *p=v.line+((uint16_t)(x&248u)<<1)+line;
        uint8_t keep=(x<152u) ? masks[shift] : 255u;
        if (c>=32u && c<32u+sizeof advance && c!='[' && c!=']') {
            uint8_t index=c-32u;
            glyph(letter_face(index,shift*8u+skip),p,keep,cut);
            x+=advance[index];
            ++s;
        } else {
            c=letter(&s);
            if (c<WARE_MARK) glyph(letter_face(c-32u,shift*8u+skip),p,keep,cut);
            else {
                uint8_t mark[4]={0,0,0,0};
                for (uint8_t r=0;r<4u && r+skip<7u;++r) {
                    uint8_t a=mark_face[c-WARE_MARK][r+skip];
                    mark[r]=(a>>shift)|(a<<(8u-shift));
                }
                glyph(mark,p,keep,cut);
            }
            x+=letter_width(c);
        }
    }
}

static void button(uint8_t y,uint8_t lower)
{
    uint8_t n=MC.source[y];
    uint8_t active=n==U.cursor;
    char *s=U.line[U.row[n]];
    if (s[0]=='[' && s[1]=='i' && s[2]==']') s+=3;
    while (*s==' ') ++s;
    uint8_t w=MC.width[n];
    if (!w) MC.width[n]=w=fit(s,131u);
    uint8_t x=w<=131u ? 19u : w<=140u ? 11u : 5u;
    memcpy(v.line,plates[active*2u+lower],sizeof v.line);
    if (w+x>153u) { U.invalid=U.row[n]+1u; return; }
    split_text(x,s,lower,active);
    if (x==19u) {
        const uint8_t *shape=die[icon_for(U.opcode[n])]+(lower ? 4u : 0u);
        uint8_t *p=v.line+16u+(lower ? 0u : 8u);
        for (uint8_t r=0;r<4u;++r,p+=2) {
            uint8_t bits=shape[r];
            if (active) p[0]&=~bits;
            p[1]=active ? p[1]&~bits : p[1]|bits;
        }
    }
}

/* One clipped horizontal span. Inverting the high plane punches the
 * type out of the brass tab, and the low plane is cleared under it. */
static void tip(uint8_t *p,uint8_t mask,uint8_t colour)
{
    if (!colour) { p[0]&=~mask; p[1]^=mask; }
    else {
        if (colour&1u) p[0]|=mask;
        if (colour&2u) p[1]|=mask;
    }
}

static void hairline(uint8_t y,uint8_t x,uint8_t end,uint8_t colour)
{
    if (x>=end) return;
    uint8_t left=x>>3,last=(end-1u)>>3;
    uint8_t mask=masks[x&7u];
    uint8_t tail=(uint8_t)~(masks[(end-1u)&7u]>>1);
    uint8_t *p=v.line+((uint16_t)left<<4)+y*2u;
    if (left==last) { tip(p,mask&tail,colour); return; }
    tip(p,mask,colour);
    p+=16;
    uint8_t count=last-left-1u;
    switch (colour) {
    case 0: while (count--) { p[0]=0; p[1]^=255u; p+=16; } break;
    case 1: while (count--) { p[0]=255u; p+=16; } break;
    case 2: while (count--) { p[1]=255u; p+=16; } break;
    default: while (count--) { p[0]=p[1]=255u; p+=16; } break;
    }
    tip(p,tail,colour);
}

/* Raised brass active tab, recessed plum neighbouring tabs. */
static void tabs(uint8_t lower,uint8_t left,uint8_t right)
{
    uint8_t drop=MN.tab_wave>3u ? 2u : MN.tab_wave ? 1u : 0u;
    for (uint8_t i=0;i<U.tabs;++i) {
        uint8_t x=MC.positions[i],w=MC.slots[i];
        if (x>=right || (uint16_t)x+w<=left) continue;
        uint8_t width=measure(MC.tab[i]);
        if (width>w || (uint16_t)x+w>160u) { U.invalid=252u; return; }
        uint8_t a=x+(w-width)/2u;
        split_text(a,MC.tab[i],lower,0);
        uint8_t end=x+w-1u;
        uint8_t chosen=i==U.tab;
        uint8_t base=chosen ? drop : 2u;
        for (uint8_t r=0;r<8u;++r) {
            uint8_t row=r+(lower ? 8u : 0u);
            if (row<base || row==15u) continue;
            uint8_t d=row-base;
            uint8_t inset=d==0 ? 3u : d==1 ? 1u : 0u;
            uint8_t colour=!chosen ? 1u : !d ? 3u : row>=12u ? 2u : 0u;
            hairline(r,x+inset,end-inset,colour);
        }
        if (lower && chosen && MN.tab_wave) {
            uint8_t pos=MN.turn==1u ? end-4u : x+3u;
            ink(pos,5,3); ink(pos+1,5,3);
        }
    }
    if (lower) hairline(6u,1u,MC.tabs_y<3u ? 134u : 159u,2);
}

static void label(uint8_t style,uint8_t y)
{
    uint8_t width=y<3u ? 130u : 151u;
    char *s=style==INK_TITLE ? MC.title : style==INK_SUB ? MC.subtitle_text : U.line[17];
    uint8_t w=fit(s,width);
    uint8_t marks=w<=width;
    if (!marks) w=measure_run(s,0);
    if (w>width) {
        if (style!=INK_FOOT && w<=154u && y>=3u) width=155u;
        else { U.invalid=y+1u; return; }
    }
    uint8_t x=style==INK_FOOT ? (160u-w)>>1 : style==INK_SUB ? 5u : (width-w)/2u+3u;
    if (style==INK_TITLE && x>10u) {
        hairline(3u,3u,x-6u,1u);
        hairline(3u,x+w+5u,width+3u,1u);
        ink(x-5u,3,2); ink(x-6u,2,2); ink(x-6u,4,2);
        ink(x+w+4u,3,2); ink(x+w+5u,2,2); ink(x+w+5u,4,2);
    }
    print_run(x,s,style==INK_SUB ? 3u : 2u,marks);
}

#if defined(MINE_BANKED_ROM) && !defined(MINE_HOST)
/* DMA must finish before VBlank can change VBK or the view. Start on
 * mode 2 and reserve the last 24 visible lines for interrupt and setup
 * latency. VBlank can instead accept a short general-purpose transfer. */
static void copy_tiles(uint8_t bank,uint8_t first,uint8_t count,const uint8_t *data)
{
    uint8_t lcd=LCDC_REG;
    uint16_t source=(uint16_t)data;
    uint16_t dest=(lcd&LCDCF_BG8000 ? 0x8000u : first<128u ? 0x9000u : 0x8000u)+((uint16_t)first<<4);
    uint8_t prior=VBK_REG;
    VBK_REG=bank;
    HDMA1_REG=source>>8;
    HDMA2_REG=(uint8_t)source;
    HDMA3_REG=dest>>8;
    HDMA4_REG=(uint8_t)dest;
    uint8_t line=LY_REG;
    if (!(lcd&LCDCF_ON) || (line>=144u && line<=150u)) {
        HDMA5_REG=count-1u;
    } else if (line<120u) {
        while ((STAT_REG&3u)!=2u) { }
        HDMA5_REG=HDMA5F_MODE_HBL|(count-1u);
        while (!(HDMA5_REG&128u)) { }
    } else {
        hal_zoom_bg_pattern(bank,first,count,data);
    }
    VBK_REG=prior;
}

static void put_tiles(uint8_t bank,uint8_t first,uint8_t count,const uint8_t *data)
{
    if (!(LCDC_REG&LCDCF_BG8000) && first<128u && count>128u-first) {
        uint8_t before=128u-first;
        copy_tiles(bank,first,before,data);
        copy_tiles(bank,128u,count-before,data+((uint16_t)before<<4));
    } else copy_tiles(bank,first,count,data);
}
#else
#define put_tiles hal_zoom_bg_pattern
#endif

static uint8_t row_tile(uint8_t y)
{
    return y>=10u ? 96u+(y-10u)*20u : y*20u+(U.start==5u ? 28u : 0u);
}

void menu_row(uint8_t y,uint8_t map) MINE_BANKED
{
    uint8_t bank=y>=10u;
    uint8_t tile=row_tile(y);
    if (map) {
        uint8_t ids[20],attrs[20];
        for (uint8_t i=0;i<20u;++i) { ids[i]=tile+i; attrs[i]=bank<<3; }
        hal_window_row(0,y,20,ids,attrs);
    }
    uint8_t type=MC.style[y];
    if (type!=INK_BUTTON && type!=INK_BEVEL) memset(v.line,0,sizeof v.line);
    switch (type) {
    case INK_TITLE: case INK_SUB: case INK_FOOT: label(type,y); break;
    case INK_TABS: case INK_TABS_END: tabs(type==INK_TABS_END,0,160u); break;
    case INK_BUTTON: case INK_BEVEL: button(y,type==INK_BEVEL); break;
    case INK_INFO: {
        uint8_t n=MC.source[y];
        char *s=U.line[U.row[n]];
        /* Share the same single-row brass focus with the first ride,
         * the offer at the bank and the pre-campaign ledger. */
        house_button(s,n==U.cursor);
        break;
    }
    case INK_THIN:
        hairline(3u,4u,151u,1u);
        hairline(3u,7u,15u,2u);
        break;
    case INK_BODY: {
        uint8_t source=MC.source[y];
        const char *s=U.line[source];
        if (!strncmp(s,"[i]",3u)) s+=3;
        while (*s==' ') ++s;
        uint8_t w=measure(s);
        uint8_t limit=y<3u ? 128u : 152u;
        uint8_t marks=w<=limit;
        if (!marks) w=measure_run(s,0);
        if (w>limit) { U.invalid=source+1u; break; }
        print_run(5u,s,U.style[source]==2u || U.style[source]==3u ? 2u : 3u,marks);
        break;
    }
    case INK_SPACE: break;
    default:
        if (y==2u && MC.tabs_y==NONE) hairline(3u,3u,133u,1u);
        break;
    }
    track(y);
    if (v.invalid && !U.invalid) U.invalid=y+1u;
    put_tiles(bank,tile,20u,v.line);
}

/* The animation changes only the raised tab. Include neighbours that
 * share its edge tiles, then upload just the affected tile span. */
void menu_tab_pulse(void) MINE_BANKED
{
    uint8_t x=MC.positions[U.tab];
    uint8_t end=x+MC.slots[U.tab];
    if (end<=x || end>160u) return;
    uint8_t left=x>>3,right=(end-1u)>>3;
    uint8_t count=right-left+1u;
    for (uint8_t lower=0;lower<2u;++lower) {
        uint8_t y=MC.tabs_y+lower;
        memset(v.line,0,sizeof v.line);
        tabs(lower,left*8u,(right+1u)*8u);
        put_tiles(y>=10u,row_tile(y)+left,count,v.line+((uint16_t)left<<4));
    }
}

void menu_repaint(void) MINE_BANKED
{
    if (U.cursor==MC.lit && MN.offset==MC.draw) return;
    uint8_t old=MC.lit,offset=MC.draw;
    char footer[sizeof U.line[17]];
    strcpy(footer,U.line[17]);
    menu_set_focus(0);
    if (offset!=MN.offset) {
        for (uint8_t y=MC.top;y<17u;++y) menu_row(y,0);
    } else {
        for (uint8_t n=0;n<U.choices;++n) if (n==old || n==U.cursor) {
            uint8_t y=MC.focus[n];
            if (y<16u) { menu_row(y,0); menu_row(y+1u,0); }
        }
        if (MC.bottom)
            for (uint8_t y=MC.bottom;y<17u;++y) menu_row(y,0);
    }
    if (strcmp(footer,U.line[17])) menu_row(17u,0);
}
