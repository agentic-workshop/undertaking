#include "primer.h"
#include "type.h"

#ifdef MINE_HOURS
static const uint8_t notes[]={
    HI_GOODS,HI_PRICE,HI_PRODUCTION,HI_RESEARCH,HI_TENDER,HI_LEVERAGE,
    HI_WARD,HI_SUPPORT,HI_HEAT,HI_SURETY,HI_PURSE,HI_LOANS,HI_DEBT,
    HI_REPAIR,HI_INTEREST,HI_MAIL,HI_AUTHORITY,HI_CARGO,HI_ROUTE,
    HI_UPKEEP,HI_WARDS,HI_ROUTE,HI_CHARTER,HI_FREIGHT
};
typedef char AllNotes[sizeof notes==PR_TOTAL-PR_HELD ? 1 : -1];
#endif

/* Keep the type and its compositor in this bank. The book reads only
 * public information, even when the House is a long ride from a pit. */
typedef struct {
    const char *title, *lead;
    const char *lines[8];
    uint8_t see[3];
} Article;

static const Article articles[]={
    {"Use, Yield and Held","Held is in your warehouse.",
     {"Use is what one batch costs.",
      "Yield is what you get back.",
      "'For sale' belongs to the",
      "Exchange until you buy it.",
      "Start with 3 Salt. Use 1",
      "and 1 Cinder to make Glass.",
      "You hold 2 Salt. A Twin",
      "mould can yield 2 Glass."},
     {PR_SALT,PR_ORDER,PR_MARKET}},

#ifdef MINE_HOURS
    {"Exchange prices","A signed lot costs a quarter.",
     {"Ask is the price to buy.",
      "Bid is the price to sell.",
      "A opens a ticket. Set size.",
      "Check first and last price.",
      "A signs the lot. B cancels.",
      "Bids fall as shelves fill.",
      "Check Prices and forecast",
      "for buyers and rail demand."},
     {PR_HELD,PR_STUDY,PR_HEAT}},
#else
    {"Exchange prices","The House pays for purchases.",
     {"Buy at the asking price.",
      "Sell for $2 less.",
      "At 6 Heat the gap grows to $3.",
      "Trading takes no time.",
      "Sold means the shelf is bare.",
      "Raw stock returns by shift.",
      "Public study brings new goods",
      "to market as the city grows."},
     {PR_HELD,PR_STUDY,PR_HEAT}},
#endif

    {"Making a batch","Ward > Refine > Make",
     {"Take one of each ingredient",
      "to an open workshop. Guests",
      "pay $4 from the House. Your",
      "own bench is free by hand.",
#ifdef MINE_HOURS
      "Hand work takes two quarters.",
      "A steward can run one batch",
      "per shift for $1, unless a",
      "Cold still or Governor fits."},
#else
      "A steward can run one batch",
      "per shift for $1 House cash.",
      "Fit a Cold still or Governor",
      "in Machine sockets to waive it."},
#endif
     {PR_HELD,PR_WARD,PR_STUDY}},

#ifdef MINE_HOURS
    {"Patents and rank","Open the House Patent Book.",
     {"Every mine shares the book.",
      "Left and Right change branch.",
      "Read the price and ranks.",
      "Check the study it needs.",
      "Metallurgy I opens Coils.",
      "Binding I opens Seals.",
      "Engineering rank I opens",
      "gear. The mine buys the gear."},
     {PR_ORDER,PR_COIL,PR_SEAL}},
    {"Commissions","Exchange > Commission",
     {"Deliver the requested good",
      "from your warehouse.",
      "Check the quoted payment.",
      "You also earn one leverage.",
      "Delivery takes one shift.",
      "It uses the family stamp.",
      "A tender uses that stamp too.",
      "Wait for the next book."},
     {PR_LEVERAGE,PR_HELD,PR_ORDER}},
#else
    {"Study and rank","Visit Orra College in town.",
     {"Study Coils for rank 1,",
      "then Seals for rank 2.",
      "Allow one shift per rank",
      "and $20 then $35 House cash.",
      "If public rank is ahead of",
      "yours, save $6. Each study",
      "uses one survey note if held",
      "for a further $4 saving."},
     {PR_ORDER,PR_COIL,PR_SEAL}},

    {"Commissions","Exchange > Commission",
     {"Deliver one of the requested",
      "goods from your warehouse.",
      "The House gets the asking",
      "price plus $12 immediately.",
      "You also earn one leverage.",
      "Delivery takes a shift, so",
      "allow for debt payments.",
      "The next request will differ."},
     {PR_LEVERAGE,PR_HELD,PR_ORDER}},
