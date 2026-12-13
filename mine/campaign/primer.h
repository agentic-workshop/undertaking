#ifndef UNDERTAKING_PRIMER_H
#define UNDERTAKING_PRIMER_H

#include "album.h"

/* PG_PRIMER uses the ordinary one-byte bookmark ref. A good opens at
 * PR_CINDER + good. Only these IDs travel between the page banks. */
enum PrimerRef {
    PR_INDEX, PR_GOODS, PR_CASH, PR_CITY, PR_WORKS,
    PR_CINDER, PR_SALT, PR_ICHOR, PR_GLASS, PR_TONIC, PR_COIL, PR_SEAL,
    PR_HELD, PR_MARKET, PR_ORDER, PR_STUDY, PR_COMMISSION,
    PR_LEVERAGE, PR_WARD, PR_VOTE, PR_HEAT, PR_BOND,
    PR_HOUSE, PR_CREDIT, PR_OPENING, PR_PIT, PR_ADVANCE,
    PR_REPORT, PR_STEWARD, PR_CARGO, PR_RAIL,
    PR_BLOCKS, PR_PRIVILEGES, PR_TRACK, PR_CHARTERS, PR_SHIPMENTS,
    PR_TOTAL
};

void page_primer(void) MINE_BANKED;

#endif
