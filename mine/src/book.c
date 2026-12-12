#include "book.h"

#include <string.h>

#include "hal.h"
#include "render.h"
#include "ui.h"

enum {
    TILE_BYTES = 16u,
    TEXT_X = 2u,
    TEXT_END = 18u,
    BOOK_CORNER = 236u,
    BOOK_HORIZONTAL,
    BOOK_VERTICAL,
    BOOK_RULE,
    BOOK_FLEURON,
    BOOK_BULLET,
    PAPER = 0x80u,
    BRASS = PAPER | 1u,
    FLIP_H = 0x20u,
    FLIP_V = 0x40u
};

typedef struct {
    const char *heading[2];
    const char *lines[7];
} BookPage;

static const BookPage pages[BOOK_PAGE_COUNT] = {
    {
        { "TILL", "ORE MINED" },
#ifdef MINE_CAMPAIGN
        { "Pit cash.", "! means unpaid", "running costs.",
          "Ore taken out.", "See sold ore in", "Mine Office >", "Economy." }
#else
        { "Cash on hand.", "! lights up when", "you owe money.",
          "Total extracted.", "Select Economy", "shows ore sold.", "" }
#endif
    },
    {
        { "CREW", "THREATS" },
        { "1 if working,", "0 if idle. Crew", "digs and hauls.",
          "Active hostiles.", "! Warns while", "hostiles remain.", "" }
    },
    {
        { "STEAM", "FUEL" },
        { "Supply / demand.", "8/2 means 8 made", "and 2 needed.",
          "Coal ticks left.", "Shows the", "longest burn of", "firing boilers." }
    },
    {
        { "DEPTH", "TRUCK LOAD" },
        { "Cursor row from", "top of mine map.", "Top is row 0.",
          "Ore / capacity.", "Sells at 8 ore", "or after a wait.", "" }
    },
    {
        { "RESERVE", "SPENDABLE CASH" },
        { "Normal orders", "keep $24 back.", "$44 leaves $20.",
#ifdef MINE_CAMPAIGN
          "Pit debt blocks", "normal orders.", "See Economy >", "Right, Accounts." }
#else
          "Debt blocks", "normal orders.", "See Funds under", "Select Economy." }
#endif
    },
    {
        { "CREDIT COVERS", "$48 CREDIT CAP" },
#ifdef MINE_CAMPAIGN
        { "Wages, key coal,", "repairs except", "turrets & drum.",
          "Use the reserve,", "then borrow.", "Sales & salvage", "pay pit debt." }
#else
        { "Wages, first", "essential coal &", "non-turret fixes",
          "Use the reserve,", "then borrow.", "Sales & salvage", "pay debt." }
#endif
    },
    {
        { "RECOVERY", "RECOVERY ROUTE" },
        { "Starter seam", "empty? A backup", "can use reserve.",
          "Tunnel, lamp,", "rail and drill.", "Keep enough cash", "for each order." }
    },
    {
        { "PLACEMENT", "TUNNEL FACE" },
        { "A opens orders.", "Sink at shaft.", "Tunnels 2 high.",
          "Cut from shaft", "or same row.", "Keep rock above", "and below." }
    },
    {
        { "FREIGHT", "FREIGHT ROUTE" },
        { "Lamp the sites.", "Link rail to", "shaft.",
          "Drill>cart>lift>", "crane>truck.", "One grade/load.", "Wait for return." }
    }
};

#define RGB5(r, g, b) ((uint16_t)(r) | ((uint16_t)(g) << 5) | ((uint16_t)(b) << 10))
const uint16_t mine_book_palettes[8] = {
    RGB5(31, 28, 22), RGB5(24, 19, 12), RGB5(17, 11, 7), RGB5(6, 4, 3),
    RGB5(6, 4, 3), RGB5(13, 8, 5), RGB5(23, 15, 7), RGB5(29, 22, 12)
};
#undef RGB5

/* Five stroke columns with one leading and two trailing pixels of tracking.
 * Two equal CGB bitplanes make the strokes palette index three. */
#define INK(bits) ((bits) << 2), ((bits) << 2)
#define GLYPH(a, b, c, d, e, f, g, h) \
    { INK(a), INK(b), INK(c), INK(d), INK(e), INK(f), INK(g), INK(h) }
