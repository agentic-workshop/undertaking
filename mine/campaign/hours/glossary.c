#include "type.h"
#include "glossary_print.h"
#include "talents.h"
#include "relics.h"
#include "leaders.h"
#include "security.h"

static const CodexArticle civic[]={
    {"Owner",
     "You hold the House deed.\n"
     "The purse pays for book orders.\n"
     "Each pit keeps a separate till.\n\n"
     "Open the Cabinet to see deeds,\n"
     "offices and company accounts."},
    {"House cash",
     "Coin at the House, in dollars.\n"
     "It buys deeds, goods and patents.\n"
     "Pending mail pays on delivery.\n\n"
     "If short, sell stock in town\n"
     "or draw coin from a sound pit.\n"
     "Check interest and wages first."},
    {"Time",
     "Four quarters make one shift.\n"
     "Signed orders may cost quarters.\n"
     "A pay period can close on signing.\n"
     "Travel has its own shift cost.\n\n"
     "Reading and backing out are free.\n"
     "At the mine, work runs on ticks.\n"
     "Start pauses the field clock."},
    {"Quarter clock",
     "Quarters elapsed, from 0 to 3.\n"
     "The fourth closes the shift and\n"
     "starts the next at quarter 0.\n\n"
     "Read the quote before signing.\n"
     "At quarter 3, the next quarter\n"
     "can bring mail, costs and danger."},
    {"Wages",
     "Field payroll is $4 per hand\n"
     "for every 96 ticks of service.\n"
     "Away shifts charge $1 per hand,\n"
     "plus $1 when any are hired.\n\n"
     "Relief frees the post. Pay goes\n"
     "on until you discharge the hand\n"
     "in the Crew Register."},
    {"Hands",
     "The pit can hire up to 24 hands.\n"
     "One hand serves one rig or gun.\n"
     "Hire for $3 from House cash.\n"
     "The pit pays their wages.\n\n"
     "Sign a post in Crew Register.\n"
     "Relieve a hand to free the post.\n"
     "Repair and fuel it before work."},
    {"Bunker",
     "Coal on site, counted in sacks.\n"
     "The bunker holds up to 48.\n"
     "A lit boiler draws from this stock.\n\n"
     "Fill via Bunker Register or put\n"
     "a rig over a coal face and cart\n"
     "its load home. Keep a spare sack."},
    {"Staffed",
     "A hand is posted to that machine.\n"
     "Drills and guns need a paid hand.\n"
     "Damage, fuel and broken routes\n"
     "can idle a full crew.\n\n"
     "No hand? Open Crew Register.\n"
     "Short of pay or coal? Check till\n"
     "and bunker before signing."},
    {"Output",
     "Units moved in the last account.\n"
     "Ore is sold by the truckload.\n"
     "Ward output comes from refining.\n\n"
     "At zero, check stock, damage,\n"
     "crew and fuel. Post a new hand\n"
     "only after restoring the route."},
    {"Mine till",
     "Local working cash, in dollars.\n"
     "Ore sales pay in. Wages and\n"
     "field repairs draw from here.\n\n"
     "Keep $24 for field operations.\n"
     "The House pays for bought coal\n"
     "and signed work orders."},
    {"Grade",
     "A grade is a built or trained\n"
     "starting quality. For a holding,\n"
     "upgrades improve its protection.\n"
     "For an officer, native grade\n"
     "helps set active authority.\n\n"
     "On a lease, review the upgrade.\n"
     "On a person, compare vocation,\n"
     "conduct, experience and rank."},
    {"Service level",
     "Levels 0 to 5 follow service XP.\n"
     "They start at 0, 8, 24, 48,\n"
     "84 and 132 accumulated XP.\n"
     "Levels 2 and 4 add authority.\n\n"
     "Put an officer at a sound post\n"
     "with ongoing work. Mentoring\n"
     "adds XP each time they earn it."},
    {"Rank",
     "A paid credential, rank 0 to 3.\n"
     "Each promotion adds authority.\n"
     "Many skills require a rank.\n\n"
     "Promote at 8, 28 and 60 XP.\n"
     "The fee rises at each step.\n"
     "Keep a new hire in service\n"
     "before paying for advancement."},
    {"House offices",
     "Keep one office and one working\n"
     "post per officer. Works, Purse,\n"
     "Envoy and Lanterns each bring a\n"
     "benefit across the House.\n\n"
     "Two offices sponsor one article.\n"
     "One must hold lieutenant rank\n"
     "or higher. First signing changes\n"
     "standing. A vacancy suspends\n"
     "the effect until both qualify.\n"
     "Repeal for free under Staff."},
    {"Skills",
     "Each officer can set one Order\n"
     "and one Drill. Rank, level and\n"
     "patents open the choices.\n"
     "Vocation or a quirk can qualify.\n\n"
     "Set a skill on the officer sheet.\n"
     "Give them the required post or\n"
     "office to put it into effect."},
    {"Quirk",
     "At level 2, a quirk adds 1 to\n"
     "authority in one trade and cuts\n"
     "1 in another. It can also open\n"
     "a skill outside that trade.\n\n"
     "At 48 XP, the post that earned\n"
     "the level leaves a second trait.\n"
     "Work lists its gain and loss.\n"
     "Both follow the veteran after\n"
     "a transfer or promotion."},
    {"Loyalty",
     "Trust in the House, 0 to 100.\n"
     "At 75 or higher it adds authority.\n"
     "Below 35 it costs authority.\n\n"
     "A sound post builds trust. Faults\n"
     "and arrears can undo that work.\n"
     "Praise in Training restores 20\n"
     "up to 100. Clear the fault too."},
    {"Corruption",
     "Conduct pressure, 0 to 100.\n"
     "It costs authority once at 35\n"
     "and again at 70. Crisis, faults\n"
     "and arrears increase pressure.\n\n"
     "Discipline and Open Books help.\n"
     "An audit takes up to 24 away\n"
     "at a cost of 6 loyalty points."},
    {"Training",
     "Lessons stay with the officer.\n"
     "Command adds authority. Books\n"
     "resist corruption. Stewardship\n"
     "builds loyalty during good service.\n\n"
     "Use Praise for trust and Audit\n"
     "for corruption. Review the cost\n"
     "and resulting conduct first."},
    {"Standing",
     "A body's regard, 0 to 100.\n"
     "50 is neutral. Below 50 grows\n"
     "political pressure where it rules.\n\n"
     "Favors, civic work and bargains\n"
     "can change standing. Read the\n"
     "Faction Register and check both\n"
     "sides of a bargain before signing."},
    {"Votes",
     "A ward's support for your seat.\n"
     "Read the Council's current count.\n"
     "Three votes, two mines and a Seal\n"
     "are required for election.\n\n"
     "Canvass a ward or post a suitable\n"
     "officer. Restore a damaged ward\n"
     "if support has begun to slip."},
    {"Upkeep",
     "Recurring costs for keeping works\n"
     "or holdings open, in dollars.\n"
     "Idle wards can still cost money.\n\n"
     "Check the statement against cash.\n"
     "Put a lease to work, cure a fault\n"
     "or defer a new purchase."},
    {"Stock",
     "Goods already in your warehouse.\n"
     "Each good counts up to 99 units.\n"
     "Cargo in the mail arrives later.\n\n"
     "If full, make or sell a good.\n"
     "Keep stock for recipes and vows\n"
     "before signing a whole sale."},
    {"Market supply",
     "Units a seller can deliver now.\n"
     "It moves with stock and trade.\n"
     "At zero, the Exchange has no lot\n"
     "of that good ready to sell.\n\n"
     "Try a later quote, a different\n"
     "route or your own production."},
    {"Bid",
     "Dollars offered for a sale unit.\n"
     "The first and last bids may differ\n"
     "as each unit fills demand.\n\n"
     "Read the full lot total. If the\n"
     "last bid sinks, try fewer units\n"
     "or deliver to a different buyer."},
    {"Price",
     "Ask is what you pay the seller.\n"
     "Bid is what the buyer pays you.\n"
     "A lot can move the unit price.\n\n"
     "Look at both ends of the quote.\n"
     "For coal, the Bunker Register\n"
     "quotes dollars per sack."},
    {"Hazards",
     "Four causes share 64 chances\n"
     "at each service check. Unused\n"
     "chances mean quiet. Read Risk\n"
     "on site for the countdown.\n\n"
     "Severity after guards is 0 to 6.\n"
     "Zero means no harm. At 5 or 6\n"
     "a steward can die on the fifth\n"
     "unrepaired shift. Repair fast\n"
     "or recall the steward now."},
    {"Darkness",
     "A share of the 64 incident draws.\n"
     "Depth, tremors and the awakening\n"
     "make Darkness more likely.\n\n"
     "Counter it with Ventilation,\n"
     "a Lamp Round or lamp works.\n"
     "Hooded lamps trade some exposure\n"
     "for a higher Wilds chance."},
    {"Wilds",
     "A share of the 64 incident draws.\n"
     "Mines and outlying posts are open\n"
     "to attack. Distance and crisis\n"
     "raise the raw pressure.\n\n"
     "Muster a patrol, repair the Relay\n"
     "or place a Scout Line officer.\n"
     "Posted towers reduce harm when\n"
     "the pit can pay and raise steam."},
    {"Politics",
     "A share of the 64 incident draws.\n"
     "Heat and weak standing increase\n"
     "the chance of stoppage or riot.\n\n"
     "Improve standing or fit a ward\n"
     "steward with Ward Hearing. Choose\n"
     "Diplomacy or public works if the\n"
     "danger persists across shifts."},
    {"Crime",
     "A share of the 64 incident draws.\n"
     "Heat, strikes and some fittings\n"
     "increase risk to goods and pay.\n\n"
     "Use Watch, guards or lock boxes.\n"
     "A sound Relay helps outlying sites.\n"
     "Inspect the Crime odds again\n"
     "after fitting a loading crane."},
    {"Patrol",
     "A patrol covers two checks.\n"
     "It cuts Wilds and Crime odds most.\n"
     "One check is spent even if\n"
     "the draw proves quiet.\n\n"
     "At zero, order a patrol or build\n"
     "a lasting defence. Price the\n"
     "next patrol before a long ride."},
    {"Post",
     "Where a leader serves. A posted\n"
     "officer may also hold an office.\n"
     "The post affects XP, skills and\n"
     "the authority of remote work.\n\n"
     "Fill a vacancy from its sheet.\n"
     "Moving someone can leave the old\n"
     "post and its defences vacant."}
};

