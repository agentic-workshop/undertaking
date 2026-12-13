#include "house.h"
#ifdef MINE_CAMPAIGN
#include "campaign.h"
#include "score.h"
#include "controls.h"
#include "tutorial.h"
#endif
#include "face.h"
#include "hal.h"
#include "game.h"
#include "sim.h"
#include "ui.h"
#include <string.h>

__at (0xda40) HouseVideo house_video;
typedef char HouseScratchFits[sizeof(HouseVideo) <= 0x200u ? 1 : -1];

#define v house_video
enum { ETCH = 1, GOLD, PAPER };
enum { INK_FIRST = 96, ART_TOWN = 1, ART_RIDER, ART_BANK, ART_CLUB, ART_MASTER, ART_WELL, ART_BOOK };

#include "letterpress.h"

/* The lower page is double buffered over the spare portrait slots. The
 * dividing rule and button legend stay put. The long ledger uses both
 * banks as one page. IDs are signed on the hardware. */
static uint8_t text_slot(uint8_t row)
{
    if (row < 10u) return row * 20u;
    if (v.alternate && row < 12u) return 216u + (row - 10u) * 20u;
    if (v.alternate && row < 17u && row != 14u)
        return (row - (row < 14u ? 12u : 13u)) * 20u;
    return INK_FIRST + (row - 10u) * 20u;
}

static uint8_t text_bank(uint8_t row)
{
    return row >= (v.alternate ? 12u : 10u);
}

static void flush(uint8_t row)
{
    hal_zoom_bg_pattern(text_bank(row), text_slot(row), 20, v.line);
    memset(v.line, 0, sizeof v.line);
}

static void heading(uint8_t row, const char *title)
{
    uint8_t x = (160u - measure(title)) >> 1;
    if (x < 6u || x >= 80u) { v.invalid = 3; return; }
    print(x, title, GOLD);
    for (uint8_t i=3u; i+6u<x; ++i) {
        ink(i,3,ETCH); ink(159u-i,3,ETCH);
        if (i >= 6u && i < 13u) { ink(i,3,GOLD); ink(159u-i,3,GOLD); }
    }
    for (uint8_t side=0;side<2;++side) {
        uint8_t tip = side ? 159u-(x-5u) : x-5u;
        ink(tip,2,GOLD); ink(tip-1u,3,GOLD); ink(tip+1u,3,GOLD); ink(tip,4,GOLD);
    }
    flush(row);
}

static void pair(uint8_t row, const char *left, const char *right)
{
    uint8_t x = 154u-measure(right);
    if (measure(left)+9u > x) v.invalid = 2u;
    print(6,left,PAPER);
    print(x,right,GOLD);
    flush(row);
}

static const char *number(uint16_t amount, char prefix)
{
    char *p = v.text + sizeof v.text - 1u;
    *p = 0;
    do {
        *--p = '0' + amount % 10u;
        amount /= 10u;
    } while (amount);
    if (prefix) *--p = prefix;
    return p;
}

#define money(n) number((n),'$')

static const char *const places[] = { "Exchange Bank", "Cinder Club", "Pit Station", "Saint's Well" };
static void site_panel(void)
{
    pair(15,places[house.site],money(house.book.till));
#ifdef MINE_CAMPAIGN
    if (house.loan && house.site != DEPOT) pair(17,"+ Move  B Station","Select  Ledger");
    else
#endif
    pair(17,house.site == DEPOT ? "+ Move  A Ride" : "+ Move  A Enter","Select  Ledger");
}

static void town_panel(void)
{
    heading(14, "SAINT ORRA");
    site_panel();
    if (house.condition == NEWS_RECEIVED)
        pair(16,house.loan ? "Fitting due" : "Lift repair",money(sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y)));
    else if (house.book.belt == BELT_REPORTED) pair(16,"Last dispatch","Belt torn");
    else pair(16,"Last dispatch",house.book.lift ? "Lift running" : "Lift stopped");
}

