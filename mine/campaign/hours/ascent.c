#include "type.h"
#include "ascent.h"
#include "cases.h"
#include "clock.h"
#include "reach.h"
#include "relics.h"

void hours_last_provision(uint8_t y,uint8_t good,uint8_t spent) MINE_BANKED
{
    if (good>=GOODS || R.inventory[good]!=spent) return;
    switch (good) {
    case GLASS: gold(y,"Last Glass for Warden"); break;
    case COIL: gold(y,"Last Coil for Warden"); break;
    case TONIC: gold(y,R.pact ? "Last Tonic for the rite" : "Last Tonic for the pact"); break;
    case SEAL: gold(y,R.victory ? "Last Seal for the rites" : "Last Seal for Council"); break;
    }
}

static uint8_t workshop_claim(uint8_t good)
{
    uint8_t city=R.where==CITY && !R.travelling;
    for (uint8_t w=0;w<WARDS;++w) {
        const Holding *h=&R.site[DISTRICT+w];
        if (h->owned && h->autonomous && (city ? h->officer : h->known.officer) &&
            R.research>=campaign_need(GLASS+w) &&
            (campaign_supplies(GLASS+w,0)==good || campaign_supplies(GLASS+w,1)==good))
            return 1;
    }
    return 0;
}

static uint8_t rail_claim(uint8_t good)
{
    if (good!=TONIC && good!=COIL) return 0;
    uint8_t first=good==TONIC ? 11u : 17u;
    for (uint8_t n=first;n<first+3u;++n)
        if (reach_running(n) && reach_frequency(n)) return 1;
    return 0;
}

static void measure_stat(uint8_t y,uint8_t topic,const char *label,uint8_t value)
{
    option(y,PG_MANUAL,topic,"[i] ");
    add(y,label);
    num(y,value);
}

static void reserve(uint8_t y,uint8_t good,uint8_t need,uint8_t trial)
{
    option(y,PG_MANUAL,HI_GOOD_BASE+good,"[i] ");
    if (trial) { num(y,trial); add(y,". "); }
    add(y,wares[good]);
    if (need) { add(y," Need "); num(y,need); }
    add(y,"  Held "); num(y,R.inventory[good]);
}

static void provision(uint8_t y,uint8_t good,uint8_t need,uint8_t trial)
{
    reserve(y,good,need,trial);
    if (workshop_claim(good) || rail_claim(good)) {
        add(y," !");
        gold(14,"! Orders may use stock en route.");
    }
}

static void ore_choices(uint8_t y,uint8_t rival)
{
    for (uint8_t ore=0;ore<SPIRITS;++ore) {
        if (rival && R.crisis && ore==R.sleeper) continue;
        provision(y++,ore,0,0);
    }
}

static void provisions(uint8_t route,uint8_t pact)
{
    static const char *const titles[]={"SEAL THE MOUNTAIN","CROWN A RIVAL","OPEN THE GATE"};
    static const char *const outcomes[]={"Keep the mountain sealed.","Crown your ally.",
        "Take the vacant seat."};
    headline(1,titles[route-SEALED]);
    row(2,outcomes[route-SEALED]);
    if (R.pact && route!=USURPED) gold(3,"This breaks your Chapel oath.");
    if (route==USURPED) {
        provision(5,TONIC,1u+pact,R.crisis && !pact);
        if (pact) row(6,"One for oath, one for trial.");
        else row(6,"Oath sworn. One for trial.");
        if (pact) {
            row(7,"Reserve 1 of your ally's ore.");
            ore_choices(8,1);
            provision(11,SEAL,1,R.crisis ? 3u : 0u);
        } else {
            provision(8,R.patron,1,R.crisis ? 2u : 0u);
            provision(9,SEAL,1,R.crisis ? 3u : 0u);
        }
    } else if (R.crisis) {
        uint8_t first=campaign_toll(route,0),second=campaign_toll(route,1);
        if (first==second) {
            provision(5,first,2,0);
            row(6,"One for each opening trial.");
        } else {
            provision(5,first,1,1);
            provision(6,second,1,2);
        }
        provision(7,campaign_toll(route,2),1,3);
    } else if (route==SEALED) {
        provision(5,GLASS,1,0);
        provision(6,COIL,1,0);
        provision(7,SEAL,1,0);
    } else {
        row(4,"One of these ores plus one Ichor.");
        ore_choices(5,0);
        provision(8,SEAL,1,0);
        row(9,"Keep two Ichor if it serves twice.");
    }
    if (!R.crisis) hint(12,"The order is revealed at waking.");
    if (!R.victory) hint(13,"The Council checks the same Seal.");
    if (!U.line[14][0]) row(14,"Tribute cuts two points of harm.");
    option(15,PG_BAG,0,"Check the provisions ledger");
    option(16,PG_MANUAL,HI_LEVERAGE,"[i] Leverage for tribute");
}

/* Use the same journey quote as the atlas. Trips spend whole shifts and
 * keep the signature quarter. Only the next physical stop links to a ride. */
static uint8_t leg(uint8_t y,uint8_t from,uint8_t stop,uint8_t next,const char *label)
{
    uint8_t to=R.posts[stop];
    uint8_t shifts=campaign_turns(from,to);
    if (next && from!=to) option(y,PG_RIDE,to,label);
    else if (next && stop==CITY) option(y,PG_COUNCIL,0,label);
    else if (next && stop==CHAPEL) option(y,PG_CHAPEL,0,label);
    else if (next) option(y,PG_MOUNT,0,label);
    else row(y,label);
    if (shifts) { num(y,shifts); add(y,shifts==1u ? " shift" : " shifts"); }
    else add(y,"here");
    return shifts;
}

