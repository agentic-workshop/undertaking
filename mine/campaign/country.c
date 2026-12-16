#include "country.h"
#include "type.h"

/* One river stop, one railway stop and one outlying stop per inquiry.
 * Addresses follow the bends and tracks in art/region.mjs. Each row is
 * permuted independently. Looking at a hex never touches the game RNG. */
enum { CASES=9, BELTS=3 };
static const uint8_t ground[CHARTS][BELTS][CASES]={
    {{16,33,21,24,18,34,26,14,32},{19,7,11,20,9,13,22,1,2},{0,4,5,6,10,27,28,29,31}},
    {{20,18,16,14,23,7,22,27,10},{25,24,3,9,1,8,12,33,4},{0,5,6,13,21,28,30,32,34}},
    {{15,30,7,22,1,0,23,14,29},{17,31,21,2,10,19,25,3,11},{4,6,12,13,26,27,32,33,34}},
    {{12,5,19,24,31,11,13,20,17},{10,4,3,8,15,23,27,33,2},{0,1,7,21,22,28,29,30,34}},
    {{16,21,25,33,24,26,34,18,14},{8,9,22,31,1,2,3,11,29},{0,4,5,6,12,19,20,27,28}},
    {{15,17,18,14,22,23,12,10,21},{25,24,4,9,2,27,33,5,8},{0,1,6,13,28,29,30,32,34}},
    {{30,15,7,1,22,16,23,14,31},{2,10,18,25,33,3,19,26,4},{5,6,12,13,20,21,28,29,34}},
    {{32,24,5,19,31,25,6,11,20},{15,17,23,21,30,7,8,9,10},{0,1,2,3,13,26,27,28,33}},
    {{21,16,25,33,34,9,32,18,22},{10,4,12,23,6,7,8,19,31},{0,1,2,3,13,20,27,28,30}},
    {{17,18,20,19,15,14,22,21,12},{8,11,25,2,3,34,0,4,33},{5,6,13,24,28,29,30,31,32}},
    {{30,15,7,16,1,14,0,8,23},{17,18,21,29,11,25,10,20,31},{2,4,5,6,26,27,32,33,34}},
    {{12,32,24,18,5,31,19,6,20},{16,22,10,3,14,26,21,9,8},{0,1,2,13,27,28,29,30,34}},
    {{21,24,16,15,25,33,9,34,22},{19,1,27,20,0,2,10,11,14},{3,5,6,12,13,28,29,30,31}},
    {{18,17,19,16,20,14,21,22,13},{23,26,33,3,8,10,1,32,27},{0,4,5,6,7,11,29,30,31}},
    {{30,16,15,1,14,0,8,23,2},{18,4,9,21,11,20,24,25,28},{5,6,12,13,26,27,32,33,34}},
    {{32,24,31,19,5,11,33,25,20},{17,22,9,15,3,4,8,26,21},{0,1,2,7,14,27,28,29,34}}
};

enum { SELL, BORE, BRIBE, WRITE_OFF, WATCH, TONIC_CASE, WIRE, STILL };
typedef struct {
    uint8_t image,ore,offer;
    const char *name,*first,*second,*proposal,*public_end,*private_end;
    const char *trace[SPIRITS];
} Stop;
typedef struct {
    const char *name,*published,*withheld;
    Stop stop[BELTS];
} Inquiry;

/* Each witness can be the first or last one heard. Any private settlement
 * leaves a gap in the public record. The inquest pays only on a full set. */