static void rule(uint8_t row)
{
    for (uint8_t x=5; x<155; ++x) {
        if (x<73 || x>86) ink(x,3,ETCH);
        if (x<9 || x>150) ink(x,3,GOLD);
    }
    for (uint8_t n=0; n<4; ++n) {
        ink(76+n,3-n,GOLD); ink(76+n,3+n,GOLD);
        ink(83-n,3-n,GOLD); ink(83-n,3+n,GOLD);
    }
    ink(79,3,PAPER); ink(80,3,PAPER);
    flush(row);
}

static void choices(const char *first, const char *second, const char *third)
{
    v.focus = 15u;
    v.choices = 1u + (second != 0) + (third != 0);
    if (v.choices != house_choices()) v.invalid = 4;
    rule(14);
    print(14,first,PAPER);
    flush(15);
    if (second) print(14,second,PAPER);
    flush(16);
    if (third) {
        print(14,third,PAPER);
        if (house.page == H_BOOK) print(115,"B Back",GOLD);
    }
    else if (house.page == H_DISPATCH || house.page == H_FOLLOWUP) {
        uint16_t sent = house.page == H_DISPATCH ? house.incident : house.belt_sent;
        print(6,"Sent",GOLD);
        print(32,number(sent,'T'),PAPER);
        print(76,"Arrived",GOLD);
        print(116,number((uint16_t)(sent+house.delay),'T'),PAPER);
    } else print(74,"A  Pick   B  Back",GOLD);
    flush(17);
}

static void say(const char *name, const char *one, const char *two, const char *three)
{
    heading(10,name);
    print(6,one,PAPER); flush(11);
    print(6,two,PAPER); flush(12);
    if (three) { print(6,three,PAPER); flush(13); }
}

static const char *const contracts[] = { "No note", "Repair note", "Growth note", "Club note", "Tithe" };
static const char *const names[] = { "LADY VALE", "MR BELL", "INEZ SHAW", "THE BENEFICIARY" };

static void ledger(void)
{
    heading(0,"HOUSE LEDGER");
    pair(1,house.away ? "Last known till" : "Mine till",money(house.book.till));
    if (house.condition == NEWS_RECEIVED)
        pair(2,house.drum ? "Drum and fitting" : "Fitting only",money(sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y)));
    else pair(2,house.away ? "Last lift report" : "Lift",house.book.lift ? "Running" : "Stopped");
#ifdef MINE_CAMPAIGN
    if (house.condition < NEWS_RECEIVED) pair(3,"Clock","Paused here");
    else if (!house.loan) pair(3,"Pit idle","No wages");
    else if (house.away) pair(3,"B on map","Pit Station");
    else pair(3,"A at lift","Fit drum");
#else
    pair(3,"Superintendent",house.foreman ? "I. Shaw" : "Vacant");
#endif
    if (house.condition < NEWS_RECEIVED) pair(4,"Rider's journey",number(house.delay,'T'));
    else if ((uint16_t)(house.report - house.incident) == house.delay) pair(4,"Dispatch lag",number(house.delay,'T'));
    else pair(4,"Report","In person");
#ifdef MINE_CAMPAIGN
    if (!house.loan) {
        /* Keep the old page while the quote is still on the road. */
        if (house.condition < NEWS_RECEIVED) {
            heading(5,"SAINT ORRA");
            pair(6,"Wait for the rider","On town map");
            pair(7,"B on map","Pit Station");
        } else {
            heading(5,"FIND CREDIT");
            pair(6,"Drum from advance",money(house.drum));
            pair(7,"Fitting at mine",money(sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y)-house.drum));
        }
        pair(8,"Up from station","Bank");
        pair(9,"Across the street","Club or well");
    } else