const uint8_t mine_book_font[][TILE_BYTES] = {
    GLYPH( 0,  0,  0,  0,  0,  0,  0,  0), /* space */
    GLYPH(14, 17, 19, 21, 25, 17, 14,  0), /* 0 */
    GLYPH( 4, 12,  4,  4,  4,  4, 14,  0), /* 1 */
    GLYPH(14, 17,  1,  2,  4,  8, 31,  0), /* 2 */
    GLYPH(30,  1,  1, 14,  1,  1, 30,  0), /* 3 */
    GLYPH( 2,  6, 10, 18, 31,  2,  2,  0), /* 4 */
    GLYPH(31, 16, 16, 30,  1, 17, 14,  0), /* 5 */
    GLYPH( 6,  8, 16, 30, 17, 17, 14,  0), /* 6 */
    GLYPH(31,  1,  2,  4,  8,  8,  8,  0), /* 7 */
    GLYPH(14, 17, 17, 14, 17, 17, 14,  0), /* 8 */
    GLYPH(14, 17, 17, 15,  1,  2, 12,  0), /* 9 */
    GLYPH(14, 17, 17, 31, 17, 17, 17,  0), /* A */
    GLYPH(30, 17, 17, 30, 17, 17, 30,  0), /* B */
    GLYPH(14, 17, 16, 16, 16, 17, 14,  0), /* C */
    GLYPH(30, 17, 17, 17, 17, 17, 30,  0), /* D */
    GLYPH(31, 16, 16, 30, 16, 16, 31,  0), /* E */
    GLYPH(31, 16, 16, 30, 16, 16, 16,  0), /* F */
    GLYPH(14, 17, 16, 23, 17, 17, 15,  0), /* G */
    GLYPH(17, 17, 17, 31, 17, 17, 17,  0), /* H */
    GLYPH(14,  4,  4,  4,  4,  4, 14,  0), /* I */
    GLYPH( 7,  2,  2,  2,  2, 18, 12,  0), /* J */
    GLYPH(17, 18, 20, 24, 20, 18, 17,  0), /* K */
    GLYPH(16, 16, 16, 16, 16, 16, 31,  0), /* L */
    GLYPH(17, 27, 21, 21, 17, 17, 17,  0), /* M */
    GLYPH(17, 25, 25, 21, 19, 19, 17,  0), /* N */
    GLYPH(14, 17, 17, 17, 17, 17, 14,  0), /* O */
    GLYPH(30, 17, 17, 30, 16, 16, 16,  0), /* P */
    GLYPH(14, 17, 17, 17, 21, 18, 13,  0), /* Q */
    GLYPH(30, 17, 17, 30, 20, 18, 17,  0), /* R */
    GLYPH(15, 16, 16, 14,  1,  1, 30,  0), /* S */
    GLYPH(31,  4,  4,  4,  4,  4,  4,  0), /* T */
    GLYPH(17, 17, 17, 17, 17, 17, 14,  0), /* U */
    GLYPH(17, 17, 17, 17, 17, 10,  4,  0), /* V */
    GLYPH(17, 17, 17, 21, 21, 27, 17,  0), /* W */
    GLYPH(17, 17, 10,  4, 10, 17, 17,  0), /* X */
    GLYPH(17, 17, 10,  4,  4,  4,  4,  0), /* Y */
    GLYPH(31,  1,  2,  4,  8, 16, 31,  0), /* Z */
    GLYPH( 0,  0, 14,  1, 15, 17, 15,  0), /* a */
    GLYPH(16, 16, 30, 17, 17, 17, 30,  0), /* b */
    GLYPH( 0,  0, 14, 17, 16, 17, 14,  0), /* c */
    GLYPH( 1,  1, 15, 17, 17, 17, 15,  0), /* d */
    GLYPH( 0,  0, 14, 17, 31, 16, 14,  0), /* e */
    GLYPH( 6,  9,  8, 28,  8,  8,  8,  0), /* f */
    GLYPH( 0,  0, 15, 17, 17, 15,  1, 14), /* g */
    GLYPH(16, 16, 30, 17, 17, 17, 17,  0), /* h */
    GLYPH( 4,  0, 12,  4,  4,  4, 14,  0), /* i */
    GLYPH( 2,  0,  6,  2,  2,  2, 18, 12), /* j */
    GLYPH(16, 16, 18, 20, 24, 20, 18,  0), /* k */
    GLYPH(12,  4,  4,  4,  4,  4, 14,  0), /* l */
    GLYPH( 0,  0, 26, 21, 21, 21, 21,  0), /* m */
    GLYPH( 0,  0, 30, 17, 17, 17, 17,  0), /* n */
    GLYPH( 0,  0, 14, 17, 17, 17, 14,  0), /* o */
    GLYPH( 0,  0, 30, 17, 17, 30, 16, 16), /* p */
    GLYPH( 0,  0, 15, 17, 17, 15,  1,  1), /* q */
    GLYPH( 0,  0, 22, 25, 16, 16, 16,  0), /* r */
    GLYPH( 0,  0, 15, 16, 14,  1, 30,  0), /* s */
    GLYPH( 8,  8, 30,  8,  8,  9,  6,  0), /* t */
    GLYPH( 0,  0, 17, 17, 17, 17, 15,  0), /* u */
    GLYPH( 0,  0, 17, 17, 17, 10,  4,  0), /* v */
    GLYPH( 0,  0, 17, 17, 21, 21, 10,  0), /* w */
    GLYPH( 0,  0, 17, 10,  4, 10, 17,  0), /* x */
    GLYPH( 0,  0, 17, 17, 17, 15,  1, 14), /* y */
    GLYPH( 0,  0, 31,  2,  4,  8, 31,  0), /* z */
    GLYPH( 0,  0,  0,  0,  0,  0,  4,  0), /* . */
    GLYPH( 0,  0,  0,  0,  0,  0,  4,  8), /* , */
    GLYPH( 4,  4,  4,  4,  4,  0,  4,  0), /* ! */
    GLYPH(14, 17,  1,  2,  4,  0,  4,  0), /* ? */
    GLYPH( 1,  1,  2,  4,  8, 16, 16,  0), /* / */
    GLYPH( 4, 15, 20, 14,  5, 30,  4,  0), /* $ */
    GLYPH( 0,  4,  4, 31,  4,  4,  0,  0), /* + */
    GLYPH( 0,  0,  0, 14,  0,  0,  0,  0), /* - */
    GLYPH( 0,  8,  4,  2,  4,  8,  0,  0), /* > */
    GLYPH( 0,  2,  4,  8,  4,  2,  0,  0), /* < */
    GLYPH( 4,  4,  8,  0,  0,  0,  0,  0), /* ' */
    GLYPH( 0,  0, 31,  0, 31,  0,  0,  0), /* = */
    GLYPH(12, 18, 20,  9, 22, 18, 13,  0)  /* & */
};
#undef GLYPH
#undef INK

