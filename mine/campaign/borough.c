#include "type.h"
#include "primer.h"
#include "socket.h"
#include "streets.h"
#ifdef MINE_HOURS
#include "hours/clock.h"
#include "hours/market.h"
#include "hours/standing.h"
#endif

static void ward(void)
{
    uint8_t w=U.ref,id=DISTRICT+w,good=GLASS+w;
    const Holding *h=&R.site[id];
    art(w==1 ? I_LAB : w==3 ? I_CROWN : I_MILL,5,wards[w]);
    status_line(6);
    row(7,"Rival   "); add(7,families[R.dynasty[w]]);
    if (h->owned) { add(7,"   Support   "); num(7,R.votes[w]); }
    if (!h->owned) gold(8,"Guest fee   $4");
    else if (U.mark==1u) gold(8,"Rival erased the gain");
    else if (U.mark==2u) gold(8,"Patron took your support");
    else if (U.mark==3u) gold(8,"No gain this shift");
    else {
        gold(8,h->fault || R.votes[w] ? faults[h->fault] : "Rents halted");
        add(8,"    "); add(8,person(h->officer));
    }
#ifdef MINE_HOURS
    option(9,PG_MILL,w,"Make ");
#else
    option(9,PG_MILL,w,"Refine   ");
#endif
    add(9,wares[good]); add(9,"   Held "); num(9,R.inventory[good]);
    if (h->owned) {
        if (R.votes[w]<5) {
            if (h->fault) option(10,PG_UPKEEP,id,"Repair before canvassing");
            else {
                timed_order(10,ACT_CANVASS,w,"Canvass +1 "); money(10,campaign_canvass_price(w));
                add(10,"  1 shift");
                if (street_privilege(ST_COUNCIL)) add(10," Save $4");
            }
            timed_order(11,ACT_MERCY,w,"Spend 1 leverage  +"); num(11,R.votes[w]==4 ? 1 : 2);
            add(11,"   Held "); num(11,R.leverage);
        } else hint(10,"Full support");
        option(12,PG_NOTEBOOK,w,"Lend to "); add(12,families[R.dynasty[w]]);
        option(13,PG_UPKEEP,id,"Service & patrols");
        option(14,PG_POST,id,"Appoint a steward");
        option(15,PG_PRECINCT,w,"Neighbourhood    ");
        num(15,R.city_data[w]); add(15,R.city_data[w]==1u ? " lot" : " lots");
    } else {
        review(10,ACT_BUY,id,"Take the lease    "); money(10,campaign_price(id));
        hint(11,"Buy to win their support.");
        option(12,PG_NOTEBOOK,w,"Lend to "); add(12,families[R.dynasty[w]]);
        option(14,PG_FINANCE,0,"Seek financing");
        option(15,PG_PRECINCT,w,"See the neighbourhood");
    }
    option(16,OP_TOWN,0,"Town map");
}

