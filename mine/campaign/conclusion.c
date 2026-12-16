#include "type.h"
#ifdef MINE_HOURS
#include "hours/relics.h"
void hours_ascent(void) MINE_BANKED;
#endif

static const char *const rites[]={"","Seal the mountain","Crown a rival","Open the gate"};
static const char *const titles[]={"","THE WARDEN","THE USURPER","THE ASCENDANT","THE EMPTY CHAIR"};
static const char *const omens[][3]={
    {"Every bell in Saint Orra","rings once. The echo is","still under your feet."},
    {"Antlers lace the viaduct.","Deep in the velvet you see","your father's wedding ring."},
    {"The snow is alive. A wing","brushes the sun and all","the lamps go out."}
};

#ifdef MINE_TRIAL
static void chapel_offers(void)
{
#ifdef MINE_HOURS
    caption(11,"",R.clock); add(11," left");
#else
    caption(11,"T",R.clock);
#endif
    if (R.trial_chapel&TRIAL_OFFERED) {
        add(11,"   Next visit "); num(11,trial_next_ward_price()); add(11," " WARE_TONIC);
    } else if (R.clock>28u)
#ifdef MINE_HOURS
        add(11,"   Offer at 28 or less");
#else
        add(11,"   Offer at T28 or less");
#endif
    else add(11,"   The Sleeper stirs.");
    if (R.pact) {
        gold(12,"Oath to "); add(12,powers[R.patron]);
        caption(13,WARE_TONIC " held ",R.inventory[TONIC]);
    } else {
        row(12,"The rivals ask for an oath.");
        option(13,PG_OATH,0,"Oath 1 " WARE_TONIC "   Held "); num(13,R.inventory[TONIC]);
    }
#ifdef MINE_HOURS
    review(14,ACT_WARD,0,""); num(14,trial_ward_price()); add(14," " WARE_TONIC " for ");
    num(14,5u+hours_level(HX_CHEMISTRY)); add(14," shifts");
#else
    order(14,ACT_WARD,0,""); num(14,trial_ward_price()); add(14," " WARE_TONIC " for 5 shifts");
#endif
}
#endif

static void chapel(void)
{
    art(I_WELL,10,"ASH CHAPEL");
#ifdef MINE_TRIAL
    if (TRIAL_ON(T_CHAPEL) && R.crisis) chapel_offers();
    else
#endif
    {
        if (R.pact) {
            row(11,"Your name is written under");
            gold(12,powers[R.patron]);
            if (R.crisis) caption(13,WARE_TONIC " held    ",R.inventory[TONIC]);
        } else {
            row(11,"Two outcasts want the chair");
            row(12,"beneath the mountain.");
            option(13,PG_OATH,0,"Offer 1 " WARE_TONIC "    Held "); num(13,R.inventory[TONIC]);
        }
        if (R.crisis) {
#ifdef MINE_HOURS
            order(14,ACT_WARD,0,"1 " WARE_TONIC " for 5 shifts   ");
            num(14,R.clock); add(14," left");
#else
            order(14,ACT_WARD,0,"1 " WARE_TONIC " for 5 shifts   T"); num(14,R.clock);
#endif
        }
    }
    option(15,PG_WORLD,0,"Regional map");
    option(16,OP_TOWN,0,"Return to town");
}

static void oath(void)
{
    art(I_CHAPEL,5,"THE DISPOSSESSED");
    row(7,"One " WARE_TONIC " to give them form.");
    row(8,"Swear to crown your ally.");
    row(9,"Both other paths break the oath.");
    caption(10,WARE_TONIC " held    ",R.inventory[TONIC]);
    uint8_t y=12;
    for (uint8_t i=0;i<SPIRITS;++i)
        if (i!=R.sleeper && !R.pact) review(y++,ACT_PACT,i,powers[i]);
    if (R.pact) gold(12,powers[R.patron]);
    option(15,PG_PATHS,0,"Read the three paths");
    option(16,OP_TOWN,0,"Return to town");
}

