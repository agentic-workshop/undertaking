#include "type.h"
#include "glossary_print.h"

static const CodexArticle estate[]={
    {"Service bill",
     "A fault creates a bill in dollars.\n"
     "Its kind and severity set the fee.\n"
     "Arrears need a settlement. Add\n"
     "$24 with Settle and fund to\n"
     "cover new wages. A dry seam\n"
     "needs fresh ground.\n\n"
     "Use the known report to travel,\n"
     "then open the live order quote.\n"
     "Accounting can cut repair bills."},
    {"Holding gear",
     "Each holding takes one fitting.\n"
     "Fittings change risk pressure\n"
     "or help produce more. Changing\n"
     "them replaces the current gear.\n\n"
     "Read the projected odds in Works.\n"
     "A crane pays only with Cargo\n"
     "Tally in service and a sound site."},
    {"Cargo",
     "A physical load, in good units.\n"
     "Mine cargo can travel with a bill.\n"
     "The warehouse receives it when\n"
     "the House takes delivery.\n\n"
     "If nothing arrived, check Mail.\n"
     "At 99 units, overflow sells\n"
     "for less rather than piling up."},
    {"Routes",
     "Lines connect routes on the atlas.\n"
     "Travel spends shifts, and delays\n"
     "matter for freight and mail.\n\n"
     "Check the ride before leaving.\n"
     "Improve a line where speed saves\n"
     "mail or opens paying cargo work."},
    {"Field order costs",
     "The live quote is in dollars.\n"
     "Depth and distance can raise it.\n"
     "Ordinary work keeps $24 in the\n"
     "till after local debt is cleared.\n\n"
     "Eligible recovery cuts may use\n"
     "that reserve. Essential repairs\n"
     "may also draw signed mine credit.\n"
     "Use the quoted available cash.\n"
     "If short, deposit from the House\n"
     "or secure credit for the lift.\n"
     "A reviews the cost. B cancels."},
    {"Power",
     "Coal fires boilers. A working\n"
     "fire powers connected equipment.\n"
     "Burn time starts at 32 ticks\n"
     "per sack. Boilers adds 8 per rank.\n\n"
     "If the plant stops, check coal,\n"
     "damage and connections. Paid\n"
     "hands still need a working plant."},
    {"Repair",
     "Rigs idle on a report means no\n"
     "sound rig could reach stock.\n"
     "Visit the mine and read State.\n"
     "Ore below is still in the rock.\n\n"
     "Take command. At the listed rig,\n"
     "press A and choose Repair. Mend\n"
     "a cut route or post a hand in\n"
     "the crew book. Buy or hew coal\n"
     "for a cold boiler. A dry seam\n"
     "needs a new face. Settle holding\n"
     "faults in Service and patrols."},
    {"Debt",
     "An outstanding balance in dollars.\n"
     "City notes and pit credit have\n"
     "different accounts and due terms.\n"
     "Arrears harm service and trust.\n\n"
     "Check Loans for city settlements.\n"
     "At a mine, incoming sales settle\n"
     "credit before investment cash."},
    {"Equity",
     "What the House owns in holdings\n"
     "after charges against it. A lease\n"
     "can be valuable with a poor till.\n\n"
     "Read debts beside your titles.\n"
     "Restore output or clear a note\n"
     "before counting on spare cash."},
    {"Heat",
     "Civic pressure, in points.\n"
     "A hot House attracts political\n"
     "opposition and Crime. Deals and\n"
     "unresolved debts can raise heat.\n\n"
     "Read Bank and faction sheets.\n"
     "Settle arrears and review fresh\n"
     "terms before taking another note."},
    {"Crisis",
     "After awakening, the clock shows\n"
     "shifts left to settle Mount Orra.\n"
     "At zero, the House falls.\n\n"
     "Ash Chapel can buy time. Gather\n"
     "goods and votes before the climb.\n\n"
     "Resolve counts points left to\n"
     "face the trials. Votes, a regent\n"
     "and some patents bolster it."},
    {"Favour",
     "Aid from a person, faction or\n"
     "power is tied to that relationship.\n"
     "An audience costs coin or goods\n"
     "and affect a rival's standing.\n\n"
     "Open the relevant register and\n"
     "read each result. If an audience\n"
     "is cooling down, spend time on\n"
     "work that can wait for the bell."},
    {"Patent level",
     "Each discipline sits at 0 to 5.\n"
     "Rank 0 gives no studied bonus.\n"
     "A purchase applies House-wide.\n\n"
     "Open Patent Book for current and\n"
     "next effects. At rank V, spend\n"
     "on a related discipline instead."},
    {"Casebook",
     "Each inquiry records testimony\n"
     "and the verdict you sign. Follow\n"
     "the leads shown in your register.\n\n"
     "If a file stalls, check the next\n"
     "witness or prerequisite. Review\n"
     "who gains from a public finding\n"
     "or a private bargain.\n\n"
     "An appeal needs a verdict and\n"
     "proof from a second file. The\n"
     "verdict changes the filing fee.\n"
     "Each ruling takes 1/4 shift."},
    {"Heirlooms",
     "A verdict may leave a keepsake.\n"
     "The case file shows its use and\n"
     "whether it has been spent.\n\n"
     "Check the effect before using it.\n"
     "A keepsake can help later without\n"
     "revealing an unopened case."},
    {"Standing mine plan",
     "A signed brief for a steward.\n"
     "Thrift, Yield, Protection and Fuel\n"
     "give the crew different aims.\n"
     "The quote lists work and budget.\n\n"
     "If it halts, read the reason.\n"
     "Repair, staff and feed the plant.\n"
     "Recall a plan before spending\n"
     "its allowance elsewhere."},
    {"Fuel",
     "Each ignition burns one sack.\n"
     "Rank 0 burns for 32 field ticks.\n"
     "Boilers adds 8 ticks per rank.\n"
     "Away work uses the same coal.\n\n"
     "At zero, use Bunker Register.\n"
     "Buy coal or work a prepared coal\n"
     "face by hand when the fire is out."},
    {"Goods",
     "The House trades seven goods.\n"
     "Their marks match the warehouse,\n"
     "prices and recipes. Store up to\n"
     "99 units of each in the House.\n\n"
     "Check the recipe and the last\n"
     "unit's sale price before selling\n"
     "all of a scarce good."},
    {"Civic ward",
     "Each city ward has a function\n"
     "and a family with its own vote.\n"
     "Ownership, frontage and service\n"
     "are recorded on its sheet.\n\n"
     "Gain support by canvassing or\n"
     "putting sound civic work in order.\n"
     "A broken ward can lose its vote."},
    {"Support",
     "Local backing, counted in points.\n"
     "A sound ward with 3 support\n"
     "can grant a Council vote.\n\n"
     "Canvass, appoint a steward or\n"
     "return a faulty ward to service.\n"
     "Check the vote after a reversal."},
    {"Leverage",
     "Political weight from agreements\n"
     "and findings, counted in points.\n"
     "Certain signatures can use it\n"
     "in place of part of a cash cost.\n\n"
     "File a case or seek an audience.\n"
     "Read each term before spending\n"
     "leverage needed for a later move."},
    {"Patent Book",
     "Twenty-four patents fill six\n"
     "branches. Each has five ranks.\n"
     "Advanced studies need a related\n"
     "foundation at the target rank.\n\n"
     "Review the next effect and gate.\n"
     "At rank III and above, foundation\n"
     "studies require a parallel study."},
    {"Freight",
     "Goods move by cart or regional\n"
     "order. Mail brings remittances\n"
     "and samples from distant pits.\n\n"
     "Repair the line or Relay to make\n"
     "the connection worthwhile. Check\n"
     "the payment, fee and delivery\n"
     "terms before taking an order."},
    {"Patron",
     "A backer grants access or aid\n"
     "through a bargain. Some bind\n"
     "your future choices at the summit.\n\n"
     "Read the patron's exact terms.\n"
     "Keep the resources for promises\n"
     "you have already signed."},
    {"Mine",
     "A pit has a till, crew, bunker,\n"
     "plant, seam and freight route.\n"
     "It can work while you travel\n"
     "if the crew has what it needs.\n\n"
     "Before a long ride, secure coal\n"
     "and pay. Set a steward and read\n"
     "the latest statement on return."},
    {"Titles",
     "A title records a held lease.\n"
     "Holding a mine is one election\n"
     "requirement. Its working condition\n"
     "sets whether a bond is due.\n\n"
     "Review price and recurring costs\n"
     "before buying another title.\n"
     "Inspect the fault on an idle one."},
    {"Mail",
     "Remote ledgers show their latest\n"
     "delivered statement. Age is the\n"
     "number of shifts since it was made.\n"
     "Coin and goods may be in transit.\n\n"
     "If stale, visit or let freight\n"
     "arrive. Read the live quote\n"
     "before signing repairs."},
    {"Alarm",
     "An alert points to a change at\n"
     "a holding or in the city. The\n"
     "filed report may be older than\n"
     "the current work.\n\n"
     "Look in Letters for date and\n"
     "cause. Visit the site for live\n"
     "condition and a new quote."},
    {"Ore reserve",
     "Uncut ore at sound, connected\n"
     "drills. It falls with each cut.\n"
     "Coal faces do not count.\n\n"
     "Ore below includes rock under a\n"
     "damaged or cut-off rig. Repair\n"
     "it or reconnect the track to\n"
     "restore that reserve. With no\n"
     "ore left, open a fresh face.\n\n"
     "Held is your warehouse stock.\n"
     "Cargo in transit is still due."},
    {"Net gain",
     "Gross less costs, in dollars.\n"
     "A net loss means expenses were\n"
     "larger than income for the shift.\n"
     "Cash can still be in the mail.\n\n"
     "Compare current costs and sales.\n"
     "Repair freight or discharge idle\n"
     "hands if losses recur."},
    {"Surety",
     "Cash the Council requires for\n"
     "each missing working mine out\n"
     "of the two needed for election.\n"
     "It reads delivered statements.\n\n"
     "Restore the mines and update mail\n"
     "to remove the fee. Banking and\n"
     "Bank access can reduce the per\n"
     "mine sum. Read the election quote."},
    {"Bonds",
     "A pledge paid in dollars to\n"
     "guarantee a signed obligation.\n"
     "Election surety is one such cost.\n\n"
     "Check the condition that calls\n"
     "for a bond. A current working\n"
     "mine statement can lower surety."},
    {"Gross sales",
     "Receipts before costs, in dollars.\n"
     "Mine freight pays into its till.\n"
     "An Exchange sale pays the House.\n\n"
     "Track duty, fuel and wages beside\n"
     "sales. A large delivery may lower\n"
     "the last bid in an Exchange lot."},
    {"Loans",
     "City debts have a due date. Pit\n"
     "credit stays on its own account.\n\n"
     "Lend a family $26 for 4 shifts.\n"
     "The return locks when you sign.\n"
     "Get up to 1 leverage on payment.\n\n"
     "To back a renewal, show output\n"
     "on the last sound report from\n"
     "a pit or that family's ward.\n"
     "Without backing, only $22 comes\n"
     "back. Check the quote first."},
    {"Tremors",
     "Agitation under Mount Orra.\n"
     "Industry and some bargains can\n"
     "raise it. It feeds Darkness\n"
     "pressure and the awakening.\n\n"
     "Prepare routes, votes and goods\n"
     "before spending on rapid growth.\n"
     "Watch the clock when crisis starts."},
    {"Charter",
     "A local charter grants trading\n"
     "rights. It adds $3 per charter\n"
     "level to an eligible port lot.\n\n"
     "Read the local office terms.\n"
     "Check the buyer's station and\n"
     "remaining demand before travel."},
    {"Tender",
     "An offer to carry or supply\n"
     "goods on named terms. Note the\n"
     "quantity, deadline and reward.\n\n"
     "Read your current freight and\n"
     "the rail timetable. Leave time\n"
     "to deliver it before expiry."},
    {"Statement",
     "A dated account of a holding.\n"
     "Shows its last known work, sales,\n"
     "costs and any service fault.\n\n"
     "At a remote site, read the date\n"
     "before drawing conclusions. Visit\n"
     "the holding for a current record."},
    {"Protection",
     "Guard points cut this cause's\n"
     "pressure before odds are scaled.\n"
     "Zero means no permanent work.\n"
     "One work takes Darkness or Wilds,\n"
     "the other Politics or Crime.\n\n"
     "Quote both sides of the choice.\n"
     "The signature costs $16 to $24.\n"
     "Use patrols, people or gear for\n"
     "a cause with no work available."},
    {"History",
     "Recent orders, reversals and\n"
     "outcomes recorded by shift.\n"
     "The Chronicle is a short record.\n\n"
     "Check which shift a fault began.\n"
     "Case testimony is in Casebook.\n"
     "cash and charges are in accounts."},
    {"Expenses",
     "Dollars paid for work and service.\n"
     "The total can include purchases,\n"
     "fuel, repairs or recurring fees.\n\n"
     "Read per shift costs beside gross.\n"
     "If net gain stays low, restore\n"
     "output or remove an idle burden."},
    {"Machine health",
     "HP left on a rig, gun or lift.\n"
     "At zero it stops working. A high\n"
     "HP machine can still be idle\n"
     "for lack of pay, fuel or a route.\n\n"
     "Select the equipment in the field\n"
     "to quote a repair. Check its crew\n"
     "and connection if already sound."},
    {"Assign",
     "An appointment gives a person\n"
     "responsibility for a live post.\n"
     "A rig or gun also needs its own\n"
     "hand from Crew Register.\n\n"
     "Pick a steward suited to the\n"
     "holding. Recheck offices and\n"
     "skills after moving a person."},
    {"Coal",
     "Boiler fuel, counted in sacks.\n"
     "Mined coal unloads at the bunker\n"
     "instead of becoming a cash sale.\n\n"
     "Buy coal in Bunker Register or\n"
     "use hand haulage at a prepared,\n"
     "staffed coal face. Refuel before\n"
     "waiting for away work."},
    {"Earned talent",
     "The officer first specialises at\n"
     "24 XP. The post that earned it\n"
     "sets the specialty for life.\n\n"
     "It adds authority for that kind\n"
     "of service. Match the next post\n"
     "to both specialty and vocation.\n"
     "Set Orders and Drills separately."},
    {"Retain an officer",
     "A signing fee hires an officer\n"
     "into one of twelve company seats.\n"
     "The Hiring Hall shows vocation,\n"
     "grade and temperament first.\n\n"
     "Make a place before paying.\n"
     "Read the vacancy and fee, then\n"
     "give the hire a useful post."},
    {"Trade",
     "Buy from asks and sell into bids.\n"
     "Each unit can change the next\n"
     "price within one lot. A signed\n"
     "Exchange lot costs one quarter.\n\n"
     "Review total, final price and\n"
     "delivery. Keep goods promised\n"
     "to a contract or recipe."},
    {"Security",
     "Protection comes from the site,\n"
     "patrol, active steward, works,\n"
     "fitting and known Relay service.\n\n"
     "Use Risk to find the danger,\n"
     "then Works to compare defences.\n"
     "If odds rise after a change,\n"
     "look for a lapsed post or patrol."},
    {"Exposure",
     "The odds shown are chances in 64\n"
     "at the next service check.\n"
     "At 0 it is unheard of.\n"
     "Odds of 1 to 8 are rare.\n"
     "9 to 23 is occasional. 24 to 63\n"
     "is frequent. 64 is constant.\n\n"
     "Four causes share the draw.\n"
     "Cutting one can uncover another.\n"
     "Check all four after any change."},
    {"Interest",
     "Cost of keeping borrowed money.\n"
     "Due dates and repayment terms\n"
     "are in the loan or note.\n\n"
     "At arrears, price repayment in\n"
     "Loans before another expense.\n"
     "Pit credit is settled by sales\n"
     "from the affected pit."},
    {"Seam",
     "Finite rock stock below a floor.\n"
     "Some faces need a better drill.\n"
     "Coal seams feed fuel, while\n"
     "mineral freight pays the till.\n\n"
     "Survey a new route before the\n"
     "current seam is dry. Keep the\n"
     "route safe, lit and connected."},
    {"Ledger",
     "A ledger records money and work\n"
     "as of the filed shift. A remote\n"
     "page can lag the live holding.\n\n"
     "Use Mail for a more recent\n"
     "statement or go to the site.\n"
     "Check its till separately from\n"
     "the House purse."},
    {"House purse",
     "The House pays civic expenses\n"
     "and signatures from this purse.\n"
     "Mine tills and in-flight money\n"
     "stay separate until transferred.\n\n"
     "Check spare coin after the next\n"
     "bill. Deposit at a needy mine\n"
     "or withdraw only what's spare."},
    {"Field controls",
     "D-pad moves the mine cursor.\n"
     "A opens orders. B opens House.\n"
     "Select opens Mine Office.\n"
     "Start pauses the field.\n"
     "A+B together change the lens.\n\n"
     "In books, L/R tabs, Up/Dn scroll.\n"
     "A picks. B returns. Choose [i]\n"
     "for help beside a reading.\n\n"
     "In orders, Up/Dn to pick or read.\n"
     "L/R change status pages. A on an\n"
     "order reviews it before signing."},
    {"Permit",
     "A paid work order still needs\n"
     "valid ground, route and authority.\n"
     "Stone or water can block a cut.\n\n"
     "Read the exact refusal in Orders.\n"
     "Survey another route or buy the\n"
     "required patent. Confirm a new\n"
     "quote after changing the plan."},
    {"Authority",
     "Active ability at this post,\n"
     "shown in points. Vocation, grade,\n"
     "rank, level, talents and conduct\n"
     "can change the result.\n\n"
     "If absent, appoint a live officer.\n"
     "If weak, check the match between\n"
     "quirk, vocation and post. Restore\n"
     "trust and investigate corruption."},

};

typedef char CodexEstateFits[
    sizeof estate/sizeof estate[0]==HI_GROWTH-HI_BILL ? 1 : -1
];

void hours_codex_estate(uint8_t topic,uint8_t label) MINE_BANKED
{
    if (topic>=HI_BILL && topic<HI_GROWTH)
        codex_article(&estate[topic-HI_BILL],label);
}
