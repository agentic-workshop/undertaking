#include "type.h"
#include "menu/layout.h"
#include "glossary_print.h"
#include "codex/reader/reader.h"
#include "codex_pages.h"

typedef struct { uint16_t first; uint8_t count; } LeafRange;
#include "book.inc"

/* Keep the illustration, plate, title and instrument captions that belong
 * to the original article. Body copy is reflowed offline, including every
 * information plaque. A continuation has no duplicate engraving. */
void book_source(uint8_t original) MINE_BANKED
{
    uint8_t leaf=U.leaf,ref=U.ref;
    read_leaf(ref,original&127u,R.ready && R.crisis);
    uint8_t y=U.start;
    if (original&128u) {
        strcpy(U.line[0],U.line[y]);
        U.style[0]=3;
        U.art=U.start=reading.plate=0;
        y=0;
    }
    U.leaf=leaf;
    reading.list=0;
    for (uint8_t i=y+1u;i<18u;++i) {
        if (reading.plate && i==11u && U.style[i]==CAPTION_ROW) continue;
        U.line[i][0]=U.style[i]=0;
    }
}

static void position(uint8_t y)
{
    gold(y,"");
    if (U.page==PG_LESSON) add(y,"QUILL'S NOTES");
    else if (U.page!=PG_CODEX) add(y,"FIELD NOTES");
    else add(y,"CODEX");
    if (U.leaves>1u) {
        add(y,"    "); num(y,U.leaf+1u); add(y," / "); num(y,U.leaves);
    }
}

void menu_read(void) MINE_BANKED
{
    uint8_t ref=U.ref;
    U.art=U.start=U.choices=0;
    U.tabs=1;
    reading.plate=reading.list=0;
    MN.paint=MENU_READING;
    MC.top=4;
    if (U.page==PG_CODEX && ref<CODEX_RECORDS && !books[ref].count) {
        /* Lists retain their old icon and sprite vectors. Their parameters
         * are Codex records and can never be interpreted as actions. */
        read_leaf(ref,U.leaf,R.ready && R.crisis);
        if (U.cursor>=U.choices) U.cursor=U.cursor==255u && U.choices ? U.choices-1u : 0;
        footer("A Open   B Back   U/D Read");
        MN.paint=MENU_LIBRARY;
    } else {
        const LeafRange *range;
        if (U.page==PG_CODEX && ref<CODEX_RECORDS) range=chapter(ref);
        else if (U.page==PG_LESSON && ref<sizeof lesson_ranges/sizeof lesson_ranges[0])
            range=lesson_ranges+ref;
        else if (U.page==PG_MANUAL && ref<sizeof terms/sizeof terms[0]) range=terms+ref;
        else { U.invalid=251u; return; }
        if (!range->count || U.leaf>=range->count) { U.invalid=251u; return; }
        if (U.page!=PG_CODEX && ref>=HI_RELIC_BASE && ref<HI_GEAR_BASE &&
            !hours_relic(ref-HI_RELIC_BASE)) {
            headline(0,"Sealed heirloom");
            row(4,"Finish this case to learn");
            row(5,"what the heirloom does.");
            U.leaves=1;
            U.cursor=0;
            U.bar=0;
            footer("B Back");
            return;
        }
        print_leaf(range->first+U.leaf);
        U.leaves=range->count;
        if (U.page==PG_CODEX) position(U.start+1u);
        else if (U.page==PG_LESSON) {
            menu_lesson_heading(ref);
            position(U.start);
        } else {
            position(0);
            hours_manual_title(ref);
            if (ref>=HI_TECH_BASE && ref<HI_SKILL_BASE) hours_manual_rank(ref-HI_TECH_BASE);
            if (ref>=HI_CREATURE_0 && ref<=HI_CREATURE_6 && !U.leaf)
                hours_creature_caption(ref-HI_CREATURE_0);
        }
        if (U.cursor>=U.choices) U.cursor=U.cursor==255u && U.choices ? U.choices-1u : 0;
        if (U.page==PG_LESSON && (MN.intended==2u || U.mark))
            footer(U.choices ? (U.leaves>1u ? "U/D More  A Read  B Continue" : "U/D Links  A Read  B Continue") :
                U.leaves>1u ? "U/D Read   B Continue" : "B Continue");
        else if (U.leaves>1u && U.choices) footer("U/D Links+pages  A Read  B Back");
        else if (R.ready && !R.ending && !R.route && !MN.intended)
            footer(U.choices ? "A Read B Back U/D \207 Select Core" :
                U.leaves>1u ? "U/D Read   B Back   Select Core" : "B Back   Select Core");
        else if (U.choices) footer("A Read   B Back   U/D Links");
        else footer(U.leaves>1u ? "U/D Read    B Back" : "B Back");
    }
    U.bar=U.leaves>1u;
    U.scroll=U.marker=0;
    U.first_row=MN.paint==MENU_LIBRARY ? 8u*(U.start+2u) : MC.top*8u;
    if (U.first_row<24u) U.first_row=24u;
    if (U.bar) {
        uint8_t room=136u-U.first_row;
        U.scroll=U.first_row+(uint16_t)room*U.leaf/U.leaves;
        U.marker=U.first_row+(uint16_t)room*(U.leaf+1u)/U.leaves;
    }
}

void hours_page_manual(void) MINE_BANKED
{
    if (U.ref==HI_INDEX) hours_manual_index();
    else menu_read();
}