static const uint8_t book_frame[][TILE_BYTES] = {
    /* Top left, with a rivet inside the bevel. Other corners are mirrored. */
    {0x00, 0x00, 0x3f, 0x3f, 0x40, 0x7f, 0x59, 0x7e,
     0x4c, 0x7c, 0x58, 0x78, 0x50, 0x70, 0x60, 0x60},
    {0x00, 0x00, 0xff, 0xff, 0x00, 0xff, 0xaa, 0x00,
     0x00, 0xff, 0xff, 0x00, 0x00, 0x00, 0x00, 0x00},
    {0x24, 0x68, 0x64, 0x68, 0x24, 0x68, 0x64, 0x68,
     0x24, 0x68, 0x64, 0x68, 0x24, 0x68, 0x64, 0x68},
    {0, 0, 0, 0, 0, 0, 0xff, 0, 0, 0, 0, 0, 0, 0, 0, 0},
    {0, 0, 0, 0x08, 0, 0x1c, 0x77, 0x08, 0, 0x1c, 0, 0x08, 0, 0, 0, 0},
    {0, 0, 0x08, 0, 0x14, 0x08, 0x22, 0x1c, 0x14, 0x08, 0x08, 0, 0, 0, 0, 0}
};

typedef char BookFontFits[(BOOK_FONT_FIRST + sizeof mine_book_font / TILE_BYTES ==
                           BOOK_CORNER) ? 1 : -1];
typedef char BookFrameFits[(BOOK_CORNER + sizeof book_frame / TILE_BYTES ==
                            BOOK_GAUGE_FIRST) ? 1 : -1];

uint8_t codex_page;
static uint8_t drawn_page;

void book_open(void) MINE_BANKED
{
    codex_page = 0;
}

void book_input(uint8_t pressed) MINE_BANKED
{
    if (pressed & UI_LEFT) {
        if (codex_page) --codex_page;
    } else if ((pressed & UI_RIGHT) && codex_page + 1u < BOOK_PAGE_COUNT) {
        ++codex_page;
    }
}