#ifndef MINE_HOURS
static void paths(void)
{
    headline(0,"THE THREE PATHS");
    gold(1,"Three trials. Keep resolve.");
    for (uint8_t route=1;route<=3;++route) {
        uint8_t y=route*3;
        gold(y,rites[route]);
        if (route==2 && !R.pact) row(y+1u,"Swear at Ash Chapel first.");
        else if (route==3 && !R.crisis) row(y+1u,"Its ore, " WARE_ICHOR ", " WARE_SEAL);
        else {
            for (uint8_t i=0;i<3;++i) {
                uint8_t g=campaign_toll(route,i);
                if (i) add(y+1u,", ");
                add(y+1u,wares[g]);
            }
        }
    }
    if (R.pact) { row(8,"Oath to "); add(8,powers[R.patron]); }
    else row(8,"Then " WARE_TONIC ", ally's ore, " WARE_SEAL);
    caption(12,"Leverage    ",R.leverage);
    row(13,"A favour softens the cost.");
    row(14,"Defiance costs two more.");
    option(15,PG_BAG,0,"See provisions");
    option(16,OP_ATLAS,R.victory ? PEAK : CITY,R.victory ? "Find the summit" : "Find the Council");
}
#endif

static void mountain(void)
{
    if (!R.victory) {
        art(I_PEAK,5,"MOUNT ORRA");
#ifdef MINE_HOURS
        row(7,"Upper Survey House open.");
        row(8,"Only the Lord Provost");
        row(9,"may unseal the summit.");
        status_line(11);
        option(12,PG_APPEAL,NONE,"Survey House hearings");
#else
        row(7,"The royal survey ends here.");
        row(8,"Only a Lord Provost may");
        row(9,"break the city's lock.");
        status_line(11);
#endif
#ifdef MINE_HOURS
        option(13,OP_TOWN,0,"Review ride to Saint Orra");
#else
        option(13,OP_TOWN,0,"Return to town");
#endif
        option(14,PG_WORLD,0,"Regional map");
        option(15,PG_GOAL,0,"Next objective");
#ifdef MINE_HOURS
        option(16,PG_PATHS,0,"Plan the ascent");
#endif
        return;
    }
    art(I_BELL+R.sleeper,10,powers[R.sleeper]);
#ifdef MINE_HOURS
    caption(11,"",R.clock); add(11," shifts left   Leverage "); num(11,R.leverage);
    for (uint8_t i=1;i<=3;++i) {
        uint8_t y=i+11u;
        order(y,ACT_RITE,i,rites[i]);
        uint8_t bonus=hours_relic_resolve(i);
        if (bonus) { add(y," +"); num(y,bonus); add(y," resolve once"); }
    }
#else
    caption(11,"Shifts   ",R.clock); add(11,"     Leverage   "); num(11,R.leverage);
    for (uint8_t i=1;i<=3;++i) order(i+11u,ACT_RITE,i,rites[i]);
#endif
#ifdef MINE_HOURS
    option(15,PG_PATHS,0,"Plan the ascent");
    option(16,PG_APPEAL,NONE,"Survey House hearings");
    footer("A Pick   B Back   Sel House");
#else
    option(15,PG_PATHS,0,"Read the three paths");
    option(16,PG_WORLD,0,"Go back down");
    footer("A Enter   B Region   Sel House");
#endif
}

/* One voice on each side of a bargain. The speaker in the trials is
 * always the Sleeper in the portrait. Only the victor gets the last word. */
typedef struct {
    const char *ask[3],*end[4];
} Rite;

