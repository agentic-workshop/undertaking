#include "type.h"
#include "glossary_print.h"
#include "leaders.h"
#include "research.h"
#include "security.h"

static const char *const studies[HX_TOTAL]={
    /* Engineering */
    "Cart speed rises 10% per rank.\n"
    "Rank I opens the fast cart.\n"
    "Speed doubles on each stretch\n"
    "fitted with a fast cart.\n\n"
    "At V, ordinary track gives 150%\n"
    "of base speed and fitted track\n"
    "gives 300%. Connect rails first.",
    "Each rank cuts one tick off a\n"
    "powered drill cycle. Rank I opens\n"
    "the heavy drill for hard seams.\n\n"
    "Before studying higher, check\n"
    "the drill is staffed, has coal\n"
    "and can clear its freight buffer.",
    "Each rank adds two ticks between\n"
    "enemy blows to the lift. Rank I\n"
    "also unlocks the armoured lift.\n\n"
    "Unlock it in Patent Book and fit\n"
    "the new lift in the field. Repair\n"
    "an existing lift before a raid.",
    "Each rank adds 1 shot damage\n"
    "and 1 guard against the Wilds\n"
    "while a patrol is on duty.\n\n"
    "Rank I unlocks the arc turret.\n"
    "Staff and power your towers.\n"
    "Renew patrols before a journey.",
    /* Workings */
    "A rank cuts $1 off new tunnels\n"
    "and shafts in a standing plan.\n"
    "It adds $2 to each plan budget.\n\n"
    "Second Survey can cut $2 more.\n"
    "Each job still costs at least\n"
    "$1, even with both discounts.",
    "Rank I permits cuts through water\n"
    "on a standing plan. Each higher\n"
    "rank lowers the wet tunnel fee\n"
    "by $1, down to $1 per cut.\n\n"
    "Survey and Second Survey can\n"
    "already put a cut at $1. A\n"
    "deeper face may save more.",
    "Coal starts at 32 ticks a sack.\n"
    "Each rank adds 8 ticks, up to 72.\n"
    "The burn rate carries over when\n"
    "you leave the mine to its crew.\n\n"
    "At zero coal, buy or haul a sack.\n"
    "Study Boilers for longer service.",
    "Each rank cuts two Darkness\n"
    "pressure points before the odds\n"
    "are shared among all dangers.\n\n"
    "Try this at several threatened\n"
    "sites. Lamp Round and lamp works\n"
    "can help one particular lease.",
    /* Industry */
    "Each rank adds $2 to qualified\n"
    "port freight receipts, up to $10.\n"
    "Logistics II can open Cargo Tally.\n\n"
    "Before buying, check your buyer's\n"
    "remaining demand and the full\n"
    "fee in the freight quote.",
    "Rank I opens the Coil recipe.\n"
    "Every rank adds $1 to qualifying\n"
    "Glass and Coil workshop income.\n\n"
    "At zero, study I to open Coil\n"
    "before buying its ingredients.\n"
    "Check the ward's service and fee.",
    "Tonic protection lasts one extra\n"
    "shift for each rank of Chemistry.\n"
    "It needs the matching foundation\n"
    "at the target rank.\n\n"
    "Read the Chapel's offered terms.\n"
    "Bring enough Tonic to use it.",
    "Rank I opens the Seal recipe.\n"
    "Every rank adds one point of\n"
    "resolve on Mount Orra.\n\n"
    "Study it before needing a Seal.\n"
    "Engine Hall and Physic Row can\n"
    "supply the ingredients.",
    /* Capital */
    "One dollar less on eligible\n"
    "repair bills per rank. A bill\n"
    "still costs at least $1.\n\n"
    "A Purse officer with Wage Book\n"
    "can help further. Prevent the\n"
    "next break with lasting defences.",
    "Each rank reduces the Council's\n"
    "surety by $1 per missing working\n"
    "pit and adds $1 to a renewal\n"
    "backed by a signed output report.\n\n"
    "Read the ward's note for terms.\n"
    "First notes pay the family rate.\n"
    "An open note keeps its terms.",
    "Every rank adds up to $1 per\n"
    "unit to an Exchange bid. It\n"
    "does not raise the asking price.\n\n"
    "Check the last bid in the lot.\n"
    "Even high ranks leave a lower\n"
    "bid when the shelves fill.",
    "Each rank cuts up to a dollar\n"
    "off a city lot. The floor is $1.\n\n"
    "Compare the price at an address\n"
    "with its frontage and service.\n"
    "At the minimum, another rank\n"
    "cannot lower that lot further.",
    /* Service */
    "Each rank cuts the signing fee\n"
    "by $1 and gives a new officer\n"
    "3 XP and 3 loyalty on intake.\n\n"
    "Check starting XP and loyalty\n"
    "at the interview. Serving staff\n"
    "gain XP at work with Mentoring.\n\n"
    "If all twelve seats are occupied,\n"
    "make a vacancy before recruiting.",
    "One extra XP per rank whenever\n"
    "an officer earns service XP.\n"
    "It does not make a vacant post\n"
    "or idle holding earn XP.\n\n"
    "Place a junior officer at a\n"
    "working lease before buying it.",
    "Each rank counters one point of\n"
    "corruption pressure. At rank III\n"
    "idle officers start to recover.\n\n"
    "Clear arrears and fix faults too.\n"
    "An audit helps reduce existing\n"
    "corruption at once.",
    "Each rank cuts Politics pressure\n"
    "by two. Ranks II and IV also\n"
    "strengthen ward vote protection.\n\n"
    "Use it when several wards face\n"
    "pressure. One troubled ward may\n"
    "benefit from a hearing or steward.",
    /* State */
    "Every rank cuts Crime pressure\n"
    "by two before all odds are shared.\n\n"
    "Deploy Night Watch or fit lock\n"
    "boxes for a single post. Study\n"
    "Watch if theft troubles several.",
    "Each rank adds a standing point\n"
    "to qualifying sponsorship and\n"
    "audience gains. Standing caps at\n"
    "100 and can fall on reversals.\n\n"
    "Quote the audience. If a rival\n"
    "will object, weigh both results.",
    "A rank can save $1 on relevant\n"
    "case steps, down to a $1 minimum.\n"
    "The case quote includes the saving\n"
    "and any linked evidence.\n\n"
    "Rank V extends the saving to\n"
    "steps with links to other cases.",
    "Ranks I, II and III reduce harm\n"
    "by 1 in rites 1, 2 and 3 in turn.\n"
    "IV and V cut one more point in\n"
    "rites 1 and 2 respectively.\n\n"
    "Warding leaves at least 1 harm.\n"
    "Pay the rite's toll to cut more.\n"
    "Binding raises starting resolve."
};

