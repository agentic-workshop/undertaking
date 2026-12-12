#include "type.h"

static const char *const next_goal[]={
    "Fund a second mine", "Lease a second mine", "Buy three city wards",
    "Win three ward votes", "Study binding at College", "Make a Seal",
    "Stand for Lord Provost", "Ascend Mount Orra", "Survive the reckoning", "At rest"
};

static void desk(void)
{
    art(I_DESK,5,"THE HOUSE");
    status_line(6);
    option(7,OP_HERE,0,"Here   "); add(7,place(R.where));
    option(8,PG_WORLD,0,"Regional map");
    option(9,PG_TITLES,0,"Holdings   "); num(9,campaign_count(N_SITES)); add(9," of 9");
    option(10,PG_OFFICERS,0,"Officers & regent");
    option(11,PG_BAG,0,"Warehouse & recipes");
    option(12,PG_BOOK,0,"Balance sheet");
    option(13,PG_LETTERS,0,"Dispatches");
    if (R.letters) { add(13,"   "); num(13,R.letters); add(13," new"); }
    option(14,PG_SHIFT,0,"Run the works");
    option(15,PG_GOAL,0,next_goal[campaign_goal()]);
    option(16,PG_GUIDE,0,"Save & field guide");
    footer("A Choose    B Back    Start Save");
}

static void run(void)
{
    art(I_PIT,5,"THE SHIFT BELL");
    status_line(6);
    caption(7,"Leases   ",campaign_count(N_SITES)); add(7,"    Distress   "); num(7,campaign_count(N_REPORTS));
    caption(8,"In stock   ",campaign_count(N_STOCK)); add(8," lines    Mail   "); num(8,R.letters);
    if (R.crisis) { gold(9,"Orra falls in "); num(9,R.clock); add(9," shifts"); }
    else hint(9,"Cash rides with the mail.");
    if (U.has_bill) {
        uint8_t gain=R.cash>=U.open_cash;
        gold(10,gain ? "House cash change    +" : "House cash change    -");
        money(10,gain ? R.cash-U.open_cash : U.open_cash-R.cash);
    }
    order(11,ACT_WAIT,1,"Run one shift");
    order(12,ACT_WAIT,3,"Run three shifts");
    order(13,ACT_WORK,0,R.where==CITY ? "Work the quay   +$9" : "Work a gang   +$6");
    option(14,PG_LETTERS,0,"Read dispatches");
    option(15,PG_TITLES,0,"Inspect the books");
    option(16,PG_GOAL,0,"What's next?");
}

static void goal(void)
{
    uint8_t g=campaign_goal();
    art(R.crisis ? I_PEAK : I_CROWN,5,"THE AMBITION");
    gold(6,next_goal[g]);
    if (g<=G_SECOND) {
        row(7,"Draw surplus at Mine works.");
        if (house.loan==GROWTH_NOTE && R.site[0].known.balance && !R.site[0].known.audit) {
            gold(8,"Sale 2 may test your claim.");
            row(9,"East drill or risk $40.");
        } else {
            row(8,"Run shifts for dividends.");
            row(9,"Give Inez charge of the pit.");
        }
        row(10,"Ride to a claim. Short? Try");
        row(11,"paid work or the city Bank.");
        option(13,OP_ATLAS,RED_PIT,"Find  "); add(13,site(RED_PIT));
    } else if (g<=G_COUNCIL) {
        row(7,"Lease three city workshops.");
        row(8,"Each open ward at 3 support");
        row(9,"has a vote. Canvass or lend");
        row(10,"$26 to a rival. Four shifts");
        row(11,"later, call in the debt.");
        option(13,OP_TOWN,0,"Visit Saint Orra");
    } else if (g<=G_SEAL) {
        row(7,"Study twice at the College.");
        row(8,"Make Glass, Tonic and a Coil.");
        row(9,"Bind them at Seal Court.");
        row(10,"Every works takes guests.");
        row(11,"Buy inputs at the Exchange.");
        option(13,PG_RECIPES,0,"Read recipes");
    } else if (g==G_ELECT) {
        row(7,"The Council needs two mines,");
        row(8,"three votes and one Seal.");
        row(9,"Bond by last signed report");
        row(10,"2+ pits working    No bond");
        row(11,"One    $18      None    $36");
        option(13,OP_TOWN,0,"Visit Saint Orra");
    } else {
        row(7,"Three demands in the dark.");
        row(8,"Pay in goods, influence or");
        row(9,"your remaining resolve.");
        row(10,"Ash Chapel takes a Tonic");
        row(11,"to buy five more shifts.");
        if (!R.pact) row(12,"Swear there to crown a rival.");
        option(13,OP_ATLAS,PEAK,"Find Mount Orra");
    }
    option(14,PG_SHIFT,0,"Run the works");
    option(15,PG_PATHS,0,"The three paths");
    option(16,PG_WORLD,0,"Regional map");
}