#endif

    {"Leverage","A favour owed to your House.",
     {"Gain one when a family pays",
      "back a loan, for a commission",
      "or by making a Seal by hand",
      "with the Proof die fitted.",
      "In a ward you lease, Call in",
      "a debt spends one for up to",
      "2 support. Spend two to stop",
      "a writ before the hearing."},
     {PR_COMMISSION,PR_ADVANCE,PR_HEAT}},

    {"Ward and workshop","A ward is a city district.",
     {"Its workshop is the business",
      "there. The Glassworks makes",
      "Glass. Even a guest can use",
      "the bench for $4 a batch.",
      "A lease gives one workshop",
      "and room to grow. Choose",
      "Neighbourhood to find a lot.",
      "Each ward has one vote."},
     {PR_BLOCKS,PR_VOTE,PR_ORDER}},

    {"Support and votes","3 support secures one vote.",
     {"Take a lease for 1 support.",
      "Canvass for one more. Pay",
#ifdef MINE_HOURS
      "the signed quote. Standing",
      "and Council affect it.",
      "A closure suspends the vote.",
      "A regent and defences help.",
#else
      "$10 plus $2 per support from",
      "the House and spend a shift.",
      "Council privilege saves $4.",
      "A raid suspends the vote.",
#endif
      "Call in a debt for support",
      "or buy blocks two and five."},
     {PR_LEVERAGE,PR_PRIVILEGES,PR_BOND}},

    {"Heat and writs","Heat makes trade dearer.",
     {"Club credit adds 2 Heat.",
      "Theft adds 4. If a repeat",
      "takes Heat to 8 or more,",
      "Customs calls a hearing.",
      "In town, Debts & advances",
      "lets you quash the writ for",
      "2 leverage before the fine.",
      "Fines take up to $5 a shift."},
     {PR_LEVERAGE,PR_CREDIT,PR_MARKET}},

    {"Council bond","Stand at Council in town.",
     {"Hold two pit leases, three",
      "ward votes and one Seal.",
      "You keep the Seal. Council",
      "checks the last pit reports.",
      "Two open pits waive the bond.",
#ifdef MINE_HOURS
      "Read the exact cash quote.",
      "Banking, standing and",
      "frontage can change it."},
#else
      "Each missing report of an",
      "open pit costs $18 or $12",
      "with the Bank privilege."},
#endif
     {PR_REPORT,PR_PRIVILEGES,PR_SEAL}},

    {"House and pit cash","Two purses. Check the label.",
     {"House funds trade, leases,",
      "patrols and Restore service.",
      "The pit till pays the crew",
      "and orders in direct command.",
#ifdef MINE_HOURS
      "Mine works lets you send $24",
      "from the House to the mine.",
      "Send spare cash pays the",
      "House from the mine instead."},
#else
      "At Mine works send $24 down",
      "from the House. Draw surplus",
      "brings back cash above $24",
      "when the pit is out of debt."},
#endif
     {PR_CARGO,PR_PIT,PR_CREDIT}},

    {"City credit","One city loan at a time.",
     {"Bank lends $48. Repay $56",
      "at $4 a shift. Term 16 shifts.",
      "Club lends $90. Repay $126",
      "at $7 a shift. Term 19 shifts.",
      "Marquis lends $70. Owe $84",
      "in 12 shifts or risk losing",
      "your best ward's support.",
#ifdef MINE_HOURS
      "Check term and standing."},
#else
      "All collect from the House."},
#endif
     {PR_OPENING,PR_PIT,PR_ADVANCE}},

    {"Opening agreement","The first pit pays from sales.",
     {"Repair and Growth take one",
      "quarter. Club takes half.",
      "A tithe claims three loads,",
      "including their samples.",
      "Growth may face inspection",
      "on sale two. A missing extra",
      "drill can cost $40. Check",
      "Balance sheet for the note."},
     {PR_CREDIT,PR_PIT,PR_CARGO}},

