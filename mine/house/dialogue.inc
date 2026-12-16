#ifndef MINE_HOURS
static void heading(uint8_t row, const char *title)
{
    enum { edge=159u };
    uint8_t x = (edge+1u - measure(title)) >> 1;
    if (x < 6u || x >= 80u) { v.invalid = 3; return; }
    print(x, title, GOLD);
    for (uint8_t i=3u; i+6u<x; ++i) {
        ink(i,3,ETCH); ink(edge-i,3,ETCH);
        if (i >= 6u && i < 13u) { ink(i,3,GOLD); ink(edge-i,3,GOLD); }
    }
    for (uint8_t side=0;side<2;++side) {
        uint8_t tip = side ? edge-(x-5u) : x-5u;
        ink(tip,2,GOLD); ink(tip-1u,3,GOLD); ink(tip+1u,3,GOLD); ink(tip,4,GOLD);
    }
    flush(row);
}

static void pair(uint8_t row, const char *left, const char *right)
{
    uint8_t x = 154u-measure(right);
    if (measure(left)+9u > x) v.invalid = 2u;
    print(6,left,PAPER);
    print(x,right,GOLD);
    flush(row);
}

static const char *number(uint16_t amount, char prefix)
{
    char *p = v.text + sizeof v.text - 1u;
    *p = 0;
    do {
        *--p = '0' + amount % 10u;
        amount /= 10u;
    } while (amount);
    if (prefix) *--p = prefix;
    return p;
}

#else
#define heading overture_heading
#define pair overture_pair
#define number overture_number
#define say overture_say
#define choices overture_choices
#endif

#define money(n) number((n),'$')

#ifdef MINE_HOURS
#define STATION_NAME "Central Station"
#else
#define STATION_NAME "Pit Station"
#endif
static const char *const places[] = { "Exchange Bank", "Cinder Club", STATION_NAME, "Saint's Well" };
static void site_panel(void)
{
#ifdef MINE_HOURS
    overture_site(places[house.site]);
#else
    pair(15,places[house.site],money(house.book.till));
#ifdef MINE_CAMPAIGN
    if (house.loan && house.site != DEPOT) pair(17,"+ Move  B Station","Select  Ledger");
    else
#endif
    pair(17,house.site == DEPOT ? "+ Move  A Ride" : "+ Move  A Enter","Select  Ledger");
#endif
}

static void town_panel(void)
{
#ifdef MINE_HOURS
    overture_street_heading();
#else
    heading(14, "SAINT ORRA");
#endif
    site_panel();
#ifdef MINE_HOURS
    if (house.condition < NEWS_RECEIVED) {
        pair(16,"Wait here for post","");
        station_post();
        return;
    }
#endif
    if (house.condition == NEWS_RECEIVED)
        pair(16,house.loan ? "Fitting due" : "Lift repair",money(sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y)));
    else if (house.book.belt == BELT_REPORTED) pair(16,"Last dispatch","Belt torn");
    else pair(16,"Last dispatch",house.book.lift ? "Lift running" : "Lift stopped");
}

#ifndef MINE_HOURS
static void rule(uint8_t row)
{
    for (uint8_t x=5; x<155; ++x) {
        if (x<73 || x>86) ink(x,3,ETCH);
        if (x<9 || x>150) ink(x,3,GOLD);
    }
    for (uint8_t n=0; n<4; ++n) {
        ink(76+n,3-n,GOLD); ink(76+n,3+n,GOLD);
        ink(83-n,3-n,GOLD); ink(83-n,3+n,GOLD);
    }
    ink(79,3,PAPER); ink(80,3,PAPER);
    flush(row);
}

static void choices(const char *first, const char *second, const char *third)
{
    v.focus = 15u;
    v.choices = 1u + (second != 0) + (third != 0);
    if (v.choices != house_choices()) v.invalid = 4;
    rule(14);
    print(14,first,PAPER);
    flush(15);
    if (second) print(14,second,PAPER);
    flush(16);
    if (third) {
        print(14,third,PAPER);
        if (house.page == H_BOOK) print(115,"B Back",GOLD);
    }
    else if (house.page == H_DISPATCH || house.page == H_FOLLOWUP) {
        uint16_t sent = house.page == H_DISPATCH ? house.incident : house.belt_sent;
        print(6,"Sent",GOLD);
        print(32,number(sent,'T'),PAPER);
        print(76,"Arrived",GOLD);
        print(116,number((uint16_t)(sent+house.delay),'T'),PAPER);
    } else print(74,"A  Pick   B  Back",GOLD);
    flush(17);
}