static const Inquiry cases[CASES]={
    {"Corda","Six widows draw a pension.","The six are listed as absent.",{
        {I_DOCK,SALT,BRIBE,"Ferry",
         "Corda ferries six empty coats","to the pay office every Friday.",
         "Bribe the pay clerk","Each lining yields a name.","A thumbprint stands for six.",
         {"The buttons toll in pairs.","Velvet grows on the cuffs.","A wing is sewn in each hem."}},
        {I_EXPRESS,CINDER,SELL,"Hearse",
         "The funeral train goes free.","Corda has room for more ore.",
         "Fill the coffins","Six seals go on the doors.","The brass handles buckle.",
         {"Every axle rings in C.","Tines scrape the viaduct.","Silk covers every window."}},
        {I_CAVE,ICHOR,BORE,"Cairn",
         "Six blows on the underside","of Corda's memorial stone.",
         "Drive a test bore","The bailiff hears all six.","Warm dust fills your mouth.",
         {"Cinder rings like struck brass.","Salt fills a hoofprint.","Ichor beads on a white wing."}}
    }},
    {"Vesna","Dust masks at every gate.","Dust stays off the death bills.",{
        {I_LAB,ICHOR,TONIC_CASE,"Baths",
         "Dr Vesna sponges pit dust","from a man's eyes. It rusts.",
         "Buy her eye wash","The rust stains your report.","You see his last bad shift.",
         {"Her basin tolls for him.","A hart looks up from the bowl.","Each eyelid bears a wing."}},
        {I_MILL,CINDER,WATCH,"Bellows",
         "A brass lung for six men.","Vesna sleeps by the treadle.",
         "Pay for a night crew","Six names go on the docket.","For once she sleeps in bed.",
         {"A bronze tongue takes air.","A pale stag in the steam.","The lung moults a grey skin."}},
        {I_SHORE,SALT,SELL,"Orchard",
         "Vesna keeps a pear tree here.","Its fruit tastes of the pit.",
         "Sell the crop to Orra","The fruit dents the scales.","The school buys every pear.",
         {"The pips are lumps of Cinder.","A stag licks Salt off the rind.","Moths drink the Ichor within."}}
    }},
    {"Reuss","Reuss must return the keys.","The bank acquires a street.",{
        {I_DOCK,CINDER,BRIBE,"Auction",
         "Reuss sells a widow's goods.","He tries her violin first.",
         "Bribe the auctioneer","He plays her wedding march.","The last bid is your own.",
         {"A bell answers the strings.","Antler tips on the pegs.","A moth strings the bow."}},
        {I_PAPER,SALT,WRITE_OFF,"Writ",
         "The clerk of Reuss has left","his stamp on a train seat.",
         "Stamp your debt paid","His initials are on the case.","The ink smells of almonds.",
         {"A clapper dents the page.","The seal has cloven feet.","Silk filaments in the wax."}},
        {I_DESK,ICHOR,SELL,"Terrace",
         "Bare rock. The bank of Reuss","has it down as forty flats.",
         "Sign a rent roll","Your map shows open sky.","Forty keys arrive by post.",
         {"Cinder tolls under the lots.","A Salt lick by each threshold.","Wings crowd an Ichor well."}}
    }},
    {"Strix","Orra gets its lost hour back.","A day now has two midnights.",{
        {I_SHORE,SALT,SELL,"Lock",
         "A Strix tide clock runs fast","whenever the toll man lies.",
         "Sell it to the toll man","A penny costs a minute.","All his children wear gold.",
         {"High water rings thirteen.","Two horns rise at high tide.","A moth drinks from the lock."}},
        {I_RAIL,CINDER,WIRE,"Dial",
         "The station clock has a spring","as tall as Herr Strix.",
         "Unwind the spring","At noon the iron shivers.","A train arrives twice.",
         {"The hands point to a bell.","The wheels branch like tines.","One wing covers the dial."}},
        {I_PEAK,ICHOR,STILL,"Belfry",
         "No door in the Strix tower.","Dawn leaks around the dial.",
         "Pay to stop the hands","The shadow runs ahead.","The sun takes a breath.",
         {"A clapper carved of Cinder.","Salt crusts the velvet tines.","A silk rope leaks Ichor."}}
    }},
    {"Claret","The red cuffs win a wash day.","The red dye hides the blood.",{
        {I_DOCK,SALT,BRIBE,"Barge",
         "Red cuffs on every picket.","No coal leaves Claret Lock.",
         "Bribe the pilot","The union lends you a pen.","A barge slips out in fog.",
         {"Bell metal under the coal.","The pilot casts a hart's shade.","Cocoons hang from the mast."}},
        {I_MILL,ICHOR,TONIC_CASE,"Dye vat",
         "Acid eats the dyers' nails.","Claret pays them in salve.",
         "Buy the salve","A red thumb signs in full.","The jar costs a day's pay.",
         {"The dye rings when stirred.","Antlers stain the red cloth.","Moths turn the red silk white."}},
        {I_SHORE,CINDER,SELL,"Camp",
         "A dyer's red cuff on a pole.","The pickets need firewood.",
         "Sell their camp timber","A kettle goes on the fire.","The pole burns last.",
         {"Cinder sings in the grate.","Deer nose the Salt crock.","Ichor stains the silk tents."}}
    }},
    {"Liv","The abbey opens its vaults.","The abbey keeps its tithe.",{
        {I_CHAPEL,SALT,SELL,"Font",
         "Sister Liv skims pearls from","a font of bitter river water.",
         "Sell the pearls","A pearl splits like a tooth.","A duchess wears the lot.",
         {"The font rings once for you.","A fawn drinks at your knee.","A moth hatches in the font."}},
        {I_RAIL,CINDER,WATCH,"Gate",
         "Liv counts the night shift.","One more in than out. Again.",
         "Hire a second watch","The tally runs off the page.","Two lamps guard your pit.",
         {"The last man tolls like brass.","One pair of boots has hooves.","A larva in the ledger spine."}},
        {I_CAVE,ICHOR,BORE,"Crypt",
         "Liv keeps teeth on felt trays.","One bears your initials.",
         "Drill for gold","Your tooth is still warm.","The whole hill bites down.",
         {"Cinder rattles in a molar.","Salt furs a pair of antlers.","Ichor wells up in the silk."}}
    }},
    {"Droz","Every cable gets a brake.","The Board blames the wind.",{
        {I_DOCK,ICHOR,WIRE,"Winch",
         "A drowned pilot still tugs","the Droz signal wire for air.",
         "Reel in the wire","Three pulls. A pause. Three.","A bare hand lets go.",
         {"A bell sounds under the hull.","Antlers ruffle the surface.","The rope is spun from silk."}},
        {I_EXPRESS,CINDER,STILL,"Viaduct",
         "Mme Droz sells tickets","to hear the viaduct sing.",
         "Pay to slow the trains","The pitch rises with weight.","The rivets settle back in.",
         {"A deep note drowns the rest.","The arches sprout antlers.","Wings buffet every pier."}},
        {I_PEAK,SALT,WATCH,"Ropeway",
         "Dust in the drum. The Droz","cable frays like old silk.",
         "Pay the riggers","A broken strand is filed.","They post men at your pit.",
         {"A bell cast from pure Cinder.","Salt falls from a hoof above.","Ichor seeps out of a cocoon."}}
    }},
    {"Vey","The papers print every face.","The paper runs a blank page.",{
        {I_LAB,SALT,SELL,"Plates",
         "In Vey's bath of silver","a vanished shift takes shape.",
         "Sell the negatives","All eyes face the lens.","The pit owner burns them.",
         {"Bell towers rise in the tray.","A stag develops in the bath.","A grey veil of scales falls."}},
        {I_DESK,ICHOR,WRITE_OFF,"Studio",
         "Vey can copy any signature.","Even a banker's discharge.",
         "Forge a debt receipt","His pen copies your pause.","The pen keeps on signing.",
         {"The nib rings against bone.","Antlers grow out of the ink.","A moth settles on the name."}},
        {I_PEAK,CINDER,STILL,"Mirror",
         "Vey hangs a mirror on a pine.","Your face looks out uphill.",
         "Pay him to veil it","Your face mouths a name.","The silk moves as you blink.",
         {"Cinder chimes in the glass.","A stag's face, white as Salt.","Wings drip Ichor on the snow."}}
    }},
    {"Finch","Cages must ride down first.","The cage test stays optional.",{
        {I_SHORE,CINDER,TONIC_CASE,"Reeds",
         "A yellow bird in the reeds.","Soot in its throat like ink.",
         "Buy the bird cure","The bird writes with its feet.","It sings in a man's voice.",
         {"A tiny bell in its throat.","The rushes part for a stag.","Pale wings line the nest."}},
        {I_PIT,ICHOR,BRIBE,"Cages",
         "The gas inspector keeps a","brass canary in his sleeve.",
         "Bribe the inspector","The bird has a winding key.","The inspection lasts a wink.",
         {"Mileposts toll in order.","Hoofprints in the footplate.","Wing dust in the steam valve."}},
        {I_CAVE,SALT,BORE,"Aerie",
         "Hundreds of small cages.","Each with a tiny pit lamp.",
         "Bore for lamp fuel","All the wicks lean inward.","The birds go out at once.",
         {"Only Cinder hums in tune.","Only Salt bears a hoofprint.","Only Ichor draws the wings."}}
    }}
};

