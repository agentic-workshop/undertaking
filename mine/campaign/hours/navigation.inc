/* The album controller handles input and the return stack. The Hours
 * page builder handles subject-specific content. */
enum { HOURS_LAST=255 };

void hours_scroll_begin(uint8_t expanded) MINE_BANKED;
void hours_scroll_finish(uint8_t expanded) MINE_BANKED;
uint8_t hours_legacy_index(void) MINE_BANKED;
uint8_t hours_closing_order(uint8_t code) MINE_BANKED;
uint16_t hours_closing_detail(uint8_t code,uint8_t arg) MINE_BANKED;
void hours_closing_receipt(void) MINE_BANKED;

static uint8_t hours_closing_open(void)
{
    return U.page==PG_NEWS && U.mark && R.ending==DEVOURED;
}

static uint8_t hours_order_card(uint8_t code)
{
    return code==ACT_ASSIGN || code==ACT_LOCAL_BUILD || code==ACT_GUARD ||
        code==ACT_UPGRADE || code>=ACT_RECRUIT;
}

static uint8_t hours_expanded_card(void)
{
    if (U.page>=PG_CABINET) return 1;
    switch (U.page) {
    case PG_DESK: case PG_OFFICERS: case PG_OFFICER: case PG_WATCH: case PG_POST:
        return 1;
    case PG_CONFIRM:
        switch (U.code) {
        case ACT_REPAIR: case ACT_WITHDRAW: case ACT_DEPOSIT: case ACT_RETIRE:
        case ACT_MAKE: case ACT_MERCY: case ACT_AUTOMATE: case ACT_SETTLE:
        case ACT_WARD: return 1;
        default: return hours_order_card(U.code);
        }
    case PG_NEWS: return hours_closing_open() || hours_order_card(U.ref);
    default: return 0;
    }
}

static void hours_build_card(void)
{
    if (U.page==PG_CONFIRM) hours_review(U.code,U.arg);
    else if (hours_closing_open()) hours_closing_receipt();
    else if (U.page==PG_NEWS) hours_receipt(U.ref,U.arg);
    else hours_page();
}

static uint8_t hours_scroll_key(uint8_t key)
{
    if (key&(UI_LEFT|UI_RIGHT)) {
        if (key&UI_LEFT) {
            if (!U.tab) return 0;
            --U.tab;
        } else {
            if (U.tab+1u>=U.tabs) return 0;
            ++U.tab;
        }
        U.leaf=U.cursor=U.mark=0;
        U.first=1;
    } else if (key&UI_UP) {
        if (U.cursor) --U.cursor;
        else if (U.leaf) {
            --U.leaf;
            U.cursor=HOURS_LAST;
            U.first=1;
        } else return 0;
    } else if (key&UI_DOWN) {
        if (U.cursor+1u<U.choices) ++U.cursor;
        else if (U.leaf+1u<U.leaves) {
            ++U.leaf;
            U.cursor=0;
            U.first=1;
        } else return 0;
    } else return 0;
    return 1;
}