static void mill(void)
{
    uint8_t w=U.ref,good=w+GLASS;
    const Holding *h=&R.site[w+DISTRICT];
    uint8_t plates=(R.press>>(w*2u))&3u;
    art(I_SOCKET,10,wards[w]);
#ifdef MINE_HOURS
    if (R.where!=CITY || R.travelling) {
        hint(12,"Make goods in Saint Orra.");
        option(14,OP_TOWN,0,"Review ride to Saint Orra");
        option(15,PG_RECIPES,good,"Read the recipe map");
        return;
    }
#endif
    if (U.leaf) {
        status_line(11);
        if (h->owned) {
            row(12,"Steward   "); add(12,person(h->officer));
            timed_order(13,ACT_AUTOMATE,w,h->autonomous ? "Stop standing order" :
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
#ifdef MINE_HOURS
    if (R.inventory[good]==98u) yield=1;
#endif
    gold(13,U.mark ? "Made " : "Yield "); num(13,U.mark ? U.mark : yield);
    add(13," "); add(13,wares[good]); add(13,"   Held "); num(13,R.inventory[good]);
    if (U.mark && R.act_value) { add(13,"   +"); money(13,R.act_value); }
    if (R.research<campaign_need(good)) {
#ifdef MINE_HOURS
        option(14,PG_TECHNIQUE,good==SEAL ? HX_BINDING : HX_METALLURGY,
            good==SEAL ? "Binding I required" : "Metallurgy I required");
#else
        option(14,PG_LAB,0,"Need College    Rank "); num(14,campaign_need(good));
#endif
    } else if (h->fault) option(14,PG_UPKEEP,w+DISTRICT,"Restore service");
    else {
#ifdef MINE_HOURS
        timed_order(14,ACT_MAKE,w,U.mark ? "Make another batch" : yield==2u ? "Make 2" : "Make one");
        if (U.mark) { add(14,"   Yield "); num(14,yield); }
#else
        timed_order(14,ACT_MAKE,w,yield==2u ? "Make 2" : "Make one");
#endif
        if (!h->owned) add(14,"   $4");
#ifdef MINE_HOURS
        if (!U.mark)
#endif
        { add(14,"    House "); money(14,R.cash); }
    }
    option(15,PG_SOCKET,w,"Machine sockets    ");
    num(15,(plates&1u)+(plates>>1)); add(15,"/2");
    option(16,PG_MARKET,0,"Buy inputs");
}

static void council(void)
{
#ifdef MINE_HOURS
    uint8_t city=R.where==CITY && !R.travelling;
    art(I_CROWN,5,0);
    headline(6,"THE COUNCIL");
    if (U.tab) {
        option(8,PG_MANUAL,HI_POST,"[i] City regent "); add(8,person(R.regent));
        option(9,PG_POST,CITY_COUNCIL,"Appoint city regent");
        option(10,PG_LOANS,0,"Debts & advances");
        option(11,PG_LAB,0,"Go to College");
        option(12,PG_PATHS,0,"Plan the ascent");
        option(13,PG_FINANCE,0,"Seek financing");
        option(14,PG_TITLES,0,"Read mine titles");
        option(16,OP_TOWN,0,"Town map");
        return;
    }

    uint8_t time=hours_time(ACT_STAND,0);
    uint8_t shift_ends=HRS.quarter+time>=HOURS_QUARTERS_PER_SHIFT;
    uint8_t tally=campaign_count(city ? N_VOTES : N_KNOWN_VOTES);
    if (R.victory) {
        gold(7,"You are Lord Provost.");
        option(8,OP_ATLAS,PEAK,"Show Mount Orra on map");
        option(9,PG_VOTES,0,city ? "Ward votes " : "Filed ward votes ");
        num(9,tally); add(9,"/3");
    } else {
        uint8_t bond=campaign_surety();
        option(7,PG_VOTES,0,city ? "Ward votes " : "Filed ward votes ");
        num(7,tally); add(7,"/3");
        if (tally<3u) { add(7,"  Need "); num(7,3u-tally); add(7," more"); }
        option(8,PG_MANUAL,HI_TITLES,"[i] Mine leases "); num(8,campaign_count(N_PITS));
        add(8,"  Need 2");
        if (city) review(9,ACT_STAND,0,"Review election");
        else option(9,OP_TOWN,0,"Review ride to Saint Orra");
        option(10,PG_MANUAL,(uint8_t)(HI_GOOD_BASE+SEAL),"[i] " WARE_SEAL " held ");
        num(10,R.inventory[SEAL]); add(10,"  Need 1");
        option(11,PG_MANUAL,HI_SURETY,"[i] Surety by post "); money(11,bond);
        option(12,PG_MANUAL,HI_CASH,"[i] House cash "); money(12,R.cash);
        if (R.cash<bond) add(12,"  Short");
        option(13,PG_MANUAL,HI_TIME,"[i] Time to sign ");
        num(13,time); add(13,"/4");
        add(13,shift_ends && !(R.crisis && R.clock==1u) ? "  Ends shift" : " shift");
    }
    if (!R.ending) {
        if (!R.crisis) option(14,PG_MANUAL,HI_CRISIS,"[i] Signing wakes the Sleeper");
        else if (R.clock==1u && shift_ends && !R.victory)
            option(14,PG_MANUAL,HI_CRISIS,"[i] Signing ends last shift");
        else {
            option(14,PG_MANUAL,HI_CRISIS,"[i] Crisis  "); num(14,R.clock);
            add(14,R.clock==1u ? " shift left" : " shifts left");
        }
    }
    option(16,PG_GOAL,0,"Campaign objective");
#else
    art(I_CROWN,5,"THE COUNCIL");
    status_line(6);
    caption(7,"Mines ",campaign_count(N_PITS)); add(7,"/2  Votes "); num(7,campaign_count(N_VOTES));
    add(7,"/3  " WARE_SEAL " "); num(7,R.inventory[SEAL]);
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
#endif
}

static void votes(void)
{
#ifdef MINE_HOURS
    uint8_t city=R.where==CITY && !R.travelling;
    headline(1,"THE FOUR VOTES");
    if (U.tab==2u) {
        gold(2,"Family notes");
        for (uint8_t i=0;i<WARDS;++i) {
            uint8_t y=4u+2u*i;
            if (city) option(y,PG_NOTEBOOK,i,wards[i]);
            else row(y,wards[i]);
            add(y,"  "); add(y,families[R.dynasty[i]]);
            option(y+1u,PG_MANUAL,HI_LOANS,R.maturity[i] ? "[i] Due " : "[i] No advance due");
            if (R.maturity[i]) {
                money(y+1u,R.claim[i]); add(y+1u," in "); num(y+1u,R.maturity[i]);
                add(y+1u,R.maturity[i]==1u ? " shift" : " shifts");
            }
        }
        option(15,PG_LETTERS,0,"Read dispatches");
        option(16,OP_TOWN,0,"Town map");
    } else if (U.tab) {
        gold(2,city ? "Guard and stewards" : "Last filed stewards");
        for (uint8_t i=0;i<WARDS;++i) {
            uint8_t y=3u+3u*i;
            const Holding *h=&R.site[DISTRICT+i];
            row(y,wards[i]);
            if (!h->owned) option(y+1u,PG_MANUAL,HI_LEASE,"[i] Lease available");
            else {
                if (city) {
                    /* Equal scores are common. The button opens a family,
                     * so name both its ward and its member House. */
                    option(y,PG_FACTION,i,wards[i]);
                    add(y,"   House "); add(y,families[R.dynasty[i]]);
                    row(y+1u,"Vote guard "); num(y+1u,hours_ward_guard(i));
                    add(y+1u,"  Union +"); num(y+1u,hours_standing(HF_UNION)>=HF_ALLIED_AT);
                    if (R.city_data[i]) { add(y+1u,"  Front +"); num(y+1u,street_guard(i)); }
                } else option(y+1u,PG_MANUAL,HI_VOTE_GUARD,"[i] Check guard in town");
                option(y+2u,PG_MANUAL,HI_POST,"[i] Steward ");
                add(y+2u,person(city ? h->officer : h->known.officer));
            }
        }
        option(15,PG_MANUAL,HI_LEVERAGE,"[i] Leverage "); num(15,R.leverage);
        option(16,PG_MANUAL,HI_HEAT,"[i] Heat "); num(16,R.heat);
    } else {
        uint8_t tally=campaign_count(city ? N_VOTES : N_KNOWN_VOTES);
        caption(2,city ? "Ward votes " : "Filed votes ",tally);
        add(2,"/3");
        if (tally<3u) { add(2,"  Need "); num(2,3u-tally); }
        for (uint8_t i=0;i<WARDS;++i) {
            uint8_t y=4u+3u*i;
            uint8_t w=U.ref && U.ref<=WARDS ? (i+U.ref-1u)%WARDS : i;
            const Holding *h=&R.site[DISTRICT+w];
            option(y,PG_SHEET,SHEET_WARD+w,wards[w]); add(y," sheet");
            if (h->owned) {
                uint8_t support=city ? R.votes[w] : h->known.sway;
                uint8_t fault=city ? h->fault : h->known.fault;
                option(y+1u,PG_MANUAL,HI_SUPPORT,"[i] Support "); num(y+1u,support);
                add(y+1u,"/5  ");
                add(y+1u,fault ? faults[fault] : support>=3u ? "Vote held" : "Open needs 3");
            } else option(y+1u,PG_MANUAL,HI_LEASE,"[i] Lease available");
            if (city) {
                option(y+2u,PG_WARD,w,h->owned ? "Manage " : "Lease terms   ");
                add(y+2u,wards[w]);
            }
        }
        if (!city) option(16,OP_TOWN,0,"Review ride to Saint Orra");
    }
#else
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
        } else {
            add(y+1u,person(R.site[DISTRICT+i].officer));
            if (R.city_data[i]) {
                add(y+1u,"    Guard +"); num(y+1u,street_guard(i));
            }
        }
    }
    option(14,PG_PRIMER,PR_LEVERAGE,"Leverage   "); num(14,R.leverage); add(14,"     Heat   "); num(14,R.heat);
    option(15,PG_LETTERS,0,"Read dispatches");
    option(16,OP_TOWN,0,"Town map");
#endif
}

static void laboratory(void)
{
#ifdef MINE_HOURS
    art(I_LAB,5,"ORRA COLLEGE");
    status_line(6);
    option(7,PG_SCIENCE,0,"House Patent Book");
    option(8,PG_MANUAL,HI_RESEARCH,"[i] How research works");
    gold(9,"Workshop licences");
    option(10,PG_TECHNIQUE,HX_METALLURGY,"Coil    Metallurgy I");
    add(10,R.research ? "   Held" : "   Needed");
    option(11,PG_TECHNIQUE,HX_BINDING,"Seal    Binding I");
    add(11,R.research==2u ? "   Held" : "   Needed");
#else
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
#endif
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
    caption(11,"Held   ",R.inventory[g]);
#ifdef MINE_HOURS
    add(11,"    Licences "); num(11,R.research); add(11,"/2");
#else
    add(11,"    Study "); num(11,R.research); add(11,"/2");
#endif
    if (g<RAW) {
        static const char *const uses[]={WARE_GLASS " and " WARE_COIL,WARE_GLASS " and " WARE_TONIC,WARE_TONIC};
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
#ifdef MINE_HOURS
            gold(14,g==SEAL ? "Needs Binding I" : "Needs Metallurgy I");
#else
            gold(14,"Locked    College rank "); num(14,campaign_need(g));
#endif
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
#ifdef MINE_HOURS
        if (R.supply[i]) { add(y,"Ask "); money(y,hours_market_ask(i)); }
        else add(y,"Sold out");
#else
        if (R.supply[i]) money(y,R.price[i]); else add(y,"Sold");
#endif
        add(y,"    Held "); num(y,R.inventory[i]);
    }
    option(14,PG_DEMAND,0,"Commission    "); add(14,wares[GLASS+R.deal]);
#ifdef MINE_HOURS
    option(15,PG_HOURS_MARKET,R.industry,"Prices and forecast");
#else
    option(15,PG_SHIFT,0,"Run the works");
#endif
    option(16,PG_ADDRESSES,0,"Street directory");
}

void page_borough(void) MINE_BANKED
{
    switch (U.page) {
    case PG_TOWN: page_blocks(); break;
    case PG_WARD: ward(); break;
    case PG_MILL: mill(); break;
    case PG_COUNCIL: council(); break;
    case PG_VOTES: votes(); break;
    case PG_LAB: laboratory(); break;
    case PG_RECIPES: recipes(); break;
    case PG_MARKET: market(); break;
    }
}