typedef struct {
    const Inquiry *file;
    const Stop *here;
    uint8_t band,at[BELTS],published,private;
} Trail;

static uint8_t marked(const uint8_t *bits,uint8_t hex)
{
    return bits[hex>>3]&(1u<<(hex&7u));
}

/* Every stride is coprime to nine, including on deed 0000. Keep the
 * starting position and stride independent of which stop is visited. */
static uint8_t locate(Trail *t,uint8_t hex)
{
    static const uint16_t factor[BELTS]={40503u,25173u,14533u};
    static const uint8_t stride[]={1,2,4,5,7,8,4,7};
    uint8_t start[BELTS],step[BELTS],id=NONE;
    for (uint8_t b=0;b<BELTS;++b) {
        uint16_t k=(R.seed+37u)*factor[b];
        uint8_t index=start[b]=(k>>8)%CASES;
        step[b]=stride[(k^(k>>5))&7u];
        for (uint8_t n=0;n<CASES;++n) {
            if (ground[R.map][b][index]==hex) {
                id=n;
                t->band=b;
                break;
            }
            index+=step[b];
            if (index>=CASES) index-=CASES;
        }
    }
    if (id==NONE) return 0;
    t->file=cases+id;
    t->here=t->file->stop+t->band;
    t->published=t->private=0;
    for (uint8_t b=0;b<BELTS;++b) {
        uint8_t h=t->at[b]=ground[R.map][b][(start[b]+step[b]*id)%CASES];
        if (marked(R.bargain,h)) ++t->private;
        else if (marked(R.found,h)) ++t->published;
    }
    return 1;
}