static void say(const char *name, const char *one, const char *two, const char *three)
{
    heading(10,name);
    print(6,one,PAPER); flush(11);
    print(6,two,PAPER); flush(12);
    if (three) { print(6,three,PAPER); flush(13); }
}

#endif

static const char *const contracts[] = { "No note", "Repair note", "Growth note", "Club note", "Tithe" };
static const char *const names[] = { "LADY VALE", "MR BELL", "INEZ SHAW", "THE BENEFICIARY" };

static void ledger(void)
{
    heading(0,"HOUSE LEDGER");
    pair(1,house.away ? "Last known till" : "Mine till",money(house.book.till));
    if (house.condition == NEWS_RECEIVED)
        pair(2,house.drum ? "Drum and fitting" : "Fitting only",money(sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y)));
    else pair(2,house.away ? "Last lift report" : "Lift",house.book.lift ? "Running" : "Stopped");
#ifdef MINE_CAMPAIGN
    if (house.condition < NEWS_RECEIVED) pair(3,"Clock","Paused here");
    else if (!house.loan) pair(3,"Pit idle","No wages");
    else if (house.away) pair(3,"B on map",STATION_NAME);
    else pair(3,"A at lift","Fit drum");
#else
    pair(3,"Superintendent",house.foreman ? "I. Shaw" : "Vacant");
#endif
    if (house.condition < NEWS_RECEIVED) pair(4,"Rider's journey",number(house.delay,'T'));
    else if ((uint16_t)(house.report - house.incident) == house.delay) pair(4,"Dispatch lag",number(house.delay,'T'));
    else pair(4,"Report","In person");
#ifdef MINE_CAMPAIGN
    if (!house.loan) {
        /* Keep the old page while the quote is still on the road. */
        if (house.condition < NEWS_RECEIVED) {
            heading(5,"SAINT ORRA");
            pair(6,"Wait for the rider","On town map");
            pair(7,"B on map",STATION_NAME);
        } else {
            heading(5,"FIND CREDIT");
            pair(6,"Drum from advance",money(house.drum));
            pair(7,"Fitting at mine",money(sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y)-house.drum));
        }
#ifdef MINE_HOURS
        pair(8,"Bank","Repair or growth note");
        pair(9,"Club or Well","Other credit");
#else
        pair(8,"Up from station","Bank");
        pair(9,"Across the street","Club or well");
#endif
    } else
#endif
    {
        heading(5,"OBLIGATIONS");
        pair(6,"Contract",contracts[house.loan]);
        pair(7,"Advanced",money(house_principal(house.loan)));
        pair(8,"Collected",money(house.book.paid));
        if (house.loan == TITHES) pair(9,"Loads owed",number(house.book.balance,0));
        else pair(9,"Balance",money(house.book.balance));
    }
    heading(10,"CORRESPONDENCE");
    if (house.book.audit == AUDIT_CALLED) pair(11,"No new drill","Fee $40");
    else if (house.book.audit == AUDIT_CLEAR) pair(11,"Site audit","Passed");
    else if (house.loan == GROWTH_NOTE) pair(11,"Declared","New drill");
    else if (house.condition >= NEWS_RECEIVED) pair(11,"Lift broke",number(house.incident,'T'));
    else pair(11,"Lease","Registered");
    if (house.book.belt == BELT_HANDLED) pair(12,"Belt fixed","By Shaw");
    else if (house.book.belt == BELT_REPAIRED) pair(12,"Boiler belt","Repaired");
    else if (house.book.belt == BELT_REPORTED) pair(12,"Boiler belt","Reported");
    else if (house.loan == GROWTH_NOTE) pair(12,"Original terms",money(house_due(house.loan)));
    else if (house.condition >= NEWS_RECEIVED) pair(12,"Word received",number(house.report,'T'));
    else pair(12,"Last report","All clear");
    if (house.foreman) pair(13,"Shaw's authority","Up to $6");
#ifdef MINE_CAMPAIGN
    else if (house.loan && house.condition != WORKING) pair(13,"Drum paid",money(house_drum_bill()));
#else
    else if (house.loan && house.condition != WORKING) pair(13,"Drum paid","$52");
#endif
    else if (house.loan && !house.book.balance) pair(13,"Claim","Settled");
    else if (house.loan) pair(13,"Per sale",house.loan == TITHES ? "All" : house.loan == CLUB_NOTE ? "One half" : "One quarter");
    else pair(13,"Credit",house.market == 0u ? "Steady" : house.market == 1u ? "Easy" : "Tight");
