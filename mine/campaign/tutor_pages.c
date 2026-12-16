/* Mr Quill's field notes. Each card has a single explanation and
 * a separate two-line prompt. The journal can reopen any of them
 * without changing the one-shot flags of a guided deed. */
#include "type.h"
#include "tutorial.h"
#ifdef MINE_HOURS
#include "menu/layout.h"
#endif

typedef struct {
    uint8_t scene;
    const char *title,*one,*two,*three,*next,*last;
} Lesson;

static const Lesson lessons[]={
    { I_SHORE, "A new deed",
      "Quill, clerk to seven dead", "owners. Time stands still", "while you read my notes.",
      "Tap A for Saint Orra.", "To stay, press Down then A." },
    { I_PIT, "Find your drill",
      "A cart hauls ore to the lift.", "Your drill is four spaces", "down and three left of it.",
      "Use the D-pad. A for orders.", "B closes them. A+B zooms." },
    { I_EXPRESS, "News travels by horse",
      "Just the station quarter", "for now. Your House books", "open up the rest of town.",
      "Wait on the map for mail.", "Select opens House Ledger." },
    { I_CAVE, "An idle pit",
      "The drum and the fitter", "cost more than you hold.", "An idle pit earns nothing.",
      "B opens House Ledger.", "A rides to Saint Orra." },

    { I_SHORE, "The price of a hand",
      "Exchange Bank, Cinder Club", "and Saint's Well all lend.", "Compare what they take.",
      "Tap B for Pit Station.", "Press Up then A for the Bank." },
    { I_PAPER, "A cut of every sale",
      "The advance is cash now.", "You repay it from sales.", "Bank takes 1/4, Club 1/2.",
      "A signs and buys the drum.", "B takes you back." },
    { I_DESK, "An inventive account",
      "A growth note pays more.", "No new drill by sale two", "risks a $40 audit fee.",
      "A signs. For a repair note,", "press B, then Up, then A." },
    { I_CHAPEL, "The Well's share",
      "The Well lends in coin", "but takes every penny", "from your next 3 loads.",
      "A gives your word.", "B leaves it unspoken." },
    { I_PIT, "Fit the drum",
      "Your lender has paid", "the supplier. The fitter", "still needs $12.",
      "At the lift tap A to look,", "A to repair, A to confirm." },
    { I_DOCK, "Follow the freight",
      "Watch the lift feed the", "truck. Each sale pays", "your lender first.",
      "Try A+B to zoom. Tap B", "outside menus for House." },

    { I_DESK, "Your House",
      "Each pit keeps its own", "till. Your House pays for", "leases and officers.",
#ifdef MINE_HOURS
      "Start opens your Journal.", "Find Tutorial in Options." },
    { I_RAIL, "Keep the pit working",
      "Send spare cash pays the", "House. The mine keeps one", "payroll plus $6.",
      "Select opens Core.", "Choose Work for the mine." },
    { I_PIT, "The shift bell",
      "Gold marks each quarter", "you spend. The number", "shows your shift.",
      "Four start the next shift.", "B cancels a quote." },
    { I_PAPER, "The balance sheet",
      "House cash is separate", "from wages in the pit.", "Check both before work.",
      "Left or Right changes tab.", "Up or Down reads the list." },
#else
      "Start opens the Journal.", "Right finds these tips." },
    { I_RAIL, "Your first dividend",
      "Draw surplus moves cash", "to the House. The crew", "keep at least $24.",
      "Draw some. Short of cash?", "Run the works for a shift." },
    { I_PIT, "A shift at a time",
      "All your holdings work", "each shift. A paid job", "also puts cash in hand.",
      "Run one shift. Check the", "change in House cash." },
    { I_PAPER, "The balance sheet",
      "Receipts are cash in.", "Outlay is cash spent.", "These are House figures.",
      "Right turns to influence.", "Right again for industry." },
#endif
    { I_CROWN, "The long game",
      "Your House needs two", "mines, three ward votes", "and a Seal to stand.",
      "Follow the first lead.", "B returns to your books." },
    { I_EXPRESS, "Signed and dated",
      "Distant news takes time.", "A pit may already be", "idle when its post arrives.",
      "Read the date. Check", "Holdings for the report." },