static uint8_t specialist(const Trail *t,uint8_t *name)
{
    /* The House can draw on a living specialist's professional contacts
     * without moving the officer from an existing appointment. */
    static const uint8_t post[BELTS]={DISTRICT,DEPOT_YARD,HOME_PIT};
    uint8_t best=0;
    for (uint8_t i=0;i<STAFF;++i) {
        const Officer *o=R.officer+i;
        if (!o->hired || o->dead==DEAD || o->trade!=2u-t->band) continue;
        uint8_t rate=campaign_ability(i,post[t->band]);
        if (rate>best) {
            best=rate;
            *name=i+1u;
        }
    }
    return best;
}

static uint8_t fee(const Trail *t,uint8_t bonus)
{
    uint8_t amount=6u+((R.seed^R.home)&3u)+t->published*2u+bonus;
    return amount>65535u-R.cash ? (uint8_t)(65535u-R.cash) : amount;
}

static uint8_t samples(uint8_t good)
{
    uint8_t stock=R.inventory[good];
    return stock<98u ? 2u : stock==98u ? 1u : 0u;
}

static const uint8_t price[]={0,0,10,0,8,5,0,7};
static uint8_t discount(void)
{
    return R.debt<24u ? R.debt : 24u;
}

/* The review and the signature use the same limits. A review cannot
 * stamp a finding, spend a shift, touch the purse or wake a Sleeper. */