typedef char CodexCivicFits[sizeof civic/sizeof civic[0]==HI_BILL ? 1 : -1];

/* In the public alphabetical index, named heirlooms are discovered
 * from their own case file instead of listed in advance. */
static const uint8_t index_topics[]={
#include "glossary_index.inc"
};

enum { INDEX_SIZE=10 };
typedef char CodexIndexFits[(sizeof index_topics+INDEX_SIZE-1u)/INDEX_SIZE<=16u ? 1 : -1];

uint8_t hours_manual_chunks(uint8_t ref) MINE_BANKED
{
    return ref==HI_INDEX ? (sizeof index_topics+INDEX_SIZE-1u)/INDEX_SIZE : 1u;
}

static void subject(uint8_t ref,uint8_t label)
{
    if (ref<HI_BILL) codex_article(&civic[ref],label);
    else if (ref<HI_GROWTH) hours_codex_estate(ref,label);
    else if (ref>=HI_SKILL_BASE && ref<HI_GOOD_BASE) {
        uint8_t skill=ref-HI_SKILL_BASE;
        if (label) {
            char name[HOURS_SKILL_LINE];
            hours_skill_text(skill,HS_NAME,name);
            add(label,name);
        } else hours_skill_article(skill);
    } else if (ref>=HI_RELIC_BASE && ref<HI_GEAR_BASE) {
        hours_relic_article(ref-HI_RELIC_BASE);
    } else hours_codex_study(ref,label);
}

void hours_page_manual(void) MINE_BANKED
{
    gold(0,"HOUSE OF HOURS");
    if (U.ref==HI_INDEX) {
        headline(1,"CODEX INDEX");
        row(2,"Leaf "); num(2,U.leaf+1u); add(2," of ");
        num(2,hours_manual_chunks(HI_INDEX));
        uint16_t at=(uint16_t)U.leaf*INDEX_SIZE;
        for (uint8_t i=0;i<INDEX_SIZE && at<sizeof index_topics;++i,++at) {
            uint8_t n=index_topics[at], y=4u+i;
            option(y,PG_MANUAL,n,"[i] ");
            subject(n,y);
        }
        footer("Up/Dn Read   A Pick   B Back");
    } else {
        subject(U.ref,0);
        footer("B Back");
    }
}