static const Rite *rite(uint8_t route)
{
    static const Rite wardens[SPIRITS]={
        {{"A pane of Glass for my echo.",
          "Bind my tongue. I'll keep still.",
          "I sleep. You toll for the dead."},
         {"The Bell falls silent. At dusk",
          "you climb the tower and ring",
          "once for each name on the",
          "roll. It takes all night."}},
        {{"Hobble me. The rails are yours.",
          "Glass for your father's ring.",
          "I yield the hill. Spare my herd."},
         {"The trains run again.",
          "You wear your father's ring.",
          "Each spring a tine of gold",
          "grows through the band."}},
        {{"Glass for the sun, little wick.",
          "Wind my silk. Keep the thread.",
          "Seal me in. Pay my spinners."},
         {"The seal takes. A hundred",
          "years of wages are still",
          "owed below. You pay the",
          "widows first."}}
    };
    /* For each Sleeper the two claimants follow in cyclic order. */
    static const Rite crowns[SPIRITS][2]={
        { /* Bell yields to Stag or Queen */
            {{"A sip. I'll call the Stag.",
              "Salt for the sound of hooves.",
              "I go. Who will ring for you?"},
             {"The Stag signs with a hoof.",
              "He takes the city bells in",
              "lieu of rent. At dawn your",
              "ribs begin to ring."}},
            {{"Wet my tongue. I'll call her.",
              "Ichor to give my echo wings.",
              "The belfry goes with the crown."},
             {"By dawn the belfry holds",
              "a single white cocoon.",
              "The Queen pays a full wage",
              "to the man who rocks it."}}
        },
        { /* Stag yields to Queen or Bell */
            {{"A draught to ease the skinning.",
              "Ichor. She likes the velvet wet.",
              "My hide for her coronation."},
             {"At court the Queen wears",
              "the hide of the Stag. In one",
              "white ear she wears your",
              "father's wedding ring."}},
            {{"Give me a drink. I'll take the bit.",
              "Cinder for his bronze throat.",
              "My pasture for his steeple."},
             {"The Bell rings in a new law.",
              "All deer have leave to pass.",
              "Your father walks across",
              "the viaduct at dawn."}}
        },
        { /* Queen yields to Bell or Stag */
            {{"One sip. I'll fold my wings.",
              "Cinder to melt down my crown.",
              "He can have it. Spare my eggs."},
             {"The Bell has the Queen's",
              "crown struck into coins.",
              "Each spring your wages",
              "hatch in your pocket."}},
            {{"One last taste of summer.",
              "Salt for his winter pasture.",
              "My throne for a little light."},
             {"The Stag grants the Queen",
              "a single lamp in exile.",
              "Each winter all the snow",
              "drifts towards it."}}
        }
    };
    static const Rite gates[SPIRITS]={
        {{"A little Cinder. I'll cast you.",
          "Your blood or mine, Provost?",
          "I speak. You go on the coin."},
         {"You sign in your own hand.",
          "By morning every face on",
          "every coin in Saint Orra",
          "looks like yours."}},
        {{"Salt for the trail to my gate.",
          "Feed the roots of your crown.",
          "Trade his ring for my antlers."},
         {"Your profile fills the new",
          "penny. In spring the antlers",
          "branch. The mint must cut",
          "a larger die."}},
        {{"One drop for the left wing.",
          "One more. I'll teach you night.",
          "Give me the face you outgrew."},
         {"Your face is legal tender.",
          "At night the coins beat",
          "at the windows of the mint,",
          "trying to reach the lamp."}}
    };
    if (route==SEALED) return &wardens[R.sleeper];
    if (route==ASCENDED) return &gates[R.sleeper];
    return &crowns[R.sleeper][R.patron!=(R.sleeper+1u)%SPIRITS];
}

static void clash(void)
{
    uint8_t good=campaign_toll(R.route,R.round),power=campaign_danger();
    art(I_BELL+R.sleeper,10,powers[R.sleeper]);
#ifdef MINE_HOURS
    uint8_t loss[]={power>2u ? power-2u : 0u, power ? power-1u : 0u, power+2u};
    gold(11,"Trial "); num(11,R.round+1u); add(11,"/3  Resolve "); num(11,R.strength);
    add(11,"   "); num(11,R.clock); add(11," left");
    if (!hours_relic_parley(12)) row(12,rite(R.route)->ask[R.round]);
    order(13,ACT_ADVANCE,0,"Give 1 "); add(13,wares[good]); add(13,"  Held "); num(13,R.inventory[good]);
    order(14,ACT_ADVANCE,1,"Use 1 leverage  Held "); num(14,R.leverage);
    order(15,ACT_ADVANCE,2,"Defy");
    for (uint8_t i=0;i<3u;++i) {
        add(13u+i,"   Lose "); num(13u+i,loss[i]);
    }
    order(16,ACT_FLEE,0,"Withdraw   1 shift");
    if ((U.cursor==0u && !R.inventory[good]) || (U.cursor==1u && !R.leverage))
        footer(U.cursor ? "Need 1 leverage" : "Need the requested good");
    else if (U.cursor>=3u)
        footer(R.clock==1u ? "A Withdraw   Deadline expires" : "A Withdraw   Leave the rite");
    else {
        uint8_t spent=loss[U.cursor];
        if (spent>=R.strength) footer("A Commit   Resolve 0, you fall");
        else if (R.round<2u && R.clock==1u) footer("A Commit   Deadline expires");
        else {
            footer("A Commit   Resolve to "); num(17,R.strength-spent);
            add(17,R.round==2u ? "  No shift" : "  1 shift");
        }
    }
#else
    gold(11,"Trial "); num(11,R.round+1u); add(11,"    Resolve "); num(11,R.strength);
    add(11,"    T"); num(11,R.clock);
    row(12,rite(R.route)->ask[R.round]);
    order(13,ACT_ADVANCE,0,"Give 1 "); add(13,wares[good]); add(13,"   Held "); num(13,R.inventory[good]);
    add(13,"    -"); num(13,power>=2u ? power-2u : 0);
    order(14,ACT_ADVANCE,1,"Use 1 leverage   Held "); num(14,R.leverage); add(14,"    -"); num(14,power-1u);
    order(15,ACT_ADVANCE,2,"Defy    -"); num(15,power+2u);
    order(16,ACT_FLEE,0,"Withdraw    1 shift");
    footer("A Answer    At zero you fall");
#endif
}

