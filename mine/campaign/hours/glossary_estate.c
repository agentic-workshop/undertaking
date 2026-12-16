#include "type.h"
#include "glossary_print.h"
#include "menu/layout.h"
#include "primer.h"
#include "labels.inc"

/* Four alphabetical tabs, sorted using the titles seen by the player.
 * Nothing here relies on the physical order of the ROM text banks. */
enum { ENTRY_ROWS=10 };
uint8_t hours_manual_chunks(uint8_t ref) MINE_BANKED
{
    if (ref!=HI_INDEX || U.tab>=4u) return 1;
    return (alpha_starts[U.tab+1u]-alpha_starts[U.tab]+ENTRY_ROWS-1u)/ENTRY_ROWS;
}

void hours_manual_index(void) MINE_BANKED
{
    uint8_t at=alpha_starts[U.tab]+U.leaf*ENTRY_ROWS;
    headline(1,"Definitions");
    for (uint8_t i=0;i<ENTRY_ROWS && at<alpha_starts[U.tab+1u];++i,++at) {
        uint8_t ref=alpha_ids[at];
        option(4u+i,PG_MANUAL,ref,"[i] ");
        add(4u+i,menu_labels[ref]);
    }
}

void hours_manual_title(uint8_t ref) MINE_BANKED
{
    if (ref>=sizeof menu_labels/sizeof menu_labels[0]) return;
    headline(1,menu_labels[ref]);
}

/* Old explanatory leaves duplicated rules and offered several guesses at
 * the next action. Keep their external references and resolve each to
 * the relevant definition. Goods pages also retain a working stock view. */
uint8_t menu_primer(uint8_t topic) MINE_BANKED
{
    static const uint8_t to[]={HI_STOCK,HI_PRICE,HI_PLAN,HI_RESEARCH,HI_COMMISSION,
        HI_LEVERAGE,HI_WARD,HI_VOTES,HI_HEAT,HI_SURETY,HI_PURSE,HI_CREDIT,
        HI_BONDS,HI_TILL,HI_LOANS,HI_STATEMENT,HI_STEWARD,HI_CARGO,
        HI_FREIGHT,HI_SITES,HI_AUTHORITY,HI_ROUTE,HI_CHARTER,HI_TENDER};
    if (topic>=PR_HELD && topic<PR_TOTAL) return to[topic-PR_HELD];
    if (topic>=PR_CINDER && topic<PR_HELD) return HI_GOOD_BASE+topic-PR_CINDER;
    return HI_INDEX;
}