#endif
    {
        heading(5,"OBLIGATIONS");
        pair(6,"Contract",contracts[house.loan]);
        pair(7,"Advanced",money(house_principal(house.loan)));
        pair(8,"Collected",money(house.book.paid));
        if (house.loan == TITHES) pair(9,"Loads owed",number(house.book.balance,0));
        else pair(9,"Balance",money(house.book.balance));
    }
    heading(10,"CORRESPONDENCE");
    if (house.book.audit == AUDIT_CALLED) pair(11,"No new drill","Fee $40");
    else if (house.book.audit == AUDIT_CLEAR) pair(11,"Site audit","Passed");
    else if (house.loan == GROWTH_NOTE) pair(11,"Declared","New drill");
    else if (house.condition >= NEWS_RECEIVED) pair(11,"Lift broke",number(house.incident,'T'));
    else pair(11,"Lease","Registered");
    if (house.book.belt == BELT_HANDLED) pair(12,"Belt fixed","By Shaw");
    else if (house.book.belt == BELT_REPAIRED) pair(12,"Boiler belt","Repaired");
    else if (house.book.belt == BELT_REPORTED) pair(12,"Boiler belt","Reported");
    else if (house.loan == GROWTH_NOTE) pair(12,"Original terms",money(house_due(house.loan)));
    else if (house.condition >= NEWS_RECEIVED) pair(12,"Word received",number(house.report,'T'));
    else pair(12,"Last report","All clear");
    if (house.foreman) pair(13,"Shaw's authority","Up to $6");
#ifdef MINE_CAMPAIGN
    else if (house.loan && house.condition != WORKING) pair(13,"Drum paid",money(house_drum_bill()));
#else
    else if (house.loan && house.condition != WORKING) pair(13,"Drum paid","$52");
#endif
    else if (house.loan && !house.book.balance) pair(13,"Claim","Settled");
    else if (house.loan) pair(13,"Per sale",house.loan == TITHES ? "All" : house.loan == CLUB_NOTE ? "One half" : "One quarter");
    else pair(13,"Credit",house.market == 0u ? "Steady" : house.market == 1u ? "Easy" : "Tight");
#ifdef MINE_CAMPAIGN
    if (house.away) choices("Ask at Pit Station","Back to town map",0);
    else choices("Ride to town",house.condition == NEWS_RECEIVED ? "Inspect the lift" : "Back to work",0);
#else
    if (house.away) choices("Pit Station","Return to town",0);
    else {
        const char *last = house_has_note() ? "Pay off note" : "Back to work";
        if (house_choices()==3u) choices("Ride to town","Appoint Shaw",last);
        else choices("Ride to town",last,0);
    }
#endif
}

static void bargain(void)
{
    heading(10,contracts[house.offer]);
#ifdef MINE_CAMPAIGN
    if (house.offer == GROWTH_NOTE) {
        /* Keep both amounts on one line so the audit terms precede signing. */
        print(47,money(house_principal(house.offer)),GOLD);
        print(115,"Due",PAPER);
        pair(11,"Advance",money(house_due(house.offer)));
        pair(12,"1/4 per sale","May audit on sale 2");
        pair(13,"No new drill at audit","+$40 due");
    } else
#endif
    {
        pair(11,"Advance",money(house_principal(house.offer)));
        if (house.offer == TITHES) {
            pair(12,"Your price","3 whole loads");
            pair(13,"First claim","All proceeds");
        } else {
            pair(12,"Total due",money(house_due(house.offer)));
#ifndef MINE_CAMPAIGN
            if (house.offer == GROWTH_NOTE) pair(13,"1/4 of sales","May audit");
            else
#endif
            pair(13,"Per sale",house.offer == CLUB_NOTE ? "One half" : "One quarter");
        }
    }
    choices(house.offer == TITHES ? "Give my word" : "Sign the note","Reconsider",0);
}

