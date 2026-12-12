#include "type.h"
#include "primer.h"
#include "socket.h"

static void town(void)
{
    static const char *const signs[]={
        "Trade, commissions & prices", "Election & city influence", "Study coils & seals",
        "Money, patrons & notes", "Credit, influence & theft"
    };
    uint8_t w=campaign_street(U.city);
    art(I_CITY,14,ward_name(w));
    if (w<WARDS) {
        uint8_t id=w+DISTRICT;
        row(15,wares[GLASS+w]);
        if (R.site[id].owned) {
            add(15,"   "); add(15,faults[R.site[id].fault]);
            add(15,"   Support "); num(15,R.votes[w]);
        } else {
            add(15,"   "); add(15,families[R.dynasty[w]]);
            add(15,"   "); money(15,campaign_price(id));
        }
    } else row(15,signs[w-WARDS]);
    status_line(16);
    footer("A Enter   B Region   Sel House");
}

static void ward(void)
{
    uint8_t w=U.ref,id=DISTRICT+w,good=GLASS+w;
    const Holding *h=&R.site[id];
    art(w==1 ? I_LAB : w==3 ? I_CROWN : I_MILL,5,wards[w]);
    status_line(6);
    row(7,"Rival   "); add(7,families[R.dynasty[w]]);
    if (h->owned) { add(7,"   Support   "); num(7,R.votes[w]); }
    gold(8,h->owned ? faults[h->fault] : "Guest fee   $4");
    if (h->owned) { add(8,"    "); add(8,person(h->officer)); }
    option(9,PG_MILL,w,"Refine   "); add(9,wares[good]); add(9,"   Held "); num(9,R.inventory[good]);
    if (h->owned) {
        if (R.votes[w]<5) {
            order(10,ACT_CANVASS,w,"Canvass   +1    "); money(10,10u+R.votes[w]*2u);
            order(11,ACT_MERCY,w,"Call in a debt   +"); num(11,R.votes[w]==4 ? 1 : 2);
            add(11,"   Leverage "); num(11,R.leverage);
        } else hint(10,"Full support");
        option(12,PG_NOTEBOOK,w,"Lend to "); add(12,families[R.dynasty[w]]);
        option(13,PG_UPKEEP,id,"Service & patrols");
        option(14,PG_POST,id,"Appoint a steward");
        option(15,PG_COUNCIL,0,"Go to Council");
    } else {
        review(10,ACT_BUY,id,"Take the lease    "); money(10,campaign_price(id));
        hint(11,"Buy to win their support.");
        option(12,PG_NOTEBOOK,w,"Lend to "); add(12,families[R.dynasty[w]]);
        option(14,PG_FINANCE,0,"Seek financing");
    }
    option(16,OP_TOWN,0,"Town map");
}

static void mill(void)
{
    uint8_t w=U.ref,good=w+GLASS;
    const Holding *h=&R.site[w+DISTRICT];
    uint8_t plates=(R.press>>(w*2u))&3u;
    art(I_SOCKET,10,wards[w]);
    if (U.leaf) {
        status_line(11);
        if (h->owned) {
            row(12,"Steward   "); add(12,person(h->officer));
            order(13,ACT_AUTOMATE,w,h->autonomous ? "Stop standing order" :
                socket_quiet(w) ? "Order each shift    Free" : "Order each shift    $1");
            option(14,PG_POST,w+DISTRICT,"Appoint steward");
        } else {
            gold(12,"A guest pays $4 per batch.");
            option(13,PG_WARD,w,"View lease terms");
            option(14,PG_PRIMER,PR_ORDER,"How orders work");
        }
        option(15,PG_RECIPES,good,"Recipe map");
        option(16,PG_SHIFT,0,"Run the works");
        return;
    }
    for (uint8_t i=0;i<2;++i) {
        uint8_t a=campaign_supplies(good,i);
        row(11u+i,"Use 1 "); add(11u+i,wares[a]); add(11u+i,"    Held   "); num(11u+i,R.inventory[a]);
    }
    uint8_t yield=socket_output(w);
    gold(13,U.mark ? "Made " : "Yield "); num(13,U.mark ? U.mark : yield);
    add(13," "); add(13,wares[good]); add(13,"   Held "); num(13,R.inventory[good]);
    if (U.mark && R.act_value) { add(13,"   +"); money(13,R.act_value); }
    if (R.research<campaign_need(good)) {
        option(14,PG_LAB,0,"Need College    Rank "); num(14,campaign_need(good));
    } else if (h->fault) option(14,PG_UPKEEP,w+DISTRICT,"Restore service");
    else {
        order(14,ACT_MAKE,w,yield==2u ? "Make 2" : "Make one");
        if (!h->owned) add(14,"   $4");
        add(14,"    House "); money(14,R.cash);
    }
    option(15,PG_SOCKET,w,"Machine sockets    ");
    num(15,(plates&1u)+(plates>>1)); add(15,"/2");
    option(16,PG_MARKET,0,"Buy inputs");
}

