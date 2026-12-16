/* This fixture is included alongside the production LCD compositor. */
enum {
    AUDIT_DIAL_RIGHT = 133,
    AUDIT_SCROLL_WIDTH = 152,
    AUDIT_FULL_WIDTH = 160,
    AUDIT_FOOTER = 17,
    AUDIT_HEADER_ROWS = 3
};

enum AuditIssue {
    OVER_DIAL, OVER_SCROLL, OVER_FULL, BUILDER, COMPOSITOR, MISSING_TAB,
    DROPPED_MARKS, DIAL_GUTTER, SCROLL_GUTTER, BAD_TUTORIAL,
    N_AUDIT_ISSUES
};

static const char *const issue_names[] = {
    "DIAL", "SCROLL", "FULL", "BUILDER", "COMPOSITOR", "TAB", "MARKS",
    "DIAL_GUTTER", "SCROLL_GUTTER", "TUTORIAL"
};

typedef struct {
    unsigned cases;
    unsigned extent;
    uint8_t ref, tab, leaf, code, arg, choice, bytes;
    uint16_t turn;
    char line[sizeof U.line[0]];
} AuditIssueSample;

static unsigned page_cards[PG_TOTAL], focus_cases, scroll_focus_cases, tutorial_cases;
static unsigned header_rows, tab_rows, scroll_rows, other_rows;
static unsigned audited_lines;
static AuditIssueSample issues[N_AUDIT_ISSUES][PG_TOTAL][18];

void hours_scroll_controls(void);

static void audit_codex_track(void)
{
    /* Codex builds directly from its read-only record and sets a shorter
     * rail under the heading, folio and any positioned specimen captions. */
    U.bar = U.leaves > 1u;
    if (!U.bar) return;
    U.first_row = 8u * (U.style[11] == CAPTION_ROW ? 12u : U.start + 2u);
    if (R.ready && U.first_row < 24u) U.first_row = 24u;
    unsigned track = TRACK_BOTTOM - U.first_row;
    U.scroll = U.first_row + track * U.leaf / U.leaves;
    U.marker = U.first_row + track * (U.leaf + 1u) / U.leaves;
}

static void audit_issue(enum AuditIssue problem, uint8_t y, unsigned extent)
{
    AuditIssueSample *sample = &issues[problem][U.page][y];
    if (++sample->cases != 1u && extent <= sample->extent)
        return;
    sample->extent = extent;
    sample->ref = U.ref;
    sample->tab = U.tab;
    sample->leaf = U.leaf;
    sample->code = U.code;
    sample->arg = U.arg;
    sample->turn = R.turn;
    sample->choice = U.cursor;
    sample->bytes = strlen(U.line[y]);
    strcpy(sample->line, U.line[y]);
}

static unsigned audit_caption_extent(const char *source)
{
    unsigned extent = 0;
    char runs[sizeof U.line[0]];
    strcpy(runs, source);
    char *run = runs;
    while (*run) {
        unsigned left = (uint8_t)*run++;
        char *next = strchr(run, 1);
        if (next) *next = 0;
        unsigned right = left + measure(run);
        if (right > extent) extent = right;
        if (!next) break;
        run = next + 1;
    }
    return extent;
}

static void audit_row(uint8_t y)
{
    const char *line = U.line[y];
    if (!*line) return;
    ++audited_lines;
    uint8_t style = U.style[y];
    unsigned inset = style == 4 ? 14u : style == 5 ? 25u :
                     style == 3 || style == TAB_ROW || y == AUDIT_FOOTER ? 0u : 5u;
    unsigned extent = style == CAPTION_ROW ? audit_caption_extent(line) : inset + measure(line);
    unsigned without_wares = style == CAPTION_ROW ? extent : inset + measure_run(line, 0u);
    uint8_t dial = y < AUDIT_HEADER_ROWS && R.ready;
    uint8_t track = U.bar && y < AUDIT_FOOTER && y * 8u + 7u >= U.first_row;
    uint8_t narrow = U.bar && (track || y == AUDIT_FOOTER);
    unsigned width = dial ? AUDIT_DIAL_RIGHT :
                     narrow ? AUDIT_SCROLL_WIDTH : AUDIT_FULL_WIDTH;
    if (dial) ++header_rows;
    else if (narrow) ++scroll_rows;
    else ++other_rows;
    if (style == TAB_ROW) {
        ++tab_rows;
        const char *open = strchr(line, '[');
        const char *close = open ? strchr(open, ']') : NULL;
        if (!open || !close || close == open + 1 ||
            strchr(open + 1, '[') || strchr(close + 1, ']'))
            audit_issue(MISSING_TAB, y, extent);
    }
    if (extent > width) {
        if (without_wares <= width) audit_issue(DROPPED_MARKS, y, extent);
        else audit_issue(dial ? OVER_DIAL : narrow ? OVER_SCROLL : OVER_FULL, y, extent);
    }

    v.invalid = 0;
    uint8_t invalid = U.invalid;
    U.invalid = 0;
    print_line(y, 0u, y + 1u == selection());
    if (v.invalid || U.invalid) {
        audit_issue(COMPOSITOR, y, extent);
    } else if (dial) {
        for (unsigned x = AUDIT_DIAL_RIGHT + 1u; x < 160u; ++x) {
            uint8_t has_ink = 0;
            for (unsigned r = 0; r < 8u; ++r) has_ink |= pixel(x, r);
            if (has_ink) {
                audit_issue(DIAL_GUTTER, y, extent);
                break;
            }
        }
    } else if (track) {
        unsigned gutter = U.page == PG_CODEX ? 156u : 153u;
        for (unsigned r = 0; r < 8u; ++r) {
            unsigned pos = y * 8u + r;
            if (pos < U.first_row || pos >= TRACK_BOTTOM) continue;
            unsigned expected = pos >= U.scroll && pos < U.marker ? PAPER : ETCH;
            if (pixel(TRACK_X, r) != expected ||
                (gutter == 153u && (pixel(153u, r) || pixel(154u, r)))) {
                audit_issue(SCROLL_GUTTER, y, extent);
                break;
            }
        }
    }
    U.invalid = invalid;
}