static void encounter(void)
{
    const char *name=names[house.site];
    if (house.loan && !house.book.balance) {
        if (house.site == BANK) say(name,"Your account is clear.","One day you may sit on","this side of the desk.");
        else if (house.site == CLUB) say(name,"Your word's worth more","than the pit now. That","can be arranged, too.");
        else say(name,"The debt is paid. Why","do you still hear us?","");
    } else if (house.loan) {
        if (house.site == BANK) say(name,"The register is closed.","One lien on a pit is enough.","");
        else if (house.site == CLUB) say(name,"Already spoken for?","Pity. I liked your nerve.","");
        else say(name,"Something has your name.","I can taste the ink.","");
    } else if (house.site == BANK) {
#ifdef MINE_CAMPAIGN
        say(name,"We buy by the truckload.","Wait in the square for","word from the pit.");
#else
        say(name,"We buy by the truckload.","If your pit needs capital,","come to me first.");
#endif
    }
    else if (house.site == CLUB) say(name,"Father came here with a","revolver and a good name.","The name went first.");
    else say(name,"The ground knows your name.","When the cable sings,","come back to me.");
    choices("Step outside",0,0);
}

#ifdef MINE_CAMPAIGN
static void drum_quote(void)
{
    uint8_t total = sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y);
    print(34,money(house.drum),GOLD);
    print(58,"+ fitting",PAPER);
    print(97,money(total-house.drum),GOLD);
    print(123,"=",PAPER);
    pair(13,"Drum",money(total));
}
#endif

static void dialogue(void)
{
    switch (house.page) {
    case H_DEED:
        say("INEZ SHAW","Ten years' wages for a pit.","Pell's on the lift. Go find","a buyer in Saint Orra.");
        choices("Ride to Saint Orra","Stay and work the pit",0);
        break;
    case H_DISPATCH:
        say("INEZ SHAW","Drum burst. Pell lost a hand.","I rode all night to tell you.",0);
#ifdef MINE_CAMPAIGN
        drum_quote();
        choices("A  Find a lender in town",0,0);
#else
        pair(13,"Drum and fitting",money(sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y)));
        choices("Find money in town",0,0);
#endif
        break;
    case H_AT_MINE:
#ifdef MINE_CAMPAIGN
        if (house.incident == house.report)
            say("INEZ SHAW","The drum burst. Get a rag.","Pell's lost a hand.",0);
        else
            say("INEZ SHAW","You beat the rider. Drum","burst. Pell lost a hand.",0);
        drum_quote();
        choices("Ride for credit","Inspect the lift",0);
#else
        say("INEZ SHAW","You beat the rider home.","The lift drum burst. Pell","lost a hand.");
        choices("Back to town","Inspect the lift",0);
#endif
        break;
    case H_TELLER:
        say(names[BANK],"One line in my register.","What shall I say you need","the money for?");
        choices("Replace a broken lift.","Install another drill.",0);
        break;
    case H_BROKER:
        say(names[CLUB],"I take my cut where the","ore leaves the yard. No","questions, no inspectors.");
        choices("Name your price.","Walk away",0);
        break;
    case H_SHRINE:
        say(names[WELL],"We heard the cable sing.","Bring us the first fruits","of what you bury men for.");
        choices("What will it cost?","Leave the well",0);
        break;
    case H_OFFER: bargain(); break;
    case H_SIGNED:
        heading(10,"THE DRUM IS YOURS");
#ifdef MINE_CAMPAIGN
        pair(11,"Supplier paid",money(house_drum_bill()));
#else
        pair(11,"Supplier paid","$52");
#endif
        pair(12,"Known till",money(house.book.till));
#ifdef MINE_CAMPAIGN
        pair(13,"A to fix lift","Then B opens House");
#else
        pair(13,"A at lift","Repair");
#endif
        choices("Return to the mine","Stay in town",0);
        break;
    case H_BOOK: ledger(); break;
    case H_PAYOFF:
        heading(10,"SETTLE THE NOTE");
        pair(11,"Balance due",money(house.balance));
        pair(12,"Available",money(sim_investment_cash()));
        if (house_choices() == 1u) {
            pair(13,"Short by",money(house.balance-sim_investment_cash()));
            choices("Keep paying on sales",0,0);
        } else {
            pair(13,"Till after",money(house.book.till-house.balance));
            choices("Pay in full","Keep paying on sales",0);
        }
        break;
    case H_ENCOUNTER: encounter(); break;
    case H_RETURN:
        if (house.condition == NEWS_RECEIVED && house.drum && house.book.till < sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y))
            say("HERR KESSEL","Still short of the bill.","Try the bank, the club","or the old well.");
        else if (house.condition < NEWS_RECEIVED)
            say("HERR KESSEL","Bank up the steps. Club","across the street. The well?","I won't speak of the well.");
        else if (house.condition == NEWS_RECEIVED && house.loan)
            say("HERR KESSEL","Your drum's in the brake","van. Get a fitter at the","lift when we arrive.");
        else say("HERR KESSEL","Last call for the pit.","Mind the step. It's a long","way down.");
        choices("Return to the mine","Stay in town",0);
        break;
    case H_FOREMAN:
        say("INEZ SHAW","Eight dollars up front.","I'll handle bills up to $6","if there's cash to spare.");
        if (house_choices() == 1u) choices("Need $8 above reserve",0,0);
        else choices("Appoint Shaw for $8","Not yet",0);
        break;
    case H_FOLLOWUP:
        say("INEZ SHAW","Boiler belt's torn. The","crew needs you. Check the","boiler left of the lift.");
        choices("Read and file",0,0);
        break;
    }
}