static const CodexArticle goods[GOODS]={
    {WARE_CINDER,
     "A raw mineral sold by the unit.\n"
     "It goes into both Glass and Coil.\n"
     "The mark is a rough black stone.\n\n"
     "To restock, bring mine cargo home\n"
     "or buy a lot at the Exchange.\n"
     "Boilers use coal from the bunker."},
    {WARE_SALT,
     "A raw mineral sold by the unit.\n"
     "It goes into Glass and Tonic.\n"
     "The mark is a cluster of crystals.\n\n"
     "Check pit deliveries and Exchange\n"
     "stock if short. Keep a little\n"
     "aside before a wholesale sale."},
    {WARE_ICHOR,
     "A raw mineral carried by the unit.\n"
     "Physic Row uses it with Salt\n"
     "to make Tonic. Its mark is a drop.\n\n"
     "Check your warehouse after a\n"
     "pit report or buy it in town.\n"
     "Read the last bid in a large sale."},
    {WARE_GLASS,
     "Glassworks makes it from Cinder\n"
     "and Salt. Its mark is a pane.\n"
     "Engine Hall can make Coil with it.\n\n"
     "Refine at the ward or buy Glass.\n"
     "Compare the Exchange and freight\n"
     "terms before selling a surplus."},
    {WARE_TONIC,
     "Physic Row makes it from Salt\n"
     "and Ichor. Its mark is a bottle.\n"
     "Seal Court uses it to make Seals.\n\n"
     "Ash Chapel also accepts Tonic.\n"
     "Set some aside for offerings\n"
     "before you climb Mount Orra."},
    {WARE_COIL,
     "Engine Hall makes it from Glass\n"
     "and Cinder. Study Metallurgy I\n"
     "to open the recipe. Its mark\n"
     "is a wound length of wire.\n\n"
     "Reserve some for Seal Court\n"
     "before taking a freight order."},
    {WARE_SEAL,
     "Seal Court makes it from Coil\n"
     "and Tonic after Binding I. Its\n"
     "mark is a stamped wafer.\n"
     "The Council requires a Seal.\n\n"
     "Keep at least one before election.\n"
     "Check the summit's own terms\n"
     "before selling any surplus."}
};