static void council(void)
{
    art(I_CROWN,5,"THE COUNCIL");
    status_line(6);
    caption(7,"Mines ",campaign_count(N_PITS)); add(7,"/2  Votes "); num(7,campaign_count(N_VOTES));
    add(7,"/3  Seal "); num(7,R.inventory[SEAL]);
    row(8,"Regent   "); add(8,person(R.regent));
    if (R.victory) option(9,OP_ATLAS,PEAK,"Ascend Mount Orra");
    else review(9,ACT_STAND,0,"Stand for Lord Provost");
    option(10,PG_VOTES,0,"Ward support");
    option(11,PG_POST,CITY_COUNCIL,"Appoint city regent");
    option(12,PG_LOANS,0,"Debts & advances");
    option(13,PG_LAB,0,"Go to College");
    option(14,PG_PATHS,0,"Plan the ascent");
    option(15,PG_FINANCE,0,"Seek financing");
    option(16,OP_TOWN,0,"Town map");
}

static void votes(void)
{
    headline(0,"THE FOUR VOTES");
    row(1,"Lease a ward and hold it at");
    row(2,"3 support to win a vote.");
    row(3,"A raid suspends that vote.");
    for (uint8_t i=0;i<WARDS;++i) {
        uint8_t y=5u+2u*i;
        option(y,PG_WARD,i,wards[i]); add(y,"   ");
        if (R.site[DISTRICT+i].owned) {
            num(y,R.votes[i]); add(y,"/5   "); add(y,faults[R.site[DISTRICT+i].fault]);
        } else add(y,families[R.dynasty[i]]);
        gold(y+1u,"   ");
        if (R.maturity[i]) {
            add(y+1u,"Advance due in   "); num(y+1u,R.maturity[i]);
        } else add(y+1u,person(R.site[DISTRICT+i].officer));
    }
    option(14,PG_PRIMER,PR_LEVERAGE,"Leverage   "); num(14,R.leverage); add(14,"     Heat   "); num(14,R.heat);
    option(15,PG_LETTERS,0,"Read dispatches");
    option(16,OP_TOWN,0,"Town map");
}

static void laboratory(void)
{
    uint8_t cost=R.research ? 35 : 20;
    if (R.markets>R.research) cost-=6;
    if (R.insight) cost-=4;
    art(I_LAB,5,"ORRA COLLEGE");
    status_line(6);
    caption(7,"Private rank   ",R.research); add(7,"/2    Public   "); num(7,R.markets);
    caption(8,"Survey notes   ",R.insight);
    row(9,"A study takes one shift.");
    if (R.research<2) {
        order(10,ACT_STUDY,0,R.research ? "Study Seals    " : "Study Coils    ");
        money(10,cost);
        if (R.insight) hint(11,"Includes $4 survey saving.");
    } else gold(10,"All recipes unlocked.");
    option(12,PG_RECIPES,GLASS,"Recipe map & workshops");
    option(13,PG_MARKET,0,"Visit Exchange");
    option(14,PG_SHIFT,0,"Run the works");
    option(15,PG_COUNCIL,0,"Go to Council");
    option(16,OP_TOWN,0,"Town map");
}

