/* The outer survey and the House register both use these terms. The
 * right to take a sample is separate from a continuing order for freight. */
#include "type.h"
#include "reach.h"
#include "rail.h"

static const char *const soils[]={
    "Gorse moor","Pine wood","High crag","Orra River",
    "Ash field","Reed fen","Parish","The split"
};
static const char *const trades[]={"Freight","Spa","Timber","Observatory"};
static const char *const rolls[]={"FREIGHT SIDINGS","TAKING THE WATERS","THE TIMBER ROAD","NIGHT GLASSES"};
static const uint8_t pictures[]={I_CAVE,I_SHORE,I_RAIL,I_PEAK};

static uint8_t trade(uint8_t n)
{
    return (uint8_t)(n-PLACES)/3u;
}

static void coordinate(uint8_t y,uint8_t h)
{
    char letter[2]={'A'+reach_y(h),0};
    add(y,letter);
    num(y,1u+reach_x(h));
}

static void label(uint8_t y,uint8_t n)
{
    reach_name(y,n);
    add(y,"   ");
    coordinate(y,reach_hex(n));
}

static void shorthand(uint8_t y,uint8_t n)
{
    uint8_t type=trade(n);
    if (!reach_charter(n)) {
        add(y,"Charter "); money(y,reach_price(n));
    } else if (!reach_running(n)) add(y,"Orders off");
    else if (!rail_city(n)) add(y,"No line to Orra");
    else if ((type==1u && !R.inventory[TONIC]) || (type==3u && !R.inventory[COIL]))
        add(y,type==1u ? "Needs Tonic" : "Needs Coil");
    else {
        add(y,"Every "); num(y,reach_frequency(n)); add(y," shifts");
    }
}

void reach_sign(uint8_t y,uint8_t h) MINE_BANKED
{
    uint8_t n=reach_node(h);
    if (n==NONE) {
        row(y,soils[reach_terrain(h)]);
        add(y,"   ");
        coordinate(y,h);
        add(y,reach_seen(h) ? "   Filed" : "   Survey +");
        if (!reach_seen(h)) money(y,reach_wage(h));
    } else {
        row(y,trades[trade(n)]);
        add(y,"   ");
        shorthand(y,n);
    }
}

static void product(uint8_t y,uint8_t n)
{
    uint8_t t=trade(n);
    if (!t) {
        row(y,"Receive one "); add(y,wares[n-PLACES]);
    } else if (t==2u) row(y,"Timber rent   +$4");
    else {
        row(y,"Sell one "); add(y,wares[t==1u ? TONIC : COIL]);
        add(y,"   +"); money(y,reach_value(n));
    }
}

/* Find the next departure, including across the sixteen-bit calendar
 * rollover. A three-shift interval can straddle the rollover twice. */
static uint8_t due(uint8_t n,uint8_t period)
{
    uint8_t delay=1;
    while ((uint16_t)(R.turn+delay)%period!=n%period) ++delay;
    return delay;
}

static void terms(uint8_t y,uint8_t n)
{
    uint8_t t=trade(n),d=reach_frequency(n);
    product(y,n);
    if (t==3u) {
        row(y+1u,"One note and +1 tremor");
        hint(y+2u,"Exchange price plus $13");
    } else if (t==1u) {
        row(y+1u,"Exchange price plus $10");
        hint(y+2u,"No tonic, no sale.");
    } else {
        row(y+1u,"No materials spent.");
        hint(y+2u,t==2u ? "Orra buys the sleepers." : "Sent to the warehouse.");
    }
    if (d) {
        uint8_t next=due(n,d);
        gold(y+3u,"Every "); num(y+3u,d); add(y+3u," shifts    Next +"); num(y+3u,next);
    } else gold(y+3u,"Needs a line to Saint Orra.");
}

static void service(uint8_t n)
{
    uint8_t t=trade(n);
    art(pictures[t],5,0);
    headline(5,"");
    label(5,n);
    status_line(6);
    terms(8,n);
    if (!reach_charter(n)) {
        if (R.home!=reach_hex(n)) {
            option(13,PG_RIDE,reach_hex(n),"Visit to take a charter");
        } else if (!reach_seen(R.home)) {
            option(13,OP_HERE,0,"Survey this station first");
        } else {
            review(13,ACT_CHARTER,n,"Take charter   "); money(13,reach_price(n));
        }
    } else {
        gold(12,"Orders   ");
        if (reach_running(n) && rail_city(n) && (t==0u || t==2u ||
                (t==1u ? R.inventory[TONIC] : R.inventory[COIL])))
            add(12,"Running");
        else shorthand(12,n);
        if (reach_running(n)) timed_order(13,ACT_SERVICE,n,"Suspend this order");
        else review(13,ACT_SERVICE,n,"Start a standing order");
    }
    option(14,OP_PLAN,n,"Plot a line from here");
    option(15,OP_STATION,n,"Find on the survey");
    option(16,PG_ROLL,0,"All twelve charters");
}