// Four corners occupy only two objects on any scanline. A dark outside
// stroke keeps the reticle legible on lit windows as well as dark doors.
static const uint16_t enamel[] = {0,0x1022,0x36ff,0x6bff};
static const uint16_t leather[] = {0,0x1022,0x2116,0x475f};
static const uint16_t dust[] = {0,0x2974,0x2e1e,0x475f};
static const uint8_t marks[] = {
    0xfe,0, 0x82,0x7c, 0xba,0x44, 0xa0,0x40, 0xa0,0x40, 0xa0,0x40, 0xe0,0, 0,0,
    0x60,0, 0xd0,0x60, 0xe8,0x70, 0xf4,0x78, 0xe8,0x70, 0xd0,0x60, 0x60,0, 0,0
};

#ifdef MINE_CAMPAIGN
/* The title and the pause menu can open the Field Codex without ever
 * visiting Saint Orra. Both must install the same door and line marks. */
void house_marks(void) MINE_BANKED
{
    hal_load_obj(2,marks);
}
#endif

static void point(void)
{
    if (house.page == H_TOWN) {
        static const uint8_t xs[] = {31,129,34,131}, ys[] = {44,48,89,82};
        uint8_t x=xs[house.site], y=ys[house.site], r=10u+((v.frame>>5)&1u);
        if (house.ward & 1u) x = 159u - x;
        hal_sprite(0,x+8u-r,y+16u-r,0,0);
        hal_sprite(1,x+r,y+16u-r,0,0x20);
        hal_sprite(2,x+8u-r,y+8u+r,0,0x40);
        hal_sprite(3,x+r,y+8u+r,0,0x60);
    } else if (v.choices) {
        hal_sprite(0,11u,16u+8u*(v.focus+house.cursor),1u,0u);
    }
}

static void street_object(uint8_t i, uint8_t x, uint8_t y, uint8_t tile, uint8_t style)
{
    if (house.ward & 1u) {
        x = 152u - x;
        style ^= 0x20u;
    }
    hal_sprite(i,8u+x,16u+y,tile,style);
}

static void street(void)
{
    /* Descent along the steps, a pause on the platform, then back up.
     * Touch down one stair at a time, with one pixel of heel lift. */
    uint8_t half = v.frame & 127u;
    uint8_t stride = half < 96u ? half : 96u;
    uint8_t facing = (v.frame & 128u) ? 0x21u : 1u;
    uint8_t step = (v.frame & 128u) ? 12u - (stride >> 3) : stride >> 3;
    uint8_t x = 74u + (step >> 1);
    uint8_t y = 44u + step*3u;
    uint8_t foot = 3u;
    if (stride & 4u) {
        --y;
        foot += (step & 1u) + 1u;
    }
    street_object(4,x,y,2u,facing);
    street_object(5,x,y+8u,foot,facing);
    for (uint8_t i=0;i<3u;++i) {
        uint8_t p = (v.frame + i*43u) & 127u;
        street_object(6u+i,144u-p,90u-i*19u-((p>>3)&3u),6u+((p>>4)%3u),2u);
    }
    if (!(house.ward & 2u)) {
        static const uint8_t sag[] = {0,2,3,4,5,5,5,5,4,3,2,1,0};
        uint8_t u = half < 96u ? half >> 3 : 12u;
        if (v.frame & 128u) u=12u-u;
        street_object(9,63u+u*2u,16u+sag[u],9u,1u);
    }
}