static void recipes(void)
{
    uint8_t g=U.ref;
    /* The display lights exactly these materials on the same copper pipes.
     * Show quantities here so neither colour nor memorisation is needed. */
    art(I_PIPES,10,wares[g]);
    caption(11,"Held   ",R.inventory[g]); add(11,"    Study "); num(11,R.research); add(11,"/2");
    if (g<RAW) {
        static const char *const uses[]={"Glass and Coil","Glass and Tonic","Tonic"};
        row(12,"Makes    "); add(12,uses[g]);
        row(13,"Source    ");
        for (uint8_t i=0;i<PITS;++i) if (R.mineral[i]==g) add(13,site(i));
        row(14,"Exchange    "); money(14,R.price[g]);
        add(14,"    Stock "); num(14,R.supply[g]);
        gold(16,"A   Read about "); add(16,wares[g]);
    } else {
        for (uint8_t i=0;i<2u;++i) {
            uint8_t a=campaign_supplies(g,i),y=12u+i;
            row(y,"Use 1 "); add(y,wares[a]); add(y,"    Held   "); num(y,R.inventory[a]);
        }
        uint8_t w=g-GLASS;
        if (R.research<campaign_need(g)) {
            gold(14,"Locked    College rank "); num(14,campaign_need(g));
        } else if (R.site[DISTRICT+w].fault && R.where==CITY) gold(14,"Workshop closed");
        else if (R.site[DISTRICT+w].owned) {
            caption(14,"Yield   ",socket_output(w)); add(14,"    No guest fee");
        } else row(14,"Guest fee   $4 per batch");
        gold(16,R.where==CITY ? "A   Open " : "A   Read about ");
        add(16,R.where==CITY ? wards[w] : wares[g]);
    }
    footer("D-pad   Follow pipes   B Back");
}

static void market(void)
{
    art(I_EXCHANGE,5,"THE EXCHANGE");
    status_line(6);
    for (uint8_t i=0;i<GOODS;++i) {
        uint8_t y=7u+i;
        option(y,PG_GOOD,i,wares[i]);
        add(y,"    ");
        if (R.supply[i]) money(y,R.price[i]); else add(y,"Sold");
        add(y,"    Held "); num(y,R.inventory[i]);
    }
    option(14,PG_DEMAND,0,"Commission    "); add(14,wares[GLASS+R.deal]);
    option(15,PG_SHIFT,0,"Run the works");
    option(16,OP_TOWN,0,"Town map");
}

static void goods(void)
{
    uint8_t i=U.ref;
    art(I_DOCK,5,wares[i]);
    status_line(6);
    static const char *const use[]={
        "Burn with Salt for Glass.","Crystals for Glass or Tonic.",
        "Pit blood for making Tonic.","Add Cinder for a Coil.",
        "Use for Seals or the Chapel.","Add Tonic to bind a Seal.",
        "Needed to stand at Council."
    };
    hint(7,use[i]);
    caption(8,"For sale   ",R.supply[i]); add(8,"    Held   "); num(8,R.inventory[i]);
    order(10,ACT_BUY_GOOD,i,"Buy one    "); money(10,R.price[i]);
    order(11,ACT_SELL_GOOD,i,"Sell one    "); money(11,campaign_offer(i));
    if (i>=RAW) { option(12,PG_MILL,i-GLASS,"Refine in "); add(12,wards[i-GLASS]); }
    order(13,ACT_WORK,0,"Work the quay   +$9");
    option(14,PG_RECIPES,i,"Recipe map");
    option(15,PG_PRIMER,PR_CINDER+i,"About "); add(15,wares[i]);
    if (R.turn>=6u && i==R.shock) gold(16,"Shortage. Prices high.");
    else if (R.industry==i) gold(16,"A local speciality.");
}

void page_borough(void) MINE_BANKED
{
    switch (U.page) {
    case PG_TOWN: town(); break;
    case PG_WARD: ward(); break;
    case PG_MILL: mill(); break;
    case PG_COUNCIL: council(); break;
    case PG_VOTES: votes(); break;
    case PG_LAB: laboratory(); break;
    case PG_RECIPES: recipes(); break;
    case PG_MARKET: market(); break;
    case PG_GOOD: goods(); break;
    }
}