#ifdef MINE_HOURS
static uint8_t settle(uint8_t offer,uint8_t sign)
#define REVIEW_COMPLETE() do { if (!sign) return OKAY; } while (0)
#else
static uint8_t settle(uint8_t offer)
#define REVIEW_COMPLETE() ((void)0)
#endif
{
    uint8_t cost=price[offer];
    if (!campaign_enough(cost)) return SHORT_CASH;
    switch (offer) {
    case SELL:
        if (R.cash>65535u-26u || R.heat>252u) return FULL;
        REVIEW_COMPLETE();
        R.act_value=26;
        R.heat+=3;
        break;
    case BORE: case WIRE:
        if (offer==WIRE ? R.inventory[COIL]>=99u : R.cash>65535u-22u) return FULL;
        if (R.crisis) {
            if (R.clock<=3u) return RISK;
            REVIEW_COMPLETE();
            R.clock-=2;
        } else {
            REVIEW_COMPLETE();
            R.agitation=R.agitation>243u ? 255u : R.agitation+12u;
        }
        if (offer==BORE) R.act_value=22;
        else R.act_good=COIL;
        break;
    case BRIBE:
        if (R.leverage>=99) return FULL;
        REVIEW_COMPLETE();
        ++R.leverage;
        break;
    case WRITE_OFF:
        if (!R.debt || !R.creditor) return NOT_READY;
        if (R.heat>251u) return FULL;
        REVIEW_COMPLETE();
        R.debt-=discount();
        if (!R.debt) R.creditor=R.deadline=0;
        R.heat+=4;
        break;
    case WATCH:
        if (R.site[HOME_PIT].patrol>253u) return FULL;
        REVIEW_COMPLETE();
        R.site[HOME_PIT].patrol+=2;
        break;
    case TONIC_CASE:
        if (R.inventory[TONIC]>=99u) return FULL;
        REVIEW_COMPLETE();
        R.act_good=TONIC;
        break;
    case STILL:
        if (R.crisis) {
            if (R.clock>30u) return FULL;
            REVIEW_COMPLETE();
            R.clock+=3;
        } else {
            if (!R.agitation) return NOT_READY;
            REVIEW_COMPLETE();
            R.agitation=R.agitation>18u ? R.agitation-18u : 0;
        }
        break;
    }
    R.act_cost=cost;
    return OKAY;
}
#undef REVIEW_COMPLETE

uint8_t country_search(uint8_t offer) MINE_BANKED
{
    Trail t;
    if (!R.ready || R.ending || R.looking || R.route) return CLOSED;
    if (R.where!=NONE || offer>1 || campaign_at(R.home)!=NONE || !locate(&t,R.home)) return BAD_SITE;
    if (marked(R.found,R.home)) return ALREADY;
    R.act_cost=R.act_value=0;
    R.act_good=NONE;
    if (offer) {
#ifdef MINE_HOURS
        uint8_t result=settle(t.here->offer,1u);
#else
        uint8_t result=settle(t.here->offer);
#endif
        if (result!=OKAY) return result;
        R.bargain[R.home>>3]|=1u<<(R.home&7u);
        if (R.act_good!=NONE) ++R.inventory[R.act_good];
    } else {
        uint8_t hand;
        R.act_value=fee(&t,specialist(&t,&hand));
        R.act_good=t.here->ore;
        R.inventory[R.act_good]+=samples(R.act_good);
        if (R.insight<9u) ++R.insight;
        if (t.published==2u && R.leverage<99u) ++R.leverage;
    }
    R.found[R.home>>3]|=1u<<(R.home&7u);
    campaign_pay(R.act_cost);
    campaign_gain(R.act_value);
    campaign_record(EV_FOUND,R.home,R.act_value);
    return campaign_next();
}

