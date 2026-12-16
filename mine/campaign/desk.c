#include "pit_stock.h"
#ifdef MINE_HOURS
#include "menu/layout.h"
#include "hours/standing.h"
#endif
#include "primer.h"
#include "reach.h"
#ifdef MINE_TRIAL
#ifndef MINE_HOURS
#include "trial/terms.inc"
#endif

/* Only delivered reports can interrupt the owner's ordinary prompts. */
static uint8_t endangered_pit(void)
{
#ifdef MINE_HOURS
    {
#else
    if (TRIAL_ON(T_STEWARD)) {
#endif
        for (uint8_t i=0;i<PITS;++i) {
            const Ledger *l=&R.site[i].known;
            if (l->officer && l->strength>=5u && l->fault && l->fault!=DRY) return i;
        }
    }
    return NONE;
}
#endif

static const char *const next_goal[]={
    "Fund a second mine", "Lease a second mine", "Buy three city wards",
#ifdef MINE_HOURS
    "Win three ward votes", "Study Binding in Patents", "Make a Seal",
#else
    "Win three ward votes", "Study binding at College", "Make a Seal",
#endif
    "Stand for Lord Provost", "Ascend Mount Orra", "Survive the reckoning", "At rest"
};

static void desk(void)
{
    art(I_DESK,5,0);
    status_line(5);
    U.style[5]=3;
    option(6,OP_HERE,0,"Here   ");
    if (R.home>=HEXES) reach_name(6,reach_node(R.home));
    else add(6,place(R.where));
    option(7,PG_WORLD,0,"Regional map");
    option(8,PG_TITLES,0,"Holdings   "); num(8,campaign_count(N_SITES)); add(8," of 9");
    option(9,PG_OFFICERS,0,"Officers & regent");
    option(10,PG_BAG,0,"Warehouse & recipes");
    option(11,PG_BOOK,0,"Balance sheet");
    option(12,PG_LETTERS,0,"Dispatches");
#ifdef MINE_TRIAL
    if (endangered_pit()!=NONE) add(12,"   Steward at risk");
    else
#endif
    if (R.letters) { add(12,"   "); num(12,R.letters); add(12," new"); }
    option(13,PG_LINES,NONE,"Railway ledger");
    option(14,PG_SHIFT,0,"Run the works");
    option(15,PG_GOAL,0,next_goal[campaign_goal()]);
    option(16,PG_GUIDE,0,"Save & field guide");
    footer("A Pick    B Back   Start Guide");
}

#ifdef MINE_HOURS
/* Rows above the old picture are free on the full-screen Orders tab.
 * List each family first, in ward order, in both the preview and the
 * scrollable Shift report. Profit excludes the original $26 advance. */
static void family_payments(void)
{
    const uint8_t payments[WARDS]={(uint8_t)U.draft,(uint8_t)(U.draft>>8),U.result,U.mark};
    uint8_t y=1,capped=0;
    for (uint8_t i=0;i<WARDS;++i) {
        if (!payments[i]) continue;
        uint8_t limited=payments[i]&HOURS_CASH_CAPPED;
        uint8_t paid=payments[i]&127u;
        capped|=limited;
        gold(y,families[R.dynasty[i]]);
        add(y,limited ? " credit " : " repaid "); money(y,paid);
        add(y,paid>=26u ? "   Profit " : "   Loss ");
        money(y,paid>=26u ? paid-26u : 26u-paid);
        ++y;
    }
    if (y>1u) {
        hint(15,"You lent $26 to each family.");
        const char *note=capped ? "Cash limit $65535 cut payment." :
            "Cash change includes repayments.";
        if (R.where>=PITS || !R.site[R.where].owned) row(8,note);
        else if (!R.crisis) row(9,note);
        else if (capped) row(15,note);
    }
}
#endif

static void run(void)
{
    if (U.leaf==2u) { page_range(); return; }
    art(I_PIT,5,U.leaf ? "SHIFT   REPORTS" : "SHIFT   ORDERS");
    status_line(6);
    if (U.leaf) {
        caption(8,"Leases   ",campaign_count(N_SITES)); add(8,"   Distress   "); num(8,campaign_count(N_REPORTS));
        caption(9,"Stock   ",campaign_count(N_STOCK)); add(9," lines    Mail   "); num(9,R.letters);
        hint(11,"Dividends travel by post.");
        hint(12,"Right   Next train loads");
        option(13,PG_LETTERS,0,"Read dispatches");
        option(14,PG_TITLES,0,"Inspect the books");
        option(15,PG_BOOK,0,"General ledger");
        option(16,PG_PRIMER,PR_REPORT,"How reports travel");
        return;
    }
    if (R.where<PITS && R.site[R.where].owned) {
        pit_stock(7,&R.site[R.where]);
        if (U.has_bill && R.where==R.active) {
            gold(8,U.has_bill==3u ? "3 shifts" : "1 shift");
            pit_receipt(8,&R.site[R.where],0);
        } else hint(8,"Samples arrive with reports.");
    } else row(8,"All holdings work each shift.");
    if (R.crisis) { gold(9,"Orra falls in "); num(9,R.clock); add(9," shifts"); }
    else hint(9,"A paid job takes one shift.");
    if (U.has_bill) {
#ifdef MINE_HOURS
        family_payments();
#endif
        uint8_t gain=R.cash>=U.open_cash;
        gold(10,gain ? "House cash change    +" : "House cash change    -");
        money(10,gain ? R.cash-U.open_cash : U.open_cash-R.cash);
    }
    order(11,ACT_WAIT,1,"Run one shift");
    order(12,ACT_WAIT,3,"Run three shifts");
    order(13,ACT_WORK,0,R.where==CITY ? "Work the quay   +$9" : "Work a gang   +$6");
#ifdef MINE_TRIAL
    uint8_t danger=endangered_pit();
    if (danger!=NONE) {
        option(14,PG_REPORT,danger,"At risk   "); add(14,site(danger));
    }
#endif
#ifndef MINE_HOURS
    option(15,PG_GOAL,0,"What's next?");
#endif
    hint(16,"Left   Trains    Right   Post");
}

static void goal(void)
{
    uint8_t g=campaign_goal();
#ifdef MINE_HOURS
    uint8_t at_city=R.where==CITY && !R.travelling;
    uint8_t ward=0;
    for (uint8_t n=U.depth;n>0;--n) {
        const Bookmark *where=&U.back[n-1u];
        if ((where->page==PG_WARD || where->page==PG_MILL) && where->ref<WARDS) {
            ward=where->ref+1u;
            break;
        }
    }
#endif
    art(R.crisis ? I_PEAK : I_CROWN,5,"THE AMBITION");
    gold(6,next_goal[g]);
    if (g<=G_SECOND) {
#ifdef MINE_HOURS
        row(7,"Send spare cash from a mine.");
#else
        row(7,"Draw surplus at Mine works.");
#endif
        if (house.loan==GROWTH_NOTE && R.site[0].known.balance && !R.site[0].known.audit) {
            gold(8,"Sale 2 may test your claim.");
#ifdef MINE_HOURS
            row(9,"Second drill or risk $40.");
#else
            row(9,"East drill or risk $40.");
#endif
        } else {
            row(8,"Run shifts for dividends.");
            row(9,"Give Inez charge of the pit.");
        }
        row(10,"Ride to a claim. Short? Try");
        row(11,"paid work or the city Bank.");
        option(13,OP_ATLAS,RED_PIT,"Find  "); add(13,site(RED_PIT));
    } else if (g<=G_COUNCIL) {
#ifdef MINE_HOURS
        row(7,"Hold three working city wards.");
        row(8,"Each needs 3 support to vote.");
        row(9,"Canvass or spend leverage.");
        option(11,PG_VOTES,ward,at_city ? "Ward votes " : "Filed ward votes ");
        num(11,campaign_count(at_city ? N_VOTES : N_KNOWN_VOTES));
        add(11,"/3");
        option(13,at_city ? PG_COUNCIL : OP_TOWN,0,at_city ? "Open Council" : "Review ride to Saint Orra");
#else
        row(7,"Lease three city workshops.");
        row(8,"Each open ward at 3 support");
        row(9,"has a vote. Canvass or lend");
        row(10,"$26 to a rival. Four shifts");
        row(11,"later, call in the debt.");
        option(13,OP_TOWN,0,"Visit Saint Orra");
#endif
    } else if (g<=G_SEAL) {
#ifdef MINE_HOURS
        row(7,"Metallurgy, then Binding.");
        option(12,PG_SCIENCE,0,"Open the Patent Book");
#else
        row(7,"Study twice at the College.");
#endif
        row(8,"Make Glass, Tonic and a Coil.");
        row(9,"Bind them at Seal Court.");
        row(10,"Every works takes guests.");
        row(11,"Buy inputs at the Exchange.");
        option(13,PG_RECIPES,GLASS,"Recipe map");
    } else if (g==G_ELECT) {
        row(7,"The Council needs two mines,");
        row(8,"three votes and one Seal.");
        row(9,"Bond by last signed report");
        row(10,"2+ pits working    No bond");
#ifdef MINE_HOURS
        option(11,PG_VOTES,ward,at_city ? "Ward votes " : "Filed ward votes ");
        num(11,campaign_count(at_city ? N_VOTES : N_KNOWN_VOTES));
        add(11,"/3");
        row(12,"Surety today "); money(12,campaign_surety());
        option(13,at_city ? PG_COUNCIL : OP_TOWN,0,at_city ? "Open Council" : "Review ride to Saint Orra");
#else
        row(11,campaign_surety_rate()==12u ? "One    $12      None    $24" : "One    $18      None    $36");
        option(13,OP_TOWN,0,"Visit Saint Orra");
#endif
    } else {
        row(7,"Three demands in the dark.");
        row(8,"Pay in goods, influence or");
        row(9,"your remaining resolve.");
#ifdef MINE_HOURS
        row(10,"Offer Tonic at Ash Chapel.");
        caption(11,"Each rite buys shifts   ",5u+hours_level(HX_CHEMISTRY));
#else
        row(10,"Ash Chapel takes a Tonic");
        row(11,"to buy five more shifts.");
#endif
        if (!R.pact) row(12,"Swear there to crown a rival.");
        option(13,OP_ATLAS,PEAK,"Find Mount Orra");
    }
    option(14,PG_SHIFT,0,"Run the works");
    option(15,PG_PATHS,0,"The three paths");
    option(16,PG_WORLD,0,"Regional map");
}

static void books(void)
{
    static const char *const heading[]={"LEDGER   HOUSE","LEDGER   INFLUENCE","LEDGER   INDUSTRY"};
    headline(0,heading[U.leaf]);
    status_line(1);
    if (U.leaf==0) {
        gold(3,"House cash only");
        row(4,"Receipts    "); money(4,R.receipts);
        row(5,"Outlay    "); money(5,R.expenses);
        row(7,"City loans taken    "); money(7,R.borrowed);
        row(8,"City debt    "); money(8,R.debt);
        if (R.debt) { add(8,"   Term "); num(8,R.deadline); }
        hint(10,"Each pit keeps its own till.");
        option(12,PG_NOTE,0,"Opening agreement");
        option(13,PG_LOANS,0,"Debts & advances");
        option(14,PG_TITLES,0,"Pit & ward reports");
        option(15,PG_PRIMER,PR_HOUSE,"How cash moves");
        option(16,PG_ROLL,0,"Charter register");
    } else if (U.leaf==1) {
        gold(3,"Favours owed to you");
        caption(4,"Leverage   ",R.leverage); add(4,"     Heat   "); num(4,R.heat);
        hint(6,"Lend or fill a commission.");
        hint(7,"Call in favours for votes");
        hint(8,"or to bury a customs writ.");
        caption(10,"Votes held   ",campaign_count(N_KNOWN_VOTES));
        option(12,PG_PRIMER,PR_LEVERAGE,"What is leverage?");
        option(13,PG_PRIMER,PR_HEAT,"Heat & hearings");
        option(14,PG_LOANS,0,"Debts & advances");
        option(15,OP_TOWN,0,R.where==CITY ? "Town map" : "Travel to Saint Orra");
        if (R.where==CITY) option(16,PG_ADDRESSES,0,"Street directory");
    } else {
        gold(3,"Production to date");
        caption(4,"Ore sold    ",R.extracted);
        caption(5,"Goods made    ",R.crafted);
        caption(7,"Public advances    ",R.markets);
        caption(8,"House studies    ",R.research);
        if (R.crisis) gold(10,powers[R.sleeper]);
        else { gold(10,"Tremors    "); num(10,R.agitation); }
        option(12,PG_BAG,0,"Warehouse");
        option(13,PG_RECIPES,GLASS,"Recipe map");
        option(14,PG_PRIMER,PR_STUDY,"How study works");
        option(15,PG_PRIMER,PR_ORDER,"Standing orders");
    }
}

static void help(void)
{
    if (!U.leaf) {
        headline(0,"GUIDE   THE BOOKS");
        gold(2,"On a list");
#ifdef MINE_HOURS
        row(3,"Up or Down    Scroll");
        row(4,"Left or Right    Change tab");
        row(5,"A    Use the action shown below");
        row(6,"B    Go back or cancel");
        row(7,"[i]  Read about a value");
#else
        row(3,"Up or Down    Move the quill");
        row(4,"Left or Right    Turn page");
        row(5,"A    Open or place an order");
        row(6,"B    Back one step");
#endif
        gold(8,"On a map");
        row(9,"D-pad    Move between sites");
        row(10,"A    Inspect the location");
        row(11,"A+B    Fold town or region");
        gold(12,"In House books");
        row(13,"Select   House   Start   Guide");
        option(15,PG_PRIMER,PR_INDEX,"Terms and goods");
        option(16,PG_GOAL,0,"Next objective");
    } else if (U.leaf==1) {
        headline(0,"GUIDE   AT THE PIT");
        gold(2,"From the mine view");
        row(3,"A on a tile opens its orders.");
        row(4,"B on bare view opens House.");
        row(5,"A+B switches 1x and 3x.");
        row(6,"Start pauses the pit.");
#ifdef MINE_HOURS
        gold(8,"Select opens Core");
        row(9,"Read patents, hire hands");
        row(10,"or order coal for the pit.");
#else
        gold(8,"Select opens Mine Office");
        row(9,"See accounts, research new");
        row(10,"gear or return to the lift.");
#endif
        row(12,"64 mine ticks run a shift.");
        option(14,PG_PRIMER,PR_PIT,"Read a pit account");
        option(15,PG_PRIMER,PR_CARGO,"Freight and dividends");
    } else {
        headline(0,"GUIDE   WHILE AWAY");
        gold(2,"Time");
#ifdef MINE_HOURS
        row(3,"Gold counts quarters spent.");
        row(4,"The number shows your shift.");
        row(5,"Four quarters start the next.");
        row(6,"Reading a quote is free.");
#else
        row(3,"Travel, work and College");
        row(4,"study advance all holdings.");
        row(5,"House maps and menus pause.");
#endif
        gold(7,"Stewards and repairs");
        row(8,"Match authority to severity.");
        row(9,"Pits pay. House pays elsewhere.");
        row(10,"A regent can defend your votes.");
        row(11,"Delay can cost a life.");
        option(13,PG_PRIMER,PR_STEWARD,"Appointing officers");
        option(14,PG_PRIMER,PR_REPORT,"Dispatch delay");
        option(15,PG_GOAL,0,"Next objective");
    }
}

static void journal(void)
{
    art(I_PAPER,5,U.leaf ? "JOURNAL   OPTIONS" : "JOURNAL   FIELD GUIDE");
    status_line(6);
    row(7,"Seed   "); seed_text(7);
    if (campaign_slot()) { add(7,"     Saved   "); num(7,campaign_saved_turn()); }
    if (!U.leaf) {
        option(9,OP_SAVE,0,campaign_volatile() ? "Set a temporary bookmark" : "Save to cartridge");
        option(10,PG_GOAL,0,"Next objective");
        option(11,PG_HELP,0,"Controls & time");
#ifdef MINE_HOURS
        option(12,PG_MANUAL,HI_INDEX,"[i] Codex of terms");
#else
        option(12,PG_PRIMER,PR_INDEX,"Terms and goods");
#endif
        option(13,PG_RECIPES,GLASS,"Recipe map");
        option(14,PG_PATHS,0,"The three paths");
        option(15,OP_CODEX,0,"Read Codex");
        hint(16,"Right   Tutorial & options");
    } else {
        option(9,OP_SOUND,0,R.muted ? "Sound   Off" : "Sound   On");
        if (campaign_slot()) option(10,PG_RESTORE,0,"Return to saved shift");
        else hint(10,"No signed journal yet.");
        option(11,PG_RESTART,0,"Begin another deed");
#if defined(MINE_TRIAL) && !defined(MINE_HOURS)
        option(12,PG_TERMS,TERMS_BOOK,"Review trial terms");
#endif
        option(13,PG_TUTOR,0,R.tutor[0] ? "Tutorial   On" : "Tutorial   Off");
#ifdef MINE_HOURS
        hint(15,"A new deed keeps the old save.");
        hint(16,campaign_volatile() ? "A new bookmark replaces it." : "Save to cartridge replaces it.");
#else
        hint(15,"A new deed leaves your last");
        hint(16,"save intact until you sign.");
#endif
    }
}

static void warehouse(void)
{
    art(I_DOCK,5,U.leaf ? "WAREHOUSE   PRODUCTS" : "WAREHOUSE   RAW");
    status_line(6);
    hint(7,"Pick a good to see its uses.");
    uint8_t start=U.leaf ? RAW : 0;
    for (uint8_t i=start; i<(U.leaf ? GOODS : RAW); ++i) {
        uint8_t y=i-start+9u;
        option(y,PG_PRIMER,PR_CINDER+i,wares[i]);
        add(y,"    Held "); num(y,R.inventory[i]);
    }
    option(14,PG_RECIPES,GLASS,"Recipe map");
    option(15,PG_PATHS,0,"Mountain provisions");
    if (R.where==CITY) option(16,PG_MARKET,0,"Visit Exchange");
    else option(16,OP_TOWN,0,"Travel to market");
}

void page_desk(void) MINE_BANKED
{
    switch (U.page) {
#if defined(MINE_TRIAL) && !defined(MINE_HOURS)
    case PG_TERMS: trial_terms(); break;
    case PG_CLAUSE: trial_clause(); break;
#endif
    case PG_INTRO:
        art(I_RIDER,10,"INEZ SHAW");
#ifdef MINE_HOURS
        row(11,"Use Mine works to send cash");
        row(12,"to the House. Hire me for $8.");
#else
        row(11,"Draw surplus at Mine works.");
        row(12,"Hire me for $8, then post me.");
#endif
        option(13,OP_HERE,0,"Open the pit books");
        option(14,PG_GOAL,0,"Plan the next lease");
        option(15,PG_GUIDE,0,"Journal and options");
        option(16,OP_TOWN,0,"Visit Saint Orra");
        footer("B Mine    Select Core");
        break;
    case PG_ORIGIN: {
        art(I_SHORE,5,"A NEW DEED");
        row(7,"One mine above Saint Orra.");
        row(8,"One iron cage. One boiler.");
        row(9,"No partners. No guarantees.");
        gold(11,"Seed     ");
        for (uint8_t i=0;i<4u;++i) {
            char digit[2]={"0123456789ABCDEF"[(U.draft>>(12u-i*4u))&15u],0};
            add(11,i==U.ref ? ">" : "  ");
            add(11,digit);
            add(11,i==U.ref ? "<  " : "    ");
        }
        hint(12,"D-pad edits. Start rerolls.");
        hint(13,"Select for seed 51A7.");
        gold(15,U.intro ? "Tutorial   On" : "Tutorial   Off");
#ifdef MINE_TRIAL
        option(16,OP_NEW,2,"Choose trial terms");
        footer(U.depth ? "A Terms    B Cancel" : "A Terms   B Toggle tutorial");
#else
        option(16,OP_NEW,2,"Sign the deed");
        footer(U.depth ? "A Accept    B Cancel" : "A Sign    B Toggle tutorial");
#endif
        break;
    }
    case PG_RESUME:
        art(I_EXPRESS,5,"A RETURN TICKET");
        row(7,"Your ledger is in the safe.");
        caption(8,"Last entry   Shift ",campaign_saved_turn());
        row(10,"A new deed leaves the old");
        row(11,"journal idle until you save.");
        option(14,OP_LOAD,0,"Resume the House");
        option(15,OP_LEAVE,0,"Begin a new deed");
        option(16,OP_LEAVE,1,"New deed with tutorial");
        footer("A Choose     B New deed");
        break;
    case PG_DESK: desk(); break;
    case PG_GOAL: goal(); break;
    case PG_SHIFT: run(); break;
#ifdef MINE_HOURS
    case PG_GUIDE: menu_guide(); break;
#else
    case PG_GUIDE: journal(); break;
#endif
    case PG_HELP: help(); break;
    case PG_BAG: warehouse(); break;
    case PG_BOOK: books(); break;
    case PG_RESTORE:
#ifdef MINE_HOURS
        if (U.ref==1u) {
            art(I_PAPER,5,"REPLACE SAVED HOUSE?");
            caption(7,"Old House    Shift ",campaign_saved_turn());
            caption(8,"New House   Shift ",R.turn);
            row(9,"New deed     "); seed_text(9);
            gold(11,"You have one save.");
            row(12,"Replace it to keep this House.");
            option(14,OP_BACK,0,"Cancel");
            option(15,OP_SAVE,0,campaign_volatile() ? "Replace bookmark" : "Replace saved House");
            footer("A Choose    B Cancel");
            break;
        }
#endif
        art(I_PAPER,5,"BREAK THE SEAL");
        caption(8,"Restore shift ",campaign_saved_turn());
        gold(10,"Unsaved play will be lost.");
        option(14,OP_BACK,0,"Cancel");
        option(15,OP_LOAD,0,"Restore the House");
        footer("A Choose    B Cancel");
        break;
    case PG_FILE:
        art(I_PAPER,5,campaign_volatile() ? "TEMPORARY BOOKMARK" : "SIGNED AND SEALED");
        caption(8,"House saved at shift ",campaign_saved_turn());
        row(9,"Seed   "); seed_text(9);
        if (campaign_volatile()) {
            gold(11,"Lost when power goes off.");
            row(12,"Start opens the journal.");
            row(13,"Choose Load saved shift.");
        } else {
            row(11,"Next time, choose Enter");
            row(12,"then Resume the House.");
        }
        option(15,OP_BACK,0,"Return to Journal");
        footer("A or B   Return");
        break;
    default: U.invalid=255; break;
    }
}
