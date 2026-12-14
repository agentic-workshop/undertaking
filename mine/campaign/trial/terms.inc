/* One extra card. The first five rows of the deed remain illustrated.
 * Move the quill to read a clause before signing or from the Journal. */
static void trial_terms(void)
{
    static const char *const titles[]={
        "Exchange bids","Chapel dues","Idle holdings","Long seams","East permits"
    };
    static const char *const detail[][2]={
        {"Sign once for this deed.","Check terms in the Journal."},
        {"Each sale fills the shelf.","A full shelf lowers the bid."},
        {"Later visits cost more Tonic.","Only paid visits count."},
        {"First 3 blocks per ward free.","Idle wards pay from rent."},
        {"New pits hold more ore.","Rigs slow after sale one."},
        {"Let a steward spend $23","on one East drill per pit."},
        {"Clear for the old rules.","Pick any mix before signing."}
    };
    uint8_t book=U.ref==TERMS_BOOK;
    uint8_t terms=book ? R.trial_rules : U.mark;
    art(I_PAPER,5,book ? "SIGNED TERMS" : U.ref==TERMS_IMPORT ? "IMPORTED DEED" : "TRIAL TERMS");
    if (book) option(7,OP_BACK,0,"Return to Journal");
    else option(7,OP_SIGN_RULES,0,!terms ? "Sign   Original rules" :
                terms==T_ALL ? "Sign   All five trials" : "Sign   Chosen trials");
    for (uint8_t i=0;i<5u;++i) {
        uint8_t bit=1u<<i;
        option(8u+i,OP_RULE,bit,terms&bit ? "On     " : "Off    ");
        add(8u+i,titles[i]);
    }
    if (!book) option(13,OP_RULE,0,terms ? "Clear all trials" : "Select all trials");
    else hint(13,"Fixed for this deed.");
    uint8_t n=U.cursor<7u ? U.cursor : 0;
    if (!n && book) {
        gold(15,terms ? "Trial deed" : "Original rules");
        hint(16,"Pick a clause to read it.");
    } else if (!n && U.ref==TERMS_IMPORT) {
        gold(15,"Apply to this copy only.");
        hint(16,"Existing ore stays as found.");
    } else {
        gold(15,detail[n][0]);
        hint(16,detail[n][1]);
    }
    if (n && n<=5u) footer(book ? "A Read    B Back" : "A Change    Right Read");
    else footer(book ? "A Return    B Back" :
                U.ref==TERMS_IMPORT ? "A Choose    B Clear all" : "A Choose    B Back");
}

/* The clause occupies its own card so the economics can be explained
 * before signing, even on a 160-pixel screen. */
static void trial_clause(void)
{
    uint8_t clause=U.ref>>5;
    switch (clause) {
    case 1:
        art(I_EXCHANGE,5,"EXCHANGE BIDS");
        row(8,"The bid falls as stock rises");
        row(9,"past the usual supply.");
        row(10,"Raw bands hold 4 goods.");
        row(11,"Finished bands hold 16.");
        row(13,"Splitting a lot gives the");
        row(14,"same total in one shift.");
        break;
    case 2:
        art(I_CHAPEL,5,"CHAPEL DUES");
        row(8,"Each offering buys 5 shifts.");
        row(9,"Pay 1 Tonic each on your");
        row(10,"first visit. Each paid visit");
        row(11,"raises the next price by 1");
        row(12,"up to "); num(12,TRIAL_CHAPEL_CAP); add(12," Tonic per offering.");
        row(14,"An oath still costs 1 Tonic.");
        break;
    case 3:
        art(I_MILL,5,"IDLE HOLDINGS");
        row(8,"Keep rent on the first 3");
        row(9,"blocks in each ward.");
#if TRIAL_UPKEEP_CAP == 1
        row(10,"A larger ward pays $1");
        row(11,"per shift from block rent.");
#else
        row(10,"Pay $1 per extra pair or");
        row(11,"part, up to $"); num(11,TRIAL_UPKEEP_CAP); add(11," from rent.");
#endif
        row(13,"A standing order waives it");
        row(14,"when it makes a batch.");
        break;
    case 4:
        art(I_PIT,5,"LONG SEAMS");
        row(8,"A new pit gives up to half");
        row(9,"as much again near the top.");
        row(10,"After its first sale, rigs");
        row(11,"slow. A crew takes 2 ore");
        row(12,"per drill or 3 per heavy.");
        row(14,"Old ore stays as you left it.");
        break;
    default:
        art(I_RAIL,5,"EAST PERMITS");
        row(8,"Post a steward. In Mine");
        row(9,"works, sign for one drill.");
        row(10,"At 12 West ore or less, an");
        row(11,"open pit can build for $23.");
        row(12,"Keep $12 House and $28 pit.");
        row(14,"Revoke at the pit for free.");
        break;
    }
    gold(6,clause && (U.ref&(1u<<(clause-1u))) ? "On" : "Off");
    option(16,OP_BACK,0,"Return to terms");
    footer("A or B    Back");
}