static void heading(uint8_t y,const Trail *t)
{
    row(y,t->file->name);
    add(y,"    ");
    add(y,t->here->name);
}

void country_label(uint8_t y,uint8_t hex) MINE_BANKED
{
    Trail t;
    if (!locate(&t,hex)) { row(y,"Wild country"); return; }
    heading(y,&t);
    add(y,"    ");
    if (marked(R.found,hex)) add(y,marked(R.bargain,hex) ? "Private" : "Filed");
    else add(y,wares[t.here->ore]);
}

static void terms(uint8_t offer)
{
    switch (offer) {
    case SELL: hint(13,"   +$26    Heat +3"); break;
    case BORE: case WIRE:
        hint(13,offer==BORE ? "   +$22" : "   +1 " WARE_COIL);
        add(13,R.crisis ? "    Clock -2 more" : "    Tremors +12");
        break;
    case BRIBE: hint(13,"   $10 for 1 leverage"); break;
    case WRITE_OFF:
        if (R.debt) {
            hint(13,"   Erase "); money(13,discount()); add(13," debt   Heat +4");
        } else hint(13,"   Needs a city loan");
        break;
    case WATCH: hint(13,"   $8 for 2 first pit patrols"); break;
    case TONIC_CASE: hint(13,"   $5 for 1 " WARE_TONIC); break;
    case STILL:
        hint(13,R.crisis ? "   $7 for 3 shifts on clock" : "   $7   Calm up to 18 tremors");
        break;
    }
}

static void open_case(const Trail *t)
{
    const Stop *s=t->here;
    uint8_t hand=0,bonus=specialist(t,&hand),units=samples(s->ore);
    row(7,s->first);
    row(8,s->second);
    if (hand) {
        gold(9,person(hand)); add(9,"   Fee +"); money(9,bonus);
    } else {
        gold(9,agents[2u-t->band]); add(9," officers boost fees");
    }
    if (t->private) hint(10,"Private deal voids case bonus.");
    else {
        hint(10,"File all 3 for leverage    "); num(10,t->published); add(10,"/3");
    }
    timed_order(11,ACT_SURVEY,0,"File    "); money(11,fee(t,bonus));
    if (units) { add(11,"   "); num(11,units); add(11," "); add(11,wares[s->ore]); }
    if (R.insight<9u) add(11,"   1 note");
    timed_order(12,ACT_SURVEY,1,s->proposal);
    terms(s->offer);
    option(14,PG_WORLD,0,"Regional map");
    option(15,OP_TOWN,0,"Return to Saint Orra");
    option(16,PG_SHIFT,0,"Run the works");
    footer(R.crisis && R.clock==1 ? "Last shift before Orra falls" : "One shift   B Back   Sel House");
}

#ifdef MINE_HOURS
void country_review(void) MINE_BANKED
{
    Trail t;
    if (!locate(&t,R.home) || marked(R.found,R.home)) {
        gold(6,"No open inquiry here.");
        option(16,OP_BACK,0,"Return");
        return;
    }
    const Stop *s=t.here;
    uint8_t deal=U.arg,offer=s->offer;
    uint8_t result=deal ? settle(offer,0u) : OKAY;
    art(s->image,5,0);
    heading(5,&t);
    U.style[5]=3;
    status_line(6);
    if (deal) {
        gold(8,s->proposal);
        row(9,"No filing fee or samples.");
        row(10,"No bonus for the full inquiry.");
        terms(offer);
        if (result!=OKAY) {
            if (result==SHORT_CASH) gold(14,"Not enough House cash.");
            else if (result==RISK) gold(14,"Needs at least 4 shifts left.");
            else if (result==NOT_READY)
                gold(14,offer==STILL ? "No Tremors to calm." : "No city debt to clear.");
            else if (offer==STILL) gold(14,"Wait until 30 shifts remain.");
            else gold(14,"Already at the limit.");
            option(16,OP_BACK,0,"Return to both offers");
            return;
        }
    } else {
        uint8_t hand=0;
        gold(8,"File for the public inquiry");
        row(9,"Fee to House   "); money(9,fee(&t,specialist(&t,&hand)));
        caption(10,"Samples   ",samples(s->ore)); add(10," "); add(10,wares[s->ore]);
        if (R.insight<9u) add(10,"   1 note");
        if (t.published==2u && R.leverage<99u) gold(11,"Third filing   +1 leverage");
        hint(13,"The private offer will close.");
    }
    if (R.crisis) {
        uint8_t cost=deal && (offer==BORE || offer==WIRE) ? 3u : 1u;
        uint8_t gain=deal && offer==STILL ? 3u : 0u;
        if (R.clock<=cost && !gain) gold(14,"Last shift. Orra will fall.");
        else {
            caption(14,cost==3u ? "3 shifts    " : "1 shift    ",R.clock+gain-cost);
            add(14," left after signing");
        }
    } else hint(14,"Time    1 shift");
    option(16,OP_ACCEPT,0,"Sign");
}
#endif