#ifdef MINE_HOURS
    {"Pit credit and arrears","Red means payroll is at risk.",
     {"You may spend the last $1.",
      "Only wages and vital repairs",
      "can use up to $48 in credit.",
      "The House buys coal." ,
#else
    {"Pit credit and arrears","Ordinary builds leave $24.",
     {"The pit can use that reserve",
      "then borrow up to $48 for",
      "wages, vital coal and most",
      "repairs. Debt blocks builds.",
#endif
      "In command, sales and salvage",
      "pay arrears. For a strike,",
      "Restore service pays them",
      "from your House instead."},
     {PR_HOUSE,PR_OPENING,PR_REPORT}},

    {"Lending to families",
#ifdef MINE_HOURS
     "Ward > Lend   Pay $26.",
#else
     "Ward > Lend   House pays $26.",
#endif
     {"In four shifts collect cash",
      "and one leverage. The first",
      "loan to each family returns",
      "$34 to $41. Check the quote.",
      "To renew at that rate, show",
      "output on an open pit or this",
      "ward's last report. Without",
      "it, only $22 comes back."},
     {PR_REPORT,PR_LEVERAGE,PR_CREDIT}},

    {"Reports and delays",
#ifdef MINE_HOURS
     "Cabinet > Works > Titles",
#else
     "Select > Holdings",
#endif
     {"Age counts shifts since the",
      "last signed report. Compare",
      "Report with Now. Next mail",
      "counts shifts to delivery.",
      "A distant pit can fail before",
      "word reaches you. Visit the",
      "holding for fresh figures.",
      "Dove Relay speeds the post."},
     {PR_CARGO,PR_RAIL,PR_STEWARD}},

#ifdef MINE_HOURS
    {"Stewards and regents","Open Staff in the Cabinet.",
     {"Retain, then choose a post.",
      "Check authority at that post.",
      "It must match the severity.",
      "Pits need cash for the bill.",
      "House pays bills elsewhere.",
      "Check loyalty and conduct.",
      "Read dated reports for harm.",
      "A regent helps hold votes."},
     {PR_REPORT,PR_HOUSE,PR_VOTE}},
#else
    {"Stewards and regents","Select > Officers & regent",
     {"One officer holds one post.",
      "A steward needs authority",
      "at least equal to severity",
      "and cash for the repair.",
      "Pits pay locally. The House",
      "pays elsewhere. A long delay",
      "can cost a life. A regent",
      "defends votes in your absence."},
     {PR_REPORT,PR_HOUSE,PR_VOTE}},
#endif

    {"Cargo and dividends","Ore at drills is still buried.",
     {"Only sound, connected drills",
      "count. Held is in storage.",
      "Orders show ore sold and",
      "the change in goods held.",
      "Reports bring samples and",
#ifdef MINE_HOURS
      "cash above payroll plus $6.",
#else
      "cash over $28 in the pit till.",
#endif
      "Keep up to 99 of each good.",
      "Excess cargo sells for $2 each."},
     {PR_REPORT,PR_HOUSE,PR_HELD}},

    {"Depot and relay","Lease on the regional map.",
     {"Iron Depot cuts long rides",
#ifdef MINE_HOURS
      "by one shift while open.",
      "Check the trip before",
      "deciding road or rail.",
#else
      "by one shift. Your pit crews",
      "pay $2 less per load while",
      "the depot stays open.",
#endif
      "Dove Relay cuts mail time by",
      "one shift. Raise it to grade",
      "two for mail in one shift.",
      "A train may be faster still."},
     {PR_REPORT,PR_CARGO,PR_TRACK}},

    {"Neighbourhoods","Start at a leased workshop.",
     {"Buy a block touching yours.",
      "Two sides save $3. Look for",
      "a service before you buy.",
      "Each ward funds one at a time.",
      "Each pair pays $1, rounded",
      "up. Rent stops growing at $2",
      "per support. No support or",
      "a closure? No street rents."},
     {PR_WARD,PR_VOTE,PR_PRIVILEGES}},

    {"Civic privileges","Exchange > Street directory",
     {"Choose an office. Hold two",
      "sides. Sponsor a service on",
      "one. A gold star appears.",
      "Council cuts canvass by $4.",
      "College cuts fittings by $3.",
      "Bank cuts surety. Club cools",
      "Heat. The Exchange pays $1",
      "more for a finished good."},
     {PR_BLOCKS,PR_BOND,PR_MARKET}},

    {"Lay a railway","Select > Regional map",
     {"A on a station. Pick Plot a",
      "line. A on a second station",
      "shows you the price and who",
      "stands to gain. B cancels.",
      "A+B shows all twenty stops.",
      "A crossing needs a station",
      "to change trains. A direct",
      "ride costs a single shift."},
     {PR_RAIL,PR_CHARTERS,PR_REPORT}},

    {"Charters","Balance sheet > Register",
     {"Pick a station and visit it.",
      "File a report. Take a charter",
      "for the fee shown. Connect",
      "to Orra by rail. A branch",
      "works too. Give sales orders",
      "separately. Suspend them",
      "from the Charter register.",
      "Keep your rights either way."},
     {PR_TRACK,PR_SHIPMENTS,PR_HOUSE}},

    {"Station freight","A direct train calls every",
     {"three shifts. One change",
      "takes four. More take five.",
      "Freight stops send samples.",
#ifdef MINE_HOURS
      "Read signed sales terms.",
      "Look for freight demand",
      "and route bonuses before",
      "ordering more goods.",
      "Open the Consignment Office."},
#else
      "Timber remits $4 per call.",
      "A spa buys Tonic at $10 over",
      "market. An observatory pays",
      "$13 over for a Coil, with one",
      "study note and one tremor."},
#endif
     {PR_CHARTERS,PR_STUDY,PR_COIL}}
};