static void inspect(void)
{
    ++page_cards[U.page];
    if (U.invalid && U.invalid <= 18u)
        audit_issue(BUILDER, U.invalid - 1u, strlen(U.line[U.invalid - 1u]));
    for (uint8_t y = U.start; y < 18u; ++y)
        audit_row(y);

    if (U.page == PG_CODEX) return;
    uint8_t cursor = U.cursor;
    uint8_t invalid = U.invalid;
    char footer[sizeof U.line[0]];
    memcpy(footer, U.line[AUDIT_FOOTER], sizeof footer);
    for (uint8_t choice = 0; choice < U.choices; ++choice) {
        U.cursor = choice;
        U.invalid = 0;
        hours_scroll_controls();
        ++focus_cases;
        if (U.bar) ++scroll_focus_cases;
        if (U.invalid && U.invalid <= 18u)
            audit_issue(BUILDER, U.invalid - 1u, strlen(U.line[U.invalid - 1u]));
        if (choice != cursor && selection()) audit_row(U.row[choice]);
        audit_row(AUDIT_FOOTER);
    }
    U.cursor = cursor;
    U.invalid = invalid;
    memcpy(U.line[AUDIT_FOOTER], footer, sizeof footer);
}

static int audit_finish(void)
{
    unsigned variants = 0, total = 0, failures = 0;
    for (unsigned p = 1; p < PG_TOTAL; ++p) {
        if (page_cards[p]) ++variants;
        else {
            const char *why = NULL;
            switch (p) {
            case PG_TERMS: case PG_CLAUSE: why = "Trial edition only"; break;
            case PG_CALL: case PG_HOURS_REVIEW: case PG_HOURS_RECEIPT:
                why = "enum retained, no Hours builder or incoming control"; break;
            }
            printf("%s\t%s\t%s\n", why ? "EXCLUDED" : "UNVISITED", page_names[p],
                   why ? why : "no fixture");
            if (!why) ++failures;
        }
        total += page_cards[p];
    }
    printf("COVERAGE\t%u page classes\t%u cards\t%u populated rows\t%u reserved header rows"
           "\t%u scroll rows\t%u other rows\t%u tab strips\t%u choice footers"
           "\t%u scrolling choice footers\t%u modal tutorials\n",
           variants, total, audited_lines, header_rows, scroll_rows, other_rows, tab_rows,
           focus_cases, scroll_focus_cases, tutorial_cases);
    for (unsigned kind = 0; kind < N_AUDIT_ISSUES; ++kind)
        for (unsigned p = 1; p < PG_TOTAL; ++p)
            for (unsigned y = 0; y < 18u; ++y) {
                const AuditIssueSample *sample = &issues[kind][p][y];
                if (!sample->cases) continue;
                failures += sample->cases;
                printf("%s\t%s\trow=%u\t%u cases\textent=%u\tbytes=%u\tref=%u"
                       "\ttab=%u\tleaf=%u\tcode=%u\targ=%u\tfocus=%u\tshift=%u\t%s\n",
                       issue_names[kind], page_names[p], y, sample->cases, sample->extent,
                       sample->bytes, sample->ref, sample->tab, sample->leaf, sample->code,
                       sample->arg, sample->choice, sample->turn, plain(sample->line));
            }
    printf("RESULT\t%u layout violations\n", failures);
    return failures != 0;
}