static const CodexArticle gear[HG_COUNT]={
    {"Plain fitting",
     "Empty the holding's fitting slot\n"
     "for $3. Any bonus from the old\n"
     "fitting ends with its extra risk.\n\n"
     "Review the four projected odds.\n"
     "Use this if the lease has no crew\n"
     "for a crane or a trade went sour."},
    {"Loading crane",
     "Costs $16 and adds 5 Crime\n"
     "pressure. At a sound post with\n"
     "Cargo Tally, away work gains up\n"
     "to 1 ore at a mine or $2 rent\n"
     "elsewhere. The Relay also saves\n"
     "$4 on port fees.\n\n"
     "Live drills keep their own pace.\n"
     "Check Crime after installation."},
    {"Hooded lamps",
     "Costs $10. It cuts 8 Darkness\n"
     "pressure, but adds 4 to Wilds\n"
     "before the shared draw.\n\n"
     "Check the new odds before signing.\n"
     "If beasts become the chief risk,\n"
     "keep a patrol or use Scout Line."},
    {"Lock boxes",
     "Costs $12. Cuts 8 Crime pressure\n"
     "at the cost of 3 more Politics\n"
     "pressure before the shared draw.\n\n"
     "Use when goods or pay are at risk.\n"
     "Read the Politics odds as well\n"
     "before committing the fitting."}
};

static const CodexArticle classes[HV_COUNT]={
    {"Mine vocation",
     "Mine officers bring extra\n"
     "authority when posted at a pit.\n"
     "Work there earns XP when healthy.\n\n"
     "Look for Drill Roster or Lamp\n"
     "Round in the officer's skills.\n"
     "Keep a crew on individual rigs."},
    {"Rail vocation",
     "Rail officers receive a natural\n"
     "authority point at a rail post.\n"
     "A suitable officer can learn\n"
     "Scout Line or Cargo Tally.\n\n"
     "See the required patent and post\n"
     "before paying for a promotion."},
    {"Ward vocation",
     "Ward officers gain authority\n"
     "in the civic wards. A suitable\n"
     "hire can learn Ward Hearing\n"
     "or serve the House as Envoy.\n\n"
     "Compare the existing vote and\n"
     "standing when changing a post."}
};

static const CodexArticle appendix[]={
    {"Growth",
     "A lease upgrade or new frontage\n"
     "raises what the House can hold\n"
     "or earn. Building costs cash\n"
     "and may commit you to upkeep.\n\n"
     "Review the next bill beside the\n"
     "new benefit. Fix weak service\n"
     "before adding another burden."},
    {"City wards",
     "Four wards answer to the Council.\n"
     "Each can yield one vote. Read\n"
     "their support, service, goods\n"
     "and family standing separately.\n\n"
     "Aim for working wards with 3\n"
     "support. Review the Council tally\n"
     "before taking the election order."},
    {"Production",
     "Refining uses goods to make new\n"
     "wares. The workshop needs the\n"
     "recipe patent where required.\n"
     "Civic works also affect supply.\n"
     "A standing order lets a steward\n"
     "run one batch each shift.\n\n"
     "At zero output, check inputs,\n"
     "patents and condition. Buy only\n"
     "what the recipe still needs."},
    {"Holdings",
     "The register lists titles at\n"
     "pits, rail posts and city wards.\n"
     "Each leased site has its own\n"
     "condition, income and steward.\n\n"
     "Compare last report age, work and\n"
     "odds. Take a new title only when\n"
     "you can pay for its service."},
    {"Civic work",
     "A service can improve a ward:\n"
     "frontage, production or defence.\n"
     "It uses a signed order. Some\n"
     "works alter upkeep or support.\n\n"
     "Read the quote with cost, time\n"
     "and effect. If votes fall, check\n"
     "condition and current support."},
    {"Mine yield",
     "The working drill count tells\n"
     "how many intact rigs reach the\n"
     "shaft. It sets potential yields.\n"
     "Stock and actual cargo can differ.\n\n"
     "Check hands, fuel and ore under\n"
     "the rig. Fix these before you\n"
     "plan for more shipping income."},
    {"Score",
     "The final account follows the\n"
     "fate of the House, its holdings\n"
     "and the people kept in service.\n\n"
     "Keep debts, votes and supplies\n"
     "in view during the crisis. Read\n"
     "the final ledger after the summit."},
    {"Ore sold",
     "Units sold from all your mines\n"
     "since you took charge. Each load\n"
     "counts once, when it is sold.\n\n"
     "This total excludes coal and\n"
     "goods sold at the Exchange.\n"
     "If it stalls, check staffed rigs,\n"
     "steam, stock and the way home."}
};

typedef char CodexAppendixFits[
    sizeof appendix/sizeof appendix[0]==HI_TERM_COUNT-HI_GROWTH ? 1 : -1
];