#ifdef MINE_CAMPAIGN
#ifdef MINE_HOURS
    if (v.ledger_visit) choices("Return to scene",0,0);
    else if (house.away) choices("Ask at Central Station","Back to town map",0);
#else
    if (house.away) choices("Ask at Pit Station","Back to town map",0);
#endif
    else choices("Ride to town",house.condition == NEWS_RECEIVED ? "Inspect the lift" : "Back to work",0);
#else
    if (house.away) choices("Pit Station","Return to town",0);
    else {
        const char *last = house_has_note() ? "Pay off note" : "Back to work";
        if (house_choices()==3u) choices("Ride to town","Appoint Shaw",last);
        else choices("Ride to town",last,0);
    }
#endif
}

static void bargain(void)
{
    heading(10,contracts[house.offer]);
#ifdef MINE_CAMPAIGN
    if (house.offer == GROWTH_NOTE) {
        /* Keep both amounts on one line so the audit terms precede signing. */
#ifdef MINE_HOURS
        overture_growth();
#else
        print(47,money(house_principal(house.offer)),GOLD);
        print(115,"Due",PAPER);
        pair(11,"Advance",money(house_due(house.offer)));
#endif
        pair(12,"1/4 per sale","May audit on sale 2");
        pair(13,"No new drill at audit","+$40 due");
    } else
#endif
    {
        pair(11,"Advance",money(house_principal(house.offer)));
        if (house.offer == TITHES) {
            pair(12,"Your price","3 whole loads");
            pair(13,"First claim","All proceeds");
        } else {
            pair(12,"Total due",money(house_due(house.offer)));
#ifndef MINE_CAMPAIGN
            if (house.offer == GROWTH_NOTE) pair(13,"1/4 of sales","May audit");
            else
#endif
            pair(13,"Per sale",house.offer == CLUB_NOTE ? "One half" : "One quarter");
        }
    }
    choices(house.offer == TITHES ? "Give my word" : "Sign the note","Reconsider",0);
}

static void encounter(void)
{
    const char *name=names[house.site];
    if (house.loan && !house.book.balance) {
        if (house.site == BANK) say(name,"Your account is clear.","One day you may sit on","this side of the desk.");
        else if (house.site == CLUB) say(name,"Your word's worth more","than the pit now. That","can be arranged, too.");
        else say(name,"The debt is paid. Why","do you still hear us?","");
    } else if (house.loan) {
        if (house.site == BANK) say(name,"The register is closed.","One lien on a pit is enough.","");
        else if (house.site == CLUB) say(name,"Already spoken for?","Pity. I liked your nerve.","");
        else say(name,"Something has your name.","I can taste the ink.","");
    } else if (house.site == BANK) {
#ifdef MINE_HOURS
        say(name,"Post from the pit is due.","Wait on the town map.","I'll be here when it comes.");
#elif defined(MINE_CAMPAIGN)
        say(name,"We buy by the truckload.","Wait in the square for","word from the pit.");
#else
        say(name,"We buy by the truckload.","If your pit needs capital,","come to me first.");
#endif
    }
    else if (house.site == CLUB) say(name,"Father came here with a","revolver and a good name.","The name went first.");
    else say(name,"The ground knows your name.","When the cable sings,","come back to me.");
    choices("Step outside",0,0);
}

#ifdef MINE_CAMPAIGN
static void drum_quote(void)
{
#ifdef MINE_HOURS
    overture_drum();
#else
    uint8_t total = sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y);
    print(34,money(house.drum),GOLD);
    print(58,"+ fitting",PAPER);
    print(97,money(total-house.drum),GOLD);
    print(123,"=",PAPER);
    pair(13,"Drum",money(total));
#endif
}
#endif