#ifdef MINE_HOURS
    { I_DESK, "A steady hand",
      "Retain a leader, then", "choose a post or office.", "Trade and conduct matter.",
      "Check authority at the post.", "Rigs need hired hands too." },
    { I_CAVE, "Keeping order",
      "Read Danger forecast.", "Severity sets the bill and", "the authority needed.",
      "Visit for a fresh report.", "Restore service if idle." },
#else
    { I_DESK, "A steady hand",
      "Authority is the trouble", "an officer can settle", "without a letter to you.",
      "A opens an interview.", "Retain, then pick a post." },
    { I_CAVE, "Keeping order",
      "Compare the severity", "of a stoppage with your", "steward's authority.",
      "Restore service if idle.", "Patrols cut future risk." },
#endif

    { I_SHORE, "The Reach",
      "The map scrolls past the", "first valley. Time stands", "still while you look.",
      "D-pad pans. A inspects.", "A+B shows all 20 stops." },
    { I_EXPRESS, "A ticket or a line",
      "Every holding works while", "you travel. A train can", "save you several shifts.",
      "Check the trip. A sets out.", "B cancels the journey." },
    { I_PIT, "Another holding",
      "A lease puts the site", "in your books. A new pit", "comes with its own till.",
      "Review the lease with A.", "Short? Run the works." },
#ifdef MINE_HOURS
    { I_CAVE, "A lead in the Casebook",
      "A file names its evidence", "and where to take it.", "A survey can bring samples.",
      "Check the price of a trip.", "A verdict closes a file." },
#else
    { I_CAVE, "The distant survey",
      "Each new report takes", "one shift and pays once.", "Check the sample first.",
      "File your report. Look", "for a charter at a stop." },
#endif
    { I_DOCK, "A charter",
      "A station trade can", "work for you. Survey", "the stop before signing.",
      "Check its terms. Give it", "a rail route to Saint Orra." },
    { I_RAIL, "Plot a railway",
      "Lines to Orra earn fares.", "Two tracks meet only", "at a station.",
      "Pick Plot a line. Move", "to a second stop. Tap A." },
    { I_EXPRESS, "The railway petition",
      "Lines take one shift to", "build or lift. Lifting a line", "refunds a third of its cost.",
      "Check fares before signing.", "B leaves the line alone." },

    { I_SHORE, "Streets of Saint Orra",
      "Every block belongs to", "a ward. The Exchange has", "a street directory.",
      "D-pad explores. A enters.", "A+B shows the city plan." },
    { I_MILL, "A foothold",
      "Lease a workshop to buy", "the blocks beside it and", "start collecting rent.",
      "Check the lease or pick", "Neighbourhood to plan." },
    { I_SHORE, "Along the street",
#ifdef MINE_HOURS
      "Buy lots that share a side", "with your ground here.", "Review the price and rent.",
#else
      "Buy lots that share a side", "with your ground here.", "Two sides save you $3.",
#endif
      "Choose Neighbourhood", "to find your next block." },
    { I_CROWN, "Making a district",
      "Blocks 2 and 5 each win", "one support. Rents stop", "at zero support.",
      "On a held lot, sponsor", "one service for the ward." },
    { I_CROWN, "A ward vote",
      "An open ward you hold", "with 3 support gives", "one vote in Council.",
      "Check ward support.", "Canvass in a weak ward." },
    { I_DESK, "City credit",
      "City loans come due in", "shifts. Watch the term", "before a long journey.",
#ifdef MINE_HOURS
      "Short? Work the quay.", "Read standing and arrears." },
#else
      "Right shows the houses", "you can lend to in town." },
#endif
    { I_PAPER, "The other side",
      "Tie up $26 for 4 shifts.", "You earn a favour called", "leverage at repayment.",
      "Compare the sum due.", "Call in favours for votes." },

#ifdef MINE_HOURS
    { I_EXCHANGE, "Price a lot",
      "Goods have a mark and name.", "Stock and bids change.", "A lot takes one quarter.",
      "A opens a ticket. Size it.", "A signs. B cancels." },
#else
    { I_EXCHANGE, "Salt and its uses",
      "Salt is a pale crystal.", "Add Cinder for Glass or", "Ichor for Tonic.",
      "Choose Salt. A shows", "today's price and stock." },