static void animation(void)
{
    uint8_t mask;
    if (v.art == ART_TOWN || v.art == ART_WELL)
        mask = ((v.frame & 8u) ? 1u : 0u) | ((v.frame & 16u) ? 2u : 0u) | ((v.frame & 32u) ? 4u : 0u);
    else if (v.art == ART_BOOK) mask = 0;
    else {
        /* A short blink followed by an irregular pair of syllables. */
        mask = (v.frame >= 93u && v.frame < 100u) || (v.frame >= 203u && v.frame < 208u) ? 1u : 0u;
        if (house.page != H_OFFER && house.page != H_SIGNED &&
            ((v.frame >= 10u && v.frame < 18u) || (v.frame >= 23u && v.frame < 30u) ||
             (v.frame >= 39u && v.frame < 50u) || (v.frame >= 61u && v.frame < 67u))) mask |= 2u;
        if (v.art == ART_MASTER && (v.frame & 16u)) mask |= 4u;
    }
    if (mask != v.mask) {
        for (uint8_t i=0; i<v.count; ++i) {
            const HousePatch *p = &v.patch[i];
            if ((mask ^ v.mask) & p->group)
                hal_window_row(p->x,p->y,1,(mask & p->group) ? &p->alt : &p->base,0);
        }
        v.mask = mask;
    }
    if (!(v.frame & 31u)) point();
    if (v.art == ART_TOWN && !(v.frame & 1u)) street();
    ++v.frame;
}

static uint8_t illustration(void)
{
    static const uint8_t site_art[] = {ART_BANK,ART_CLUB,ART_RIDER,ART_WELL};
    switch (house.page) {
    case H_TOWN: return ART_TOWN;
    case H_RETURN: return ART_MASTER;
    case H_BOOK: return ART_BOOK;
    case H_OFFER: case H_SIGNED: case H_ENCOUNTER:
    case H_BROKER: case H_TELLER: case H_SHRINE: return site_art[house.site];
    default: return ART_RIDER;
    }
}

static void text_map(uint8_t first, uint8_t repeat)
{
    static const uint8_t palette[] = {8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8};
    static const uint8_t blank[20] = {0};
    uint8_t ids[20];
    for (uint8_t y=first; y<18u; ++y) {
        if (repeat && (y == 14u || y == 17u)) continue;
        uint8_t tile = text_slot(y);
        for (uint8_t x=0; x<20u; ++x) ids[x]=tile++;
        hal_window_row(0,y,20,ids,text_bank(y) ? palette : blank);
    }
}

/* The map beneath the window belongs to the field camera. It can hold a
 * dark interleaf while its replacement illustration is uploaded. Turning
 * the LCD off here would flash white on every visit. */
static void interleaf(void)
{
    static const uint16_t dark[32] = {
        4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,
        4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130,4130
    };
    static const uint8_t paper[16] = {0};
    static const uint8_t tiles[20] = {95,95,95,95,95,95,95,95,95,95,95,95,95,95,95,95,95,95,95,95};
    static const uint8_t attrs[20] = {8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8};
    hal_sky_disable();
    hal_vsync();
    hal_show_objects(0u);
    hal_bg_palettes(8u,dark);
    hal_view(0,144,0);
    hal_vsync();
    for (uint8_t i=0;i!=40u;++i) hal_hide_sprite(i);
    hal_obj_palette(0,enamel);
    hal_obj_palette(1,leather);
    hal_obj_palette(2,dust);
    hal_load_obj(2,marks);
    hal_extra_obj(2u,8u,street_objects);
    hal_zoom_bg_pattern(1u,87u,8u,house_seal);
    hal_zoom_bg_pattern(1u,95u,1u,paper);
    for (uint8_t y=0;y<18u;++y) hal_bg_row(0,y,20,tiles,attrs);
    static const uint8_t seal[] = {87,88,89,90,91,92,93,94};
    hal_bg_row(8u,8u,4u,seal,attrs);
    hal_bg_row(8u,9u,4u,seal+4,attrs);
    hal_bg_palettes(1u,house_brass);
}