static void dialogue(void)
{
    switch (house.page) {
    case H_DEED:
#ifdef MINE_HOURS
        say("INEZ SHAW","Ten years' wages for a pit.","Ride to Saint Orra. Wait","on the town map for my post.");
#else
        say("INEZ SHAW","Ten years' wages for a pit.","Pell's on the lift. Go find","a buyer in Saint Orra.");
#endif
        choices("Ride to Saint Orra","Stay and work the pit",0);
        break;
    case H_DISPATCH:
        say("INEZ SHAW","Drum burst. Pell lost a hand.","I rode all night to tell you.",0);
#ifdef MINE_CAMPAIGN
        drum_quote();
#ifdef MINE_HOURS
        choices("Find a lender in town",0,0);
#else
        choices("A  Find a lender in town",0,0);
#endif
#else
        pair(13,"Drum and fitting",money(sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y)));
        choices("Find money in town",0,0);
#endif
        break;
    case H_AT_MINE:
#ifdef MINE_CAMPAIGN
        if (house.incident == house.report)
            say("INEZ SHAW","The drum burst. Get a rag.","Pell's lost a hand.",0);
        else
            say("INEZ SHAW","You beat the rider. Drum","burst. Pell lost a hand.",0);
        drum_quote();
        choices("Ride for credit","Inspect the lift",0);
#else
        say("INEZ SHAW","You beat the rider home.","The lift drum burst. Pell","lost a hand.");
        choices("Back to town","Inspect the lift",0);
#endif
        break;
    case H_TELLER:
        say(names[BANK],"One line in my register.","What shall I say you need","the money for?");
        choices("Replace a broken lift.","Install another drill.",0);
        break;
    case H_BROKER:
        say(names[CLUB],"I take my cut where the","ore leaves the yard. No","questions, no inspectors.");
        choices("Name your price.","Walk away",0);
        break;
    case H_SHRINE:
        say(names[WELL],"We heard the cable sing.","Bring us the first fruits","of what you bury men for.");
        choices("What will it cost?","Leave the well",0);
        break;
    case H_OFFER: bargain(); break;
    case H_SIGNED:
        heading(10,"THE DRUM IS YOURS");
#ifdef MINE_CAMPAIGN
        pair(11,"Supplier paid",money(house_drum_bill()));
#else
        pair(11,"Supplier paid","$52");
#endif
        pair(12,"Known till",money(house.book.till));
#ifdef MINE_HOURS
        pair(13,"At lift choose Repair","A confirms");
#elif defined(MINE_CAMPAIGN)
        pair(13,"A to fix lift","Then B opens House");
#else
        pair(13,"A at lift","Repair");
#endif
        choices("Return to the mine","Stay in town",0);
        break;
    case H_BOOK: ledger(); break;
    case H_PAYOFF:
        heading(10,"SETTLE THE NOTE");
        pair(11,"Balance due",money(house.balance));
        pair(12,"Available",money(sim_investment_cash()));
        if (house_choices() == 1u) {
            pair(13,"Short by",money(house.balance-sim_investment_cash()));
            choices("Keep paying on sales",0,0);
        } else {
            pair(13,"Till after",money(house.book.till-house.balance));
            choices("Pay in full","Keep paying on sales",0);
        }
        break;
    case H_ENCOUNTER: encounter(); break;
    case H_RETURN:
#ifdef MINE_HOURS
        if (house.condition == NEWS_RECEIVED && house.drum && house.book.till < sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y))
            say("HERR KESSEL","Still short of the bill.","Try the Bank, Cinder Club","or Saint's Well on the map.");
        else if (house.condition < NEWS_RECEIVED)
            say("HERR KESSEL","I'll keep your seat. Wait","on the town map for the post.",0);
        else if (house.condition == NEWS_RECEIVED && house.loan)
            say("HERR KESSEL","Your drum's in the brake","van. At the lift, choose","Repair to fit it.");
#else
        if (house.condition == NEWS_RECEIVED && house.drum && house.book.till < sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y))
            say("HERR KESSEL","Still short of the bill.","Try the bank, the club","or the old well.");
        else if (house.condition < NEWS_RECEIVED)
            say("HERR KESSEL","Bank up the steps. Club","across the street. The well?","I won't speak of the well.");
        else if (house.condition == NEWS_RECEIVED && house.loan)
            say("HERR KESSEL","Your drum's in the brake","van. Get a fitter at the","lift when we arrive.");
#endif
        else say("HERR KESSEL","Last call for the pit.","Mind the step. It's a long","way down.");
        choices("Return to the mine","Stay in town",0);
        break;
    case H_FOREMAN:
        say("INEZ SHAW","Eight dollars up front.","I'll handle bills up to $6","if there's cash to spare.");
        if (house_choices() == 1u) choices("Need $8 above reserve",0,0);
        else choices("Appoint Shaw for $8","Not yet",0);
        break;
    case H_FOLLOWUP:
        say("INEZ SHAW","Boiler belt's torn. The","crew needs you. Check the","boiler left of the lift.");
        choices("Read and file",0,0);
        break;
    }
}