typedef char AllArticles[sizeof articles/sizeof *articles==PR_TOTAL-PR_HELD ? 1 : -1];

static const char *const chapters[]={
    "Terms and goods", "Goods and recipes", "Cash and credit",
    "Wards and influence", "Holdings and reports"
};

static void link(uint8_t y,uint8_t ref)
{
    option(y,PG_PRIMER,ref,ref<PR_CINDER ? chapters[ref] :
        ref<PR_HELD ? wares[ref-PR_CINDER] : articles[ref-PR_HELD].title);
}

static void contents(uint8_t ref)
{
    static const uint8_t topics[][8]={
        {PR_HOUSE,PR_CREDIT,PR_OPENING,PR_PIT,PR_ADVANCE,PR_COMMISSION,PR_MARKET},
        {PR_WARD,PR_VOTE,PR_LEVERAGE,PR_BOND,PR_HEAT,PR_BLOCKS,PR_PRIVILEGES},
        {PR_REPORT,PR_STEWARD,PR_CARGO,PR_RAIL,PR_TRACK,PR_CHARTERS,PR_SHIPMENTS}
    };
    headline(0,chapters[ref]);
    if (ref==PR_INDEX) {
        gold(2,"By subject");
        for (uint8_t i=1;i<PR_CINDER;++i) link(2u+i,i);
        gold(8,"At a glance");
        link(9,PR_SALT);
        link(10,PR_LEVERAGE);
        link(11,PR_HELD);
        link(12,PR_WARD);
        link(13,PR_BOND);
#ifdef MINE_HOURS
        option(14,PG_MANUAL,HI_INDEX,"[i] Look up a term");
#endif
        hint(15,"Reading takes no time.");
    } else if (ref==PR_GOODS) {
        gold(2,"Raw goods");
        gold(7,"Refined goods");
        for (uint8_t i=0;i<GOODS;++i) {
            uint8_t y=i+(i<RAW ? 3u : 5u);
            link(y,PR_CINDER+i);
            add(y,"     Held   "); num(y,R.inventory[i]);
        }
        link(13,PR_HELD);
        link(14,PR_ORDER);
        option(15,PG_RECIPES,GLASS,"Read all recipes");
    } else {
        const uint8_t *refs=topics[ref-PR_CASH];
        for (uint8_t i=0;refs[i];++i) link(2u+2u*i,refs[i]);
    }
}

typedef struct {
    const char *lead, *use, *second;
    uint8_t see[2];
} WareEntry;

static const WareEntry goods[]={
#ifdef MINE_HOURS
    {"Clinker used in two recipes.",
#else
    {"Black grit that burns cold.",
#endif
     "With Salt it makes Glass.",
     "With Glass it makes a Coil.",{PR_GLASS,PR_COIL}},
    {"Pale crystals from the rock.",
     "With Cinder it makes Glass.",
     "With Ichor it makes Tonic.",{PR_GLASS,PR_TONIC}},
    {"What bleeds from the stone.",
     "With Salt it makes Tonic.",
     "Take both to Physic Row.",{PR_TONIC,PR_SALT}},
    {"A pane that holds a shadow.",
     "Add Cinder for a Coil.",
#ifdef MINE_HOURS
     "Metallurgy I opens Coils.",{PR_COIL,PR_SALT}},
#else
     "Study Coils at the College.",{PR_COIL,PR_SALT}},
#endif
    {"A cordial for the unquiet.",
     "Add a Coil for a Seal.",
     "Ash Chapel takes Tonic too.",{PR_SEAL,PR_ICHOR}},
    {"Wire wound on dark glass.",
     "Add Tonic for a Seal.",
     "Take both to Seal Court.",{PR_SEAL,PR_GLASS}},
    {"A mark of lawful authority.",
     "Hold one to stand at Council.",
     "Keep it for the road ahead.",{PR_BOND,PR_COIL}}
};