#endif
    { I_LAB, "Read the pipes",
      "Pipes join ingredients", "to products. Glass and", "Cinder make a Coil.",
      "D-pad follows the pipes.", "A inspects a good." },
    { I_MILL, "The first batch",
      "Use one of each input.", "Guests pay $4 a batch.", "Owners can set orders.",
      "Check Held before Make.", "Buy missing inputs below." },
    { I_LAB, "A permanent fitting",
      "A plate in a socket changes", "how the machine works.", "Fittings are permanent.",
      "Lease first. A reviews", "the part and the price." },
#ifdef MINE_HOURS
    { I_LAB, "The Patent Book",
      "Studies serve all mines.", "Metallurgy I opens Coils.", "Binding I opens Seals.",
      "Choose a branch with L/R.", "A shows ranks and price." },
#else
    { I_LAB, "College studies",
      "Coils need one study.", "Seals need two. Research", "helps all your workshops.",
      "Check the fee. Study,", "then open the recipe map." },
#endif
    { I_CHAPEL, "An oath",
      "The Chapel takes Tonic.", "One oath opens a path", "up the mountain.",
      "Review the oath first.", "B leaves you unbound." },
    { I_PEAK, "At the summit",
      "Only a Lord Provost", "may pass. Each path", "asks three things of you.",
      "Read the three paths.", "Check your provisions." },
    { I_PEAK, "Keep your resolve",
#ifdef MINE_HOURS
      "Compare each Resolve loss.", "A commits your answer.", "At zero you fall.",
#else
      "Numbers on the right", "show the cost in resolve.", "At zero you fall.",
#endif
      "Give the requested good", "or spend leverage first." }
};
typedef char CardsMatch[sizeof lessons/sizeof *lessons==TIP_COUNT-1u ? 1 : -1];

static const char *const chapters[]={
    "The first day", "Finding credit", "Your House", "The Reach & rail",
    "Blocks & votes", "Trade & industry", "The mountain"
};
static const uint8_t first[]={
    TIP_DEED,TIP_CREDIT,TIP_HOUSE,TIP_WORLD,TIP_TOWN,TIP_MARKET,TIP_CHAPEL,TIP_COUNT
};

#ifdef MINE_HOURS
void menu_lesson_heading(uint8_t id) MINE_BANKED
{
    const Lesson *p=&lessons[id-1u];
    if (!U.leaf) { U.art=p->scene; U.start=5u; }
    headline(U.start+1u,p->title);
}
#endif

void page_tutorial(void) MINE_BANKED
{
    if (!U.ref || U.ref>sizeof chapters/sizeof *chapters) {
        art(I_PAPER,5,"QUILL'S TUTORIAL");
        option(7,OP_TUTOR,0,R.tutor[0] ? "Pause tips" : "Resume tips");
        for (uint8_t i=0;i<sizeof chapters/sizeof *chapters;++i)
            option(8u+i,PG_TUTOR,i+1u,chapters[i]);
        hint(15,"Read any note at any time.");
        hint(16,"Seen notes carry a mark.");
    } else {
        art(I_PAPER,5,chapters[U.ref-1u]);
        uint8_t y=7;
        for (uint8_t id=first[U.ref-1u];id<first[U.ref];++id) {
            option(y,OP_TUTOR,id,lessons[id-1u].title);
            if (tutorial_seen(id)) add(y,"  +");
            ++y;
        }
        hint(16,"+   Already shown in play");
    }
    footer("A Choose    B Back");
}

uint8_t tutorial_lesson(uint8_t id,uint8_t review) MINE_BANKED
{
    const Lesson *p=&lessons[id-1u];
    for (uint8_t y=0;y<18u;++y) U.line[y][0]=0;
    row(6,p->title);
    row(8,p->one); row(9,p->two); row(10,p->three);
    row(12,"Next");
    row(13,p->next); row(14,p->last);
    if (!review && id==TIP_WORLD && U.anchor<STATIONS) {
        row(13,"D-pad to a second station.");
        row(14,"A reviews. A+B shows all.");
    } else if (!review && id==TIP_RIDE && U.ref==R.home) {
        row(13,"A enters your current stop.");
        row(14,"Or pick Plot a line.");
    } else if (!review && id==TIP_HOUSE && U.page==PG_INTRO) {
#ifdef MINE_HOURS
        row(13,"Select opens Core.");
        row(14,"Open boxed i to read a term.");
#else
        row(13,"Tap Up then A to explore");
        row(14,"all of Saint Orra.");
#endif
    }
    row(16,review ? "A or B    Return" : "A or B   Close   Start   Tips off");
    return p->scene;
}