static const CodexArticle trade_notes[]={
    {"Lease price",
     "The House pays this sum once\n"
     "for the holding. Price depends\n"
     "on the site and the deed.\n\n"
     "Visit the site to sign. Allow\n"
     "for wages, incidents and upkeep.\n"
     "A brief loan may cost more than\n"
     "you earn from the first shifts."},
    {"Bulletin",
     "Buyers call for one good for\n"
     "four shifts. During their call\n"
     "the base price rises by $4 for\n"
     "raw goods or $7 for products.\n\n"
     "Read the next call. A full shelf\n"
     "can still cut the last bid.\n"
     "Check the ticket before selling."},
    {"Council order",
     "A working ward with 3 support\n"
     "and 35 family standing can win\n"
     "an order for its product.\n\n"
     "Demand lifts its base price $3,\n"
     "or $4 at 65 standing. Repair a\n"
     "closed ward or win support to\n"
     "enter the next selection."},
    {"Canvass fee",
     "The price of one support point.\n"
     "The base fee is $10 plus $2\n"
     "per point already held. Council\n"
     "frontage saves $4. Standing\n"
     "can shift the fee by $3.\n\n"
     "Canvassing takes a shift. Check\n"
     "vote guard before investing."},
    {"Vote guard",
     "Every six shifts a rival tests\n"
     "one ward. Guard must match or\n"
     "beat a bid of 2 to 5 points,\n"
     "one more at 4 Heat or above.\n"
     "Failure costs 1 support.\n\n"
     "Stay in town for +3 or appoint\n"
     "a regent. Stewards, frontages,\n"
     "the Envoy, patrols, standing and\n"
     "Diplomacy can raise the guard."},
    {"Commission",
     "The Club pays for a named good\n"
     "and grants 1 leverage up to 99.\n"
     "Standing can alter pay by $3.\n"
     "Current workshop output can\n"
     "raise it by another $3.\n\n"
     "Delivery costs a shift and uses\n"
     "the same ward stamp as freight.\n"
     "Wait for the next Sixth Bell\n"
     "before using that stamp again."},
    {"Coal deliveries",
     "Set a maximum price per sack.\n"
     "At 2 sacks or less, a clerk can\n"
     "buy 4 at the current rate before\n"
     "each office shift. An open pit\n"
     "needs a boiler, a staffed drill\n"
     "on stock and funds for wages.\n\n"
     "No credit. Keep $12 in the House.\n"
     "Last is the cost per sack here.\n"
     "All pits paid counts automatic\n"
     "orders only. Withdraw for free."},
    {"Port premiums",
     "A working ward service adds $6\n"
     "to a Relay sale. If it suits\n"
     "the buyer, it adds $12 instead.\n"
     "A current batch can add $3.\n\n"
     "Compare service with the buyer\n"
     "before you fund it. A new book\n"
     "opens every six shifts. Check\n"
     "the quoted net before signing."}
};
typedef char CodexTradeFits[sizeof trade_notes/sizeof *trade_notes==HI_DETAIL_END-HI_LEASE ? 1 : -1];

static void patent(uint8_t tech,uint8_t label)
{
    char name[12];
    hours_research_name(tech,name);
    CodexArticle entry={name,studies[tech]};
    codex_article(&entry,label);
    if (label) return;
    uint8_t rank=hours_level(tech);
    gold(2,"Held rank "); num(2,rank); add(2," / 5");
    if (rank==HOURS_LEVELS) hint(14,"Patent complete.");
    else {
        row(13,"Next rank "); money(13,hours_research_cost(tech));
        uint8_t need=hours_research_prereq(tech);
        if (need!=NONE) {
            hours_research_name(need,name);
            row(14,"Needs "); add(14,name); add(14," rank ");
            num(14,hours_research_minimum(tech));
        }
        hint(15,"See Patent Book for the terms.");
    }
}

void hours_codex_study(uint8_t topic,uint8_t label) MINE_BANKED
{
    if (topic>=HI_GROWTH && topic<HI_TERM_COUNT)
        codex_article(&appendix[topic-HI_GROWTH],label);
    else if (topic>=HI_TECH_BASE && topic<HI_TECH_BASE+HX_TOTAL) patent(topic-HI_TECH_BASE,label);
    else if (topic>=HI_GOOD_BASE && topic<HI_GOOD_BASE+GOODS)
        codex_article(&goods[topic-HI_GOOD_BASE],label);
    else if (topic>=HI_GEAR_BASE && topic<HI_GEAR_BASE+HG_COUNT)
        codex_article(&gear[topic-HI_GEAR_BASE],label);
    else if (topic>=HI_CLASS_BASE && topic<HI_CLASS_BASE+HV_COUNT)
        codex_article(&classes[topic-HI_CLASS_BASE],label);
    else if (topic>=HI_LEASE && topic<HI_DETAIL_END)
        codex_article(&trade_notes[topic-HI_LEASE],label);
    else if (!label) {
        headline(1,"NO ENTRY FILED");
        row(4,"Return to the last reading.");
    }
}