static void draw(void)
{
    uint8_t art = illustration();
    v.ready = 0;
    if (v.art == ART_TOWN) house.street_frame = v.frame;
    v.frame = art == ART_TOWN ? house.street_frame : 0;
    v.choices = 0;
    if (v.art == art && art >= ART_RIDER && art <= ART_WELL) {
        v.alternate ^= 1u;
        v.mask = 0xffu;
        hal_hide_sprite(0);
        dialogue();
        hal_vsync();
        text_map(10u,1u);
        point();
        v.ready = 1u;
        return;
    }
    if (!v.art) interleaf();
    else {
        hal_view(0,144,0);
        for (uint8_t i=0; i<10u; ++i) hal_hide_sprite(i);
        hal_vsync();
    }
    v.art = art;
    v.mask = v.alternate = 0u;
    switch (v.art) {
    case ART_BOOK:
        v.count=0;
        hal_bg_palettes(1u,house_brass);
        break;
    case ART_TOWN:
        if (house.ward & 2u) load_foundry();
        else load_orra();
        break;
    case ART_BANK: load_director(); break;
    case ART_CLUB: load_broker(); break;
    case ART_MASTER: load_master(); break;
    case ART_WELL: load_veil(); break;
    default: load_rider(); break;
    }
    text_map(art == ART_TOWN ? 14u : art == ART_BOOK ? 0u : 10u,0u);
    if (v.art == ART_TOWN) { town_panel(); street(); }
    else dialogue();
    point();
    hal_show_objects(1u);
    hal_view(0,0,0);
    v.ready = 1u;
}

void house_play(void) MINE_BANKED
{
    uint8_t previous = hal_pad(), timer = 0;
    v.invalid = v.art = v.ready = 0;
    memset(v.line,0,sizeof v.line);
#ifdef MINE_CAMPAIGN
    if (house.page == H_AT_MINE) ui_find_lift();
    if (house.page == H_CAMPAIGN) {
        campaign_bank(BOOK_BANK,0);
        v.ready = v.art = v.invalid = 0;
        interleaf();
        campaign_play();
        guide_open = house.page == H_DEED ? R.tutor[0] : 0;
        campaign_bank(FIELD_BANK,0);
        v.ready = v.art = 0;
        memset(v.line,0,sizeof v.line);
    }
    if (guide_open) {
        if (house.page == H_TUTOR) interleaf();
        if (tutorial_opening()) previous = hal_pad();
    }
    if (!house.page) {
        house_resume_view();
        return;
    }
#endif
    draw();
    while (house.page) {
        hal_vsync();
        animation();
#ifdef MINE_CAMPAIGN
        score_opening();
#endif
        uint8_t pad = hal_pad(), pressed = pad & (uint8_t)~previous;
        uint8_t page = house.page, site = house.site, row = house.cursor;
        previous = pad;
        if (pressed) house_act(pressed);
        if (page == H_TOWN && house.page == H_TOWN && ++timer == MINE_FRAMES_PER_TICK) {
            timer=0;
            house_tick();
        }
#ifdef MINE_CAMPAIGN
        if (guide_open && page != house.page && tutorial_opening()) previous = hal_pad();
#endif
        if (!house.page) break;
        if (page != house.page) draw();
        else if (site != house.site) {
            point();
            site_panel();
        } else if (row != house.cursor) point();
    }
    v.ready = 0;
    house_resume_view();
}