static uint8_t glyph(uint8_t character)
{
    static const char punctuation[] = ".,!?/$+-><'=&";
    uint8_t index;

    if (character == ' ') return BOOK_FONT_FIRST;
    if (character >= '0' && character <= '9') return BOOK_FONT_FIRST + 1u + character - '0';
    if (character >= 'A' && character <= 'Z') return BOOK_FONT_FIRST + 11u + character - 'A';
    if (character >= 'a' && character <= 'z') return BOOK_FONT_FIRST + 37u + character - 'a';
    for (index = 0; index < sizeof punctuation - 1u; ++index) {
        if ((uint8_t)punctuation[index] == character) return BOOK_FONT_FIRST + 63u + index;
    }
    return BOOK_FONT_FIRST + 66u;
}

static void write_text(uint8_t *tiles, uint8_t x, const char *content)
{
    while (*content && x < TEXT_END) tiles[x++] = glyph(*content++);
}

static void draw_binding(uint8_t row, uint8_t *tiles, uint8_t *attrs)
{
    if (row == 0u || row == BOOK_HEIGHT - 1u) {
        uint8_t edge = BRASS | (row ? FLIP_V : 0u);
        memset(tiles, BOOK_HORIZONTAL, BOOK_WIDTH);
        memset(attrs, edge, BOOK_WIDTH);
        tiles[0] = tiles[BOOK_WIDTH - 1u] = BOOK_CORNER;
        attrs[BOOK_WIDTH - 1u] |= FLIP_H;
    } else {
        tiles[0] = tiles[BOOK_WIDTH - 1u] = BOOK_VERTICAL;
        attrs[0] = BRASS;
        attrs[BOOK_WIDTH - 1u] = BRASS | FLIP_H;
    }
}

static void draw_row(uint8_t row, uint8_t new_screen, uint8_t from_title)
{
    const BookPage *page = &pages[codex_page];
    uint8_t tiles[BOOK_WIDTH], attrs[BOOK_WIDTH];

    memset(tiles, BOOK_FONT_FIRST, sizeof tiles);
    if (row == 2u) {
        char folio[] = "1/9";
        folio[0] += codex_page;
        write_text(tiles, TEXT_X, "FIELD CODEX");
        write_text(tiles, 15, folio);
    } else if (row == 3u || row == 9u) {
        memset(tiles + TEXT_X, BOOK_RULE, TEXT_END - TEXT_X);
        if (row == 3u) tiles[BOOK_WIDTH / 2u] = BOOK_FLEURON;
    } else if (row == 5u || row == 10u) {
        uint8_t part = row == 10u;
        tiles[TEXT_X] = codex_page < 4u ? BOOK_GAUGE_FIRST + codex_page * 2u + part : BOOK_BULLET;
        write_text(tiles, TEXT_X + 2u, page->heading[part]);
    } else if (row >= 6u && row <= 8u) {
        write_text(tiles, TEXT_X, page->lines[row - 6u]);
    } else if (row >= 11u && row <= 14u) {
        write_text(tiles, TEXT_X, page->lines[row - 8u]);
    } else if (row == 15u && !from_title) {
        write_text(tiles, 4, "START Resume");
    } else if (row == 16u) {
        write_text(tiles, TEXT_X, "< > Page  B Back");
    }
    if (new_screen) {
        memset(attrs, PAPER, sizeof attrs);
        draw_binding(row, tiles, attrs);
        hal_window_row(0, row, BOOK_WIDTH, tiles, attrs);
    } else {
        hal_window_row(TEXT_X, row, TEXT_END - TEXT_X, tiles + TEXT_X, NULL);
    }
}

void book_render(uint8_t new_screen, uint8_t from_title) MINE_BANKED
{
    uint8_t row;
    if (!new_screen && drawn_page == codex_page) return;
    if (new_screen) {
        hal_bg_palettes(2, mine_book_palettes);
        hal_extra_bg(BOOK_FONT_FIRST, sizeof mine_book_font / TILE_BYTES, &mine_book_font[0][0]);
        hal_extra_bg(BOOK_CORNER, sizeof book_frame / TILE_BYTES, &book_frame[0][0]);
        render_book_icons(BOOK_GAUGE_FIRST);
    }
    for (row = 0; row < BOOK_HEIGHT; ++row) {
        if (new_screen || row == 2u || (row >= 5u && row <= 14u && row != 9u)) {
            draw_row(row, new_screen, from_title);
        }
    }
    drawn_page = codex_page;
}