static void contract(uint8_t n)
{
    uint8_t t=trade(n),create=U.code==ACT_CHARTER;
    art(I_PAPER,5,create ? "TAKE A CHARTER" : "STANDING ORDER");
    status_line(6);
    gold(7,""); label(7,n);
    terms(8,n);
    if (create) {
        row(12,t&1u ? "Sales start on your order." : "Service starts on signing.");
        row(13,"One shift. Keep the rights.");
        option(14,OP_ACCEPT,0,"Pay   "); money(14,reach_price(n));
    }
#ifdef MINE_HOURS
    else if (reach_running(n)) {
        row(12,"No further shipments.");
        row(13,"Resume at this station.");
        option(14,OP_ACCEPT,0,"Suspend service");
    }
#endif
    else {
        row(12,t&1u ? "Draw stock automatically." : "Start on the next train.");
        row(13,"Suspend at any time.");
        option(14,OP_ACCEPT,0,"Authorise service");
    }
    option(15,OP_BACK,0,"Leave unsigned");
    footer("A Confirm    B Cancel");
}

static void register_page(void)
{
    uint8_t t=U.leaf;
    art(pictures[t],5,rolls[t]);
    status_line(6);
    for (uint8_t i=0;i<3u;++i) {
        uint8_t n=PLACES+3u*t+i,y=7u+i*3u;
        option(y,PG_SERVICE,n,""); label(y,n);
        product(y+1u,n);
        gold(y+2u,""); shorthand(y+2u,n);
    }
    option(16,PG_LINES,NONE,"All trains from Saint Orra");
}

static void sample(uint8_t y,uint8_t h)
{
    uint8_t good=reach_sample(h);
    uint8_t wage=reach_wage(h);
    if (good!=NONE && R.inventory[good]>=99u) good=NONE;
    add(y,"+"); money(y,wage);
    if (good!=NONE) { add(y,"   1 "); add(y,wares[good]); }
}

static void range(uint8_t h)
{
    static const char *const scraps[][2]={
        {"Every stone is inscribed", "with next Sunday's date."},
        {"The firs shed their rings", "all at once, like antlers."},
        {"In the cliff face a mouth", "closes round the sunset."},
        {"A bell tolls upstream.", "The boats turn by degrees."},
        {"The ash is warm. Beneath", "it, a seam of old receipts."},
        {"The reeds put down roots", "in the soles of your boots."},
        {"Twice the parish counted", "one too many at supper."},
        {"Your echo comes up first.", "It asks you to go back."},

        {"The wind on the moor", "knows the price of bread."},
        {"A coat hangs from a pine.", "Sap beads on the cuffs."},
        {"The face on the old coins", "is visible from this crag."},
        {"A drowning man has kept", "the ferry here for years."},
        {"A stove stands in the ash.", "Someone has laid a place."},
        {"Something in the fen", "mimics a kettle boiling."},
        {"At the post office a child", "collects a widow's pay."},
        {"The seam will take a coin.", "It gives two back in teeth."},

        {"The sheep stand quite still", "until the bells wear out."},
        {"The pines are numbered.", "One is wearing a ribbon."},
        {"There is a door up here.", "Its brass is warm to touch."},
        {"A net catches a dozen", "tiny silver spoons."},
        {"Each gust of ash outlines", "a different little house."},
        {"The bog has kept the lace", "and eaten all the iron."},
        {"A blind dog sits for its", "portrait on the town steps."},
        {"They built a fence here.", "Now it goes down for miles."},

        {"The heather is in bloom", "on one side of the road."},
        {"On a stump an open book", "puts down a new root."},
        {"Snow melts at the sound", "of a human voice."},
        {"The river runs uphill", "for an hour after dark."},
        {"One footprint in the ash.", "A very small one."},
        {"Shut your mouth. The fog", "is looking for a home."},
        {"The chapel clock has two", "minute hands. They race."},
        {"A wedding party below", "is calling for more wine."}
    };
    /* Each outlying business has a particular reason to need a line. */
    static const char *const tradesmen[][2]={
        {"At Coal Hospice the sick", "ask for a little more ash."},
        {"Each step is cut from Salt.", "The porters go barefoot."},
        {"They count the freight by", "the breathing of the sacks."},
        {"Each bath is let by the", "hour. Time is extra."},
        {"The invalids can walk.", "Their shadows still limp."},
        {"The cure is a trade secret.", "The widows own the spring."},
        {"One plank from every fir", "goes to the coffin works."},
        {"They fell the trees at dusk", "while the sap is asleep."},
        {"The logs arrive by river,", "all against the current."},
        {"No glass here points up.", "The new stars are below."},
        {"They catch a voice in wire", "and wind it round a Coil."},
        {"At noon they open the dome", "and count the missing suns."}
    };
    static const uint8_t image[]={I_SHORE,I_RAIL,I_PEAK,I_SHORE,I_CAVE,I_SHORE,I_PIT,I_CAVE};
    uint8_t n=reach_node(h),k=reach_terrain(h);
    /* Stable field notes cost no save bytes or market RNG draws. */
    uint16_t draw=(uint16_t)((R.seed^(h*257u))*40503u);
    uint8_t note=k+((draw>>11)&24u);
    const char *const *lines=n==NONE ? scraps[note] : tradesmen[n-PLACES];
    art(n==NONE ? image[k] : pictures[trade(n)],5,0);
    headline(5,"");
    if (n==NONE) { add(5,soils[k]); add(5,"   "); coordinate(5,h); }
    else label(5,n);
    status_line(6);
    row(7,lines[0]); row(8,lines[1]);
    if (!reach_seen(h)) {
        uint8_t ore=reach_sample(h);
        hint(10,ore!=NONE && R.inventory[ore]==99u ? "Stock full. Sell sample $3." : "Survey once    One shift");
        order(11,ACT_EXPLORE,h,"File report   "); sample(11,h);
    } else {
        gold(10,"Report filed");
        hint(11,n==NONE ? "No further grant here." :
             reach_charter(n) ? "Manage your charter." : "You may take a charter.");
    }
    if (n!=NONE) {
        option(12,PG_SERVICE,n,""); add(12,trades[trade(n)]); add(12,"    "); shorthand(12,n);
        option(13,OP_PLAN,n,"Plot a line from here");
    } else option(13,PG_ROLL,0,"Find a charter");
    option(14,PG_SHIFT,0,"Run the works");
    option(15,PG_WORLD,0,"Regional map");
    option(16,OP_DESK,0,"House desk");
}