static void verse(const char *const *lines)
{
    for (uint8_t i=0;i<4;++i) row(11u+i,lines[i]);
}

static void fall(void)
{
    static const char *const council[][4]={
        {"The Council adjourns at","the first stroke. By the","twelfth the whole town","fits inside the Bell."},
        {"A stag takes the vacant","chair. The Council votes","to make Saint Orra a wood.","The roots are in already."},
        {"The last vote is cast in","darkness. When the lamps","are lit the ballot box is","full of wings."}
    };
    static const char *const late[][4]={
        {"The bell for the next shift","sounds. It goes on sounding.","In the shaft a man waits","for the cage to stop."},
        {"The last train is just in","time to see the mountain","lift its head. The rails","go with it."},
        {"Snow fills the streets.","You keep one lamp burning","in the window of City Hall.","The snow comes in."}
    };
    static const char *const broken[][4]={
        {"On the last stroke the town","drops out of sight. Your","voice comes back up to","call the next shift."},
        {"The town is perfectly still.","The books balance at last.","At the bank a child asks","what the word sky meant."},
        {"For a week you can still","see the lamps of Saint Orra","through the silk. On the","eighth day it moves."}
    };
    if (!R.victory) verse(council[R.sleeper]);
    else if (!R.clock) verse(late[R.sleeper]);
    else verse(broken[R.sleeper]);
}

/* A kept oath settles the succession. Otherwise the first unpaid
 * obligation follows you home. A letter still on the train stays shut. */
static void aftermath(void)
{
    static const char *const invoice[]={
        "The vanquished god is gone.","Your ally sends an invoice","for the mountain. No date.","No sum."
    };
    static const char *const betrayed[][2][4]={
        {{"The hill is quiet. The Bell","you swore to crown has found","a smaller lodging. You hear","it when you close your teeth."},
         {"The Bell you crossed keeps","one right. It names the","price of bread. Each day","it rings one stroke more."}},
        {{"The hill sleeps. Every year","the Stag comes to claim","his throne. Each year you","set a chair out in the snow."},
         {"You take the promised throne.","The Stag takes every road","down the mountain. Your face","goes home on the coins."}},
        {{"The Queen forgives you.","Each winter she eats a neat","hole in your Sunday coat","just over the heart."},
         {"You sit in the Queen's chair.","She keeps a little silk","in reserve. Each night your","shroud grows by an inch."}}
    };
    static const char *const theft[][4]={
        {"You seal the hill. A clerk","at the bonded warehouse","is still paying back the","money you took."},
        {"Your face goes on the coins.","A guard from the bonded","warehouse picks you out","of a handful of change."}
    };
    static const char *const creditors[][2][4]={
        {{"You keep the mountain shut.","Lady Vale keeps the key","in a little box marked","Unpaid Interest."},
         {"At last you sit on Lady","Vale's side of the desk.","She takes your first coin","and bites the face."}},
        {{"The seal holds. Mr Bell","strikes out the debt. He","has two judges already.","Now he has a Warden."},
         {"Mr Bell pays his judges","in new gold. One holds your","face up to the light and","asks for smaller change."}},
        {{"The hill is still. In lieu","of payment the Marquis","chooses a ward. He takes","the one beneath the town."},
         {"The Marquis breaks your","first gold piece in two.","The face is yours. The town","on the reverse is his."}}
    };
    static const char *const orders[][4]={
        {"The hill is quiet. The works","have standing orders. Each","morning they send you a key.","Each night you bury it."},
        {"You put your face on every","coin. The press keeps to","its standing order. By dawn","the coins are blinking."}
    };
    uint8_t crown=R.ending==ASCENDED,owed=R.creditor && R.debt;
    if (R.ending==DEVOURED) { fall(); return; }
    if (R.ending==USURPED) { verse(owed ? invoice : rite(USURPED)->end); return; }
    if (R.pact) { verse(betrayed[R.patron][crown]); return; }
    if (R.strikes) { verse(theft[crown]); return; }
    if (owed) { verse(creditors[R.creditor-1u][crown]); return; }
    for (uint8_t i=0;i<STAFF;++i) {
        if (R.officer[i].dead!=DEAD) continue;
        if (crown) {
            row(11,"You put a second face on");
            row(12,"the coins. "); add(12,person(i+1u));
            row(13,"looks out from the side");
            row(14,"that used to say One.");
        } else {
            row(11,"The hill sleeps. At roll call");
            row(12,person(i+1u)); add(12," answers");
            row(13,"from below. You leave the");
            row(14,"name on the payroll.");
        }
        return;
    }
    for (uint8_t i=DISTRICT;i<TITLES;++i)
        if (R.site[i].autonomous) { verse(orders[crown]); return; }
    verse(rite(R.ending)->end);
}