static void books(void)
{
    headline(0,"GENERAL LEDGER");
    status_line(1);
    row(3,"House receipts    "); money(3,R.receipts);
    row(4,"House outlay    "); money(4,R.expenses);
    row(5,"City loans taken    "); money(5,R.borrowed);
    row(6,"City debt    "); money(6,R.debt);
    if (R.debt) { add(6,"   Term "); num(6,R.deadline); }
    row(7,"Leverage   "); num(7,R.leverage); add(7,"     Heat   "); num(7,R.heat);
    caption(9,"Ore sold    ",R.extracted);
    caption(10,"Refinements    ",R.crafted);
    caption(11,"Public advances    ",R.markets);
    caption(12,"House studies    ",R.research);
    if (R.crisis) gold(13,powers[R.sleeper]);
    else { gold(13,"Tremors    "); num(13,R.agitation); }
    option(15,PG_NOTE,0,"Opening agreement");
    option(16,PG_LOANS,0,"Debts & advances");
}

static void help(void)
{
    headline(0,"THE FIELD GUIDE");
    gold(1,"Time");
    row(2,"Travel, work and College");
    row(3,"study advance all holdings.");
    row(4,"House maps and menus pause.");
    gold(5,"Direct command");
    row(6,"A on a tile for orders.");
    row(7,"Select opens Mine Office.");
    row(8,"A+B switches 1x and 3x.");
    row(9,"B on bare view opens House.");
    row(10,"64 mine ticks run a shift.");
    gold(11,"Stewards and repairs");
    row(12,"Match authority to severity.");
    row(13,"Pits pay. House pays elsewhere.");
    row(14,"A regent can defend your votes.");
    row(15,"Delay can cost a life.");
    option(16,PG_GOAL,0,"Next objective");
}

void page_desk(void) MINE_BANKED
{
    switch (U.page) {
    case PG_INTRO:
        art(I_RIDER,10,"INEZ SHAW");
        row(11,"Keep the pit's till separate.");
        row(12,"Draw a dividend at Mine works.");
        row(13,"Hire me for $8, then post me.");
        option(14,OP_HERE,0,"Open the pit books");
        option(15,PG_GOAL,0,"Plan the next lease");
        option(16,PG_GUIDE,0,"Save & field guide");
        footer("B Mine    Select House");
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
        hint(13,"D-pad edits. Start rerolls.");
        hint(14,"Select for seed 51A7.");
        option(16,OP_NEW,2,"Sign the deed");
        footer(U.depth ? "A Accept    B Cancel" : "A Accept");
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
        footer("A Choose     B New deed");
        break;
    case PG_DESK: desk(); break;
    case PG_GOAL: goal(); break;
    case PG_SHIFT: run(); break;
    case PG_GUIDE:
        art(I_PAPER,5,"THE JOURNAL");
        status_line(6);
        row(7,"Seed   "); seed_text(7);
        if (campaign_slot()) { add(7,"     Saved   "); num(7,campaign_saved_turn()); }
        option(9,OP_SAVE,0,campaign_volatile() ? "Set a temporary bookmark" : "Save to cartridge");
        option(10,PG_GOAL,0,"Next objective");
        option(11,PG_HELP,0,"Controls & time");
        option(12,PG_RECIPES,0,"Refinery recipes");
        option(13,PG_PATHS,0,"The three paths");
        option(14,OP_SOUND,0,R.muted ? "Sound   Off" : "Sound   On");
        option(15,PG_RESTART,0,"Begin another deed");
        if (campaign_slot()) option(16,PG_RESTORE,0,"Return to saved shift");
        footer("A Choose     B Back");
        break;
    case PG_HELP: help(); break;
    case PG_BAG:
        art(I_DOCK,5,"THE WAREHOUSE");
        status_line(6);
        for (uint8_t i=0;i<GOODS;++i) {
            row(i+7u,wares[i]); add(i+7u,"    "); num(i+7u,R.inventory[i]);
        }
        option(14,PG_RECIPES,0,"Refinery recipes");
        option(15,PG_PATHS,0,"Mountain provisions");
        if (R.where==CITY) option(16,PG_MARKET,0,"Visit Exchange");
        else option(16,OP_TOWN,0,"Travel to market");
        break;
    case PG_BOOK: books(); break;
    case PG_RESTORE:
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
            row(13,"Choose Return to saved shift.");
        } else {
            row(11,"Next time, choose Enter");
            row(12,"then Resume the House.");
        }
        option(15,OP_BACK,0,"Close the journal");
        footer("A or B   Return");
        break;
    default: U.invalid=255; break;
    }
}