static void outcome(const Trail *t,uint8_t receipt)
{
    uint8_t deal=marked(R.bargain,R.home);
    row(7,deal ? t->here->private_end : t->here->public_end);
    row(8,t->here->trace[R.sleeper]);
    if (t->private+t->published==BELTS)
        gold(9,t->private ? t->file->withheld : t->file->published);
    else gold(9,deal ? "Private arrangement" : "Filed for public inquiry");
    if (!deal) {
        uint8_t ore=t->here->ore;
        row(10,wares[ore]); add(10," x"); num(10,R.inventory[ore]);
        add(10,"   Notes "); num(10,R.insight);
    } else {
        switch (t->here->offer) {
        case WRITE_OFF: row(10,"City debt   "); money(10,R.debt); break;
        case WATCH: caption(10,"First pit patrols   ",R.site[HOME_PIT].patrol); break;
        case TONIC_CASE: caption(10,WARE_TONIC " held   ",R.inventory[TONIC]); break;
        case WIRE: caption(10,WARE_COIL "s held   ",R.inventory[COIL]); break;
        default: caption(10,"Tremors   ",R.agitation); break;
        }
    }
    /* The desk is accessible above a receipt. Its orders can replace
     * act_value, so use the recorded transaction on returning here. */
    if (receipt) {
        uint8_t cost=deal ? price[t->here->offer] : 0;
        for (uint8_t i=0;i<R.notices;++i) {
            const Chronicle *event=R.log+i;
            if (event->kind!=EV_FOUND || event->ref!=R.home) continue;
            if (cost || event->value) {
                add(10,cost ? "   -" : "   +");
                money(10,cost ? cost : event->value);
            }
            break;
        }
    }
    caption(11,"Leverage   ",R.leverage); add(11,"   Heat   "); num(11,R.heat);
    uint8_t y=13;
    for (uint8_t b=0;b<BELTS;++b) {
        if (b==t->band) continue;
        uint8_t h=t->at[b];
        if (marked(R.found,h)) row(y,marked(R.bargain,h) ? "Private    " : "Filed    ");
        else option(y,PG_RIDE,h,"Follow    ");
        add(y,t->file->stop[b].name);
        ++y;
    }
    if (receipt) option(15,OP_BACK,0,"Continue");
    else option(15,OP_TOWN,0,"Return to Saint Orra");
    option(16,PG_WORLD,0,"Regional map");
}

static void visit(uint8_t receipt)
{
    Trail t;
    if (!locate(&t,R.home)) {
        art(I_SHORE,5,"WILD COUNTRY");
        option(15,PG_WORLD,0,"Regional map");
        return;
    }
    art(t.here->image,5,0);
    heading(5,&t);
    U.style[5]=3;
    status_line(6);
    if (marked(R.found,R.home)) outcome(&t,receipt);
    else open_case(&t);
}

void country_page(void) MINE_BANKED
{
    visit(0);
}

void country_news(void) MINE_BANKED
{
    visit(1);
}