static void ending(void)
{
    art(I_SEALED+R.ending-1u,10,titles[R.ending]);
    aftermath();
    option(15,PG_SCORE,0,"Read the last ledger");
    option(16,PG_RESTART,0,"Another undertaking");
    footer("THE END    Seed ");
    seed_text(17);
}

static void score(void)
{
#ifdef MINE_HOURS
    if (U.ref==1u) { hours_relic_ledger(); return; }
#endif
    headline(0,titles[R.ending]);
    gold(2,powers[R.sleeper]);
    if (R.pact) { row(3,"Oath    "); add(3,powers[R.patron]); }
    caption(5,"Shifts    ",R.turn);
    caption(6,"Titles    ",campaign_count(N_SITES));
    caption(7,"Officers alive    ",campaign_count(N_HIRES));
    caption(8,"Ore sold    ",R.extracted);
    caption(9,"Goods made    ",R.crafted);
    row(10,"House receipts    "); money(10,R.receipts);
    row(11,"Closing cash    "); money(11,R.cash);
    caption(12,"Resolve    ",R.strength);
    gold(13,R.victory ? "Lord Provost of Saint Orra" : "The Council kept its seat.");
#ifdef MINE_HOURS
    option(14,PG_SCORE,1,"Read the last testimony");
    option(15,PG_SHEET,SHEET_OWNER,"Owner's record");
#else
    option(15,OP_BACK,0,"Close the books");
#endif
    option(16,PG_RESTART,0,"Another undertaking");
    footer("A Choose     B Back");
}

void page_conclusion(void) MINE_BANKED
{
    switch (U.page) {
    case PG_CHAPEL: chapel(); break;
    case PG_OATH: oath(); break;
    case PG_PATHS:
#ifdef MINE_HOURS
        hours_ascent();
#else
        paths();
#endif
        break;
    case PG_MOUNT: mountain(); break;
    case PG_CLASH: clash(); break;
    case PG_END: ending(); break;
    case PG_SCORE: score(); break;
    case PG_RESTART:
        art(I_SHORE,5,"THE NEXT DEED");
        row(7,"A fresh survey changes the");
        row(8,"town, the price of ore and");
        row(9,"the thing under the hill.");
        gold(11,"Unsaved play will be lost.");
        option(13,OP_BACK,0,"Keep this ledger");
        option(14,PG_ORIGIN,0,"Ride to a new frontier");
        option(15,OP_NEW,1,"Replay seed   "); seed_text(15);
        if (campaign_slot()) option(16,PG_RESTORE,0,"Return to saved shift");
        footer("A Choose     B Cancel");
        break;
    case PG_WOKE:
        art(I_BELL+R.sleeper,10,powers[R.sleeper]);
        for (uint8_t i=0;i<3;++i) row(i+11u,omens[R.sleeper][i]);
        gold(14,R.victory ? "Lord Provost.   " : "Awake.    "); num(14,R.clock);
#ifdef MINE_HOURS
        add(14,R.clock==1u ? " shift left" : " shifts left");
#else
        add(14," shifts left");
#endif
        option(15,PG_PATHS,0,"Read the three paths");
        option(16,OP_HERE,0,"Return");
        footer("Select House    Start Save");
        break;
    }
}