void reach_receipt(void) MINE_BANKED
{
    uint8_t h=R.home,n=reach_node(h);
    art(I_PAPER,5,"SURVEY FILED");
    status_line(6);
    row(8,soils[reach_terrain(h)]); add(8,"   "); coordinate(8,h);
    gold(9,"Fee   +"); money(9,R.act_value);
    if (R.act_good<RAW) { add(9,"   1 "); add(9,wares[R.act_good]); }
    if (n!=NONE) {
        row(11,"A charter is available.");
        option(13,PG_SERVICE,n,"Review the terms");
    } else {
        row(11,"The clerk has marked your");
        row(12,"map in indelible ink.");
        option(13,PG_WORLD,0,"Return to the survey");
    }
    option(14,OP_BACK,0,"Close this letter");
}

/* Timetables are public. This is a forecast of the manifest, never
 * an oracle for remote mine output or the fate of an unopened letter. */
static void manifest(void)
{
    uint8_t cargo[3]={0},tonic=0,coil=0,rent=0,open=0,cut=0;
    for (uint8_t n=PLACES;n<STATIONS;++n) {
        if (!reach_running(n)) continue;
        uint8_t period=reach_frequency(n);
        if (!period) { ++cut; continue; }
        ++open;
        if (due(n,period)!=1u) continue;
        if (n<11u) ++cargo[n-PLACES];
        else if (n<14u) ++tonic;
        else if (n<17u) rent+=reach_value(n);
        else ++coil;
    }
    headline(0,"NEXT TRAIN LOADS");
    status_line(1);
    gold(3,"Fares  +"); money(3,rail_income()); add(3,"    Timber  +"); money(3,rent);
    caption(4,"Running   ",open); add(4,"   No line   "); num(4,cut);
    if (!open) {
        gold(6,"No cargo due");
        row(7,"Survey a station, then buy");
        row(8,"a charter on arrival.");
        row(9,"Link it to Saint Orra and");
        row(10,"start a standing order.");
        hint(12,"Fares need no charter.");
    } else {
        gold(6,"Inbound next shift");
        caption(7,"Cinder ",cargo[0]); add(7,"  Salt "); num(7,cargo[1]);
        add(7,"  Ichor "); num(7,cargo[2]);
        gold(8,"Due for sale    Need / Held");
        row(9,"Tonic   "); num(9,tonic); add(9," / "); num(9,R.inventory[TONIC]);
        add(9,"   +"); money(9,reach_value(11)); add(9," each");
        row(10,"Coil     "); num(10,coil); add(10," / "); num(10,R.inventory[COIL]);
        add(10,"   +"); money(10,reach_value(17)); add(10," each");
        if (coil) hint(11,"Each Coil stirs a tremor.");
        else hint(11,"Keep space for deliveries.");
        if (coil>R.inventory[COIL] || tonic>R.inventory[TONIC]) gold(12,"Short stock delays sales.");
        else if (coil || tonic) hint(12,"Suspend to keep this stock.");
        else hint(12,"No sales on the next run.");
    }
    option(13,PG_ROLL,0,"Review charter orders");
    option(14,PG_LINES,NONE,"Railway ledger");
    option(15,PG_BAG,0,"Warehouse");
    option(16,OP_BACK,0,"Return");
}

void page_range(void) MINE_BANKED
{
    switch (U.page) {
    case PG_SHIFT: manifest(); break;
    case PG_ROLL: register_page(); break;
    case PG_RANGE: range(R.home); break;
    case PG_SERVICE: service(U.ref); break;
    case PG_CONFIRM: contract(U.arg); break;
    }
}