typedef char AllGoods[sizeof goods/sizeof *goods==GOODS && PR_HELD==PR_CINDER+GOODS ? 1 : -1];

static void material(uint8_t i)
{
    const WareEntry *entry=goods+i;
    headline(0,wares[i]);
    gold(1,entry->lead);
    if (i<RAW) {
        row(3,"Pit    ");
        for (uint8_t p=0;p<PITS;++p) if (R.mineral[p]==i) add(3,site(p));
        row(4,"Pit sales yield samples by");
        row(5,"post. Try surveys too.");
    } else {
        uint8_t rank=campaign_need(i);
        row(3,wards[i-GLASS]);
#ifdef MINE_HOURS
        if (rank) add(3,i==SEAL ? "   Binding I" : "   Metallurgy I");
#else
        if (rank) { add(3,"    College rank "); num(3,rank); }
#endif
        row(4,"Use 1 "); add(4,wares[campaign_supplies(i,0)]);
        add(4," + 1 "); add(4,wares[campaign_supplies(i,1)]);
        row(5,"Guest fee   $4 House cash");
    }
    row(6,"Or buy with House cash in town.");
    row(8,entry->use);
    row(9,entry->second);
    gold(11,"Held   "); num(11,R.inventory[i]);
    add(11,"     House   "); money(11,R.cash);
    if (R.where==CITY) {
        option(12,PG_GOOD,i,"Exchange    Inspect "); add(12,wares[i]);
    } else option(12,PG_RIDE,R.posts[CITY],"Quote ride to Saint Orra");
    link(13,entry->see[0]);
    link(14,entry->see[1]);
    option(15,PG_RECIPES,i,"Recipe map    "); add(15,wares[i]);
    link(16,PR_GOODS);
}

void page_primer(void) MINE_BANKED
{
    uint8_t ref=U.ref;
    if (ref>=PR_TOTAL) ref=PR_INDEX;
    if (ref<PR_CINDER) contents(ref);
    else if (ref<PR_HELD) material(ref-PR_CINDER);
    else {
        const Article *a=articles+(ref-PR_HELD);
        headline(0,a->title);
        if (ref==PR_LEVERAGE) { add(0,"    Held "); num(0,R.leverage); }
        gold(1,a->lead);
        for (uint8_t i=0;i<8;++i) row(i+(i<4 ? 3u : 4u),a->lines[i]);
#if defined(MINE_TRIAL) && !defined(MINE_HOURS)
        if (ref==PR_MARKET && TRIAL_ON(T_MARKET)) {
            row(4,"Bids start $2 lower.");
            row(5,"At 6 Heat the gap adds $1.");
            row(6,"Frontage helps made goods.");
            row(8,"Bids fall as shelves fill.");
            row(9,"Each band holds 4 raw or");
            row(10,"16 finished goods. Split");
            row(11,"sales keep the same total.");
        }
        if (ref==PR_BLOCKS && TRIAL_ON(T_ESTATE)) {
            row(8,"After 3 blocks, idle wards");
            row(9,"pay up to $"); num(9,TRIAL_UPKEEP_CAP); add(9," from rent.");
            row(10,"A standing order waives it");
            row(11,"when it makes a batch.");
        }
        if (ref==PR_STEWARD && TRIAL_ON(T_STEWARD)) {
            row(8,"At severity 5 or more a");
            row(9,"steward can die after five");
            row(10,"shifts. Mail takes time.");
            row(11,"Ride to restore service.");
        }
#endif
#ifdef MINE_HOURS
        option(12,PG_MANUAL,notes[ref-PR_HELD],"[i] Read the current rule");
#endif
        for (uint8_t i=0;i<3;++i) link(13u+i,a->see[i]);
        link(16,PR_INDEX);
    }
}