static void signature(uint8_t y,const char *label,uint8_t quarters)
{
    measure_stat(y,HI_TIME,label,quarters);
    add(y,"/4 shift");
}

static void route_time(uint8_t route,uint8_t pact)
{
    uint8_t from=R.home,travel=0;
    uint8_t election=0,oath=0;
    if (!R.victory) election=hours_time(ACT_STAND,0);
    if (pact) oath=hours_time(ACT_PACT,0);
    uint8_t signed_quarters=HRS.quarter+election+oath;
    uint8_t sign_bells=signed_quarters/HOURS_QUARTERS_PER_SHIFT;
    headline(1,"ROAD TO MOUNT ORRA");
    if (R.crisis) measure_stat(2,HI_CRISIS,"Crisis shifts left ",R.clock);
    else option(2,PG_MANUAL,HI_CRISIS,"[i] Crisis clock dormant");
    if (election) hint(3,"Via the Council first.");

    if (election) {
        travel+=leg(4,from,CITY,1,"Council   ");
        from=R.posts[CITY];
        signature(5,"Election signature ",election);
    }
    if (pact) {
        travel+=leg(6,from,CHAPEL,!election,"Ash Chapel   ");
        from=R.posts[CHAPEL];
        signature(7,"Pact signature ",oath);
    }
    travel+=leg(8,from,PEAK,!election && !pact,"Mount Orra   ");
    option(9,PG_MANUAL,HI_CRISIS,"[i] First two trials use 2 shifts");
    hint(10,"Finish the third before a bell.");
    measure_stat(11,HI_TIME,"Used ",HRS.quarter);
    add(11,"/4  Signing bells "); num(11,sign_bells);
    measure_stat(12,HI_ROUTE,"Bells before last trial ",travel+sign_bells+2u);
    if (route==USURPED) reserve(13,TONIC,1u+pact,0);
    if (R.ending) gold(14,"The crisis has ended.");
    else if (!R.crisis) {
        caption(14,"Waking gives ",SHIFT_RESERVE); add(14," shifts.");
    }
    else gold(14,R.clock>travel+sign_bells+2u ? "The clock fits this route." : "The clock is too short.");
    if (election) {
        if (R.where!=CITY) hint(15,"Assumes election on arrival.");
        else if (campaign_count(N_PITS)<2u || campaign_count(N_VOTES)<3u ||
            !R.inventory[SEAL] || !campaign_enough(campaign_surety())) gold(15,"Election terms still unmet.");
    }
    hint(16,"Today's routes. No errands.");
}

static void case_link(uint8_t y,uint8_t id)
{
    char name[CASE_TEXT_BYTES];
    hours_case_text(id,CASE_TITLE,0,0,name);
    option(y,PG_CASE,id,name);
}

static void relic(uint8_t y,uint8_t id,uint8_t bonus,const char *unit)
{
    char name[CASE_TEXT_BYTES];
    hours_case_relic_name(id,name);
    option(y,PG_MANUAL,HI_RELIC_BASE+id,"[i] ");
    add(y,name);
    if (bonus) { add(y," +"); num(y,bonus); add(y,unit); }
    else if (hours_relic_used(id)) add(y," spent");
    else add(y," unearned");
}

static void resolve(uint8_t route)
{
    static const uint8_t relics[]={HR_NAME_CLAPPER,HR_PASSING_RING,HR_PEARL_LOCKET};
    uint8_t votes=campaign_count(N_KNOWN_VOTES),binding=hours_level(HX_BINDING);
    uint8_t bonus=hours_relic_resolve(route),id=relics[route-SEALED];
    uint8_t regent=R.regent && !R.officer[R.regent-1u].dead;
    headline(1,"RESOLVE AND RELICS");
    measure_stat(2,HI_CRISIS,"Starting resolve now ",4u+votes+binding+bonus+regent);
    measure_stat(3,HI_VOTES,"Filed votes ",votes);
    option(4,PG_MANUAL,HI_POST,regent ? "[i] Living regent +1 resolve" : "[i] No regent bonus");
    measure_stat(5,HI_TECH_BASE+HX_BINDING,"Binding adds ",binding);
    add(5," resolve");
    measure_stat(6,HI_TECH_BASE+HX_WARDING,"Warding rank ",hours_level(HX_WARDING));
    add(6," cuts harm");
    measure_stat(7,HI_LEVERAGE,"Leverage held ",R.leverage);
    hint(8,"Each leverage spares one harm.");
    hint(9,"Defiance takes two more resolve.");
    gold(10,"Rite relic adds to resolve");
    relic(11,id,bonus,"");
    case_link(12,id);
    relic(13,HR_STILL_CLOCK,hours_relic(HR_STILL_CLOCK) && !hours_relic_used(HR_STILL_CLOCK) ? 6u : 0u," shifts");
    case_link(14,HR_STILL_CLOCK);
    uint8_t price=R.where==CHAPEL ? trial_ward_price() : trial_next_ward_price();
    option(15,PG_MANUAL,HI_TECH_BASE+HX_CHEMISTRY,"[i] ");
    num(15,price); add(15," "); add(15,wares[TONIC]);
    add(15," for "); num(15,5u+hours_level(HX_CHEMISTRY)); add(15," shifts");
    hint(16,"At Ash Chapel, T28 or less.");
}

void hours_ascent(void) MINE_BANKED
{
    uint8_t route=U.tab+SEALED;
    uint8_t pact=route==USURPED && !R.pact;
    if (!U.leaf) provisions(route,pact);
    else if (U.leaf==1u) route_time(route,pact);
    else resolve(route);
}
