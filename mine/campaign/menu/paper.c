#include "type.h"
#include "menu/layout.h"
#include "menu/metrics.h"

void hours_scroll_controls(void) MINE_BANKED;

/* Keep amounts, consequences and the signature on one screen. The
 * neighbouring Terms tab expands the same order into linked text.
 * Nothing on that tab dispatches a purchase or changes a quantity. */
static uint8_t review_page(void)
{
    return U.page==PG_CONFIRM || U.page==PG_RIDE;
}

static void caption_bar(void)
{
    if (review_page()) strcpy(MC.bar,U.page==PG_RIDE ? "Journey  \207Terms" : "Review  \207Terms");
    else strcpy(MC.bar,"Petition  Routes  \207Costs");
}

/* Give each reading pane its own vertical space. The tab mask is only
 * drawn for the outer sheet. A linked definition owns the entire LCD. */
void menu_read_tabs(void) MINE_BANKED
{
    uint8_t tabbed=review_page() || U.page==PG_LINK;
    if (tabbed) {
        caption_bar();
        MC.tabs_y=0;
    } else MC.tabs_y=3;
    uint8_t y=MC.tabs_y;
    MC.style[y]=INK_TABS;
    MC.style[y+1u]=INK_TABS_END;
    menu_tabs();
    if (U.bar && U.choices)
        footer(review_page() ? "U/D Links+pages A [i] B Cancel L/R" : "U/D Links+pages A [i] B Back L/R");
    else if (review_page())
        footer(U.choices ? "A Read  B Cancel  L/R Tabs" : "U/D Read  B Cancel  L/R Tabs");
    else footer(U.choices ? "A Read   B Back   L/R Tabs" : "U/D Read  B Back  L/R Tabs");
}

uint8_t menu_document(void) MINE_BANKED
{
    if (!review_page() && (U.page!=PG_LINK || U.tab==1u)) return 0;
    U.tabs=U.page==PG_LINK ? 3u : 2u;
    caption_bar();
    if (U.tab) {
        if (!MN.details) MN.details=15u;
        menu_inline();
        return 1;
    }
    /* Dense dossiers can have more choices than the available double
     * rows. Use a shorter button only if it preserves every term. */
    uint8_t lines=0,source[17];
    for (uint8_t y=0;y<17u;++y) {
        if (!U.line[y][0] || U.style[y]==7u || U.style[y]==4u) continue;
        if (U.page==PG_CONFIRM && !y && !strcmp(U.line[0],"Review order")) continue;
        source[lines++]=y;
    }
    /* A route has six facts and up to four actions. Leave its actual
     * road or train at the top, then fit the buttons to the space below
     * the tabs. Costs, arrival time and danger must all stay on screen. */
    uint8_t journey=U.page==PG_RIDE && lines+U.choices<=10u;
    uint8_t body=journey ? 7u : 2u;
    if (!journey) U.start=U.art=0;
    uint8_t rich=body+lines+2u*U.choices<=17u;
    uint8_t cost=rich ? 2u : 1u;
    uint8_t top=17u-cost*U.choices;
    if (body+lines>top) { U.invalid=246; return 1; }
    MC.tabs_y=body-2u;
    MC.style[body-2u]=INK_TABS;
    MC.style[body-1u]=INK_TABS_END;
    menu_tabs();
    uint8_t space=top-body-lines;
    if (space && (space>=3u || (body<3u && lines && menu_width(U.line[source[0]])>126u))) {
        --space;
        ++body;
    }
    for (uint8_t i=0;i<lines;++i) {
        uint8_t y=source[i];
        if (i && space && source[i-1u]+1u<y) { --space; ++body; }
        MC.source[body]=y;
        MC.style[body++]=INK_BODY;
    }
    if (space) MC.style[top-1u]=INK_THIN;
    U.bar=MN.offset=0;
    if (U.cursor>=U.choices) U.cursor=0;
    MC.top=top;
    MC.visible=U.choices;
    for (uint8_t n=0;n<U.choices;++n) {
        uint8_t y=top+n*cost;
        MC.focus[n]=y;
        MC.source[y]=n;
        if (rich) {
            MC.source[y+1u]=n;
            MC.style[y]=INK_BUTTON;
            MC.style[y+1u]=INK_BEVEL;
        } else MC.style[y]=INK_INFO;
    }
    MC.style[17]=INK_FOOT;
    MN.paint=MENU_FORM;
    MC.lit=U.cursor;
    hours_scroll_controls();
    return 1;
}

void menu_form_focus(void) MINE_BANKED
{
    if (MC.lit==U.cursor) return;
    for (uint8_t pass=0;pass<2u;++pass) {
        uint8_t y=MC.focus[pass ? U.cursor : MC.lit];
        menu_row(y,0);
        if (MC.style[y]==INK_BUTTON) menu_row(y+1u,0);
    }
    MC.lit=U.cursor;
    hours_scroll_controls();
    menu_row(17,0);
}
