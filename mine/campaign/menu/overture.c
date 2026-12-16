#include <string.h>
#include "menu/overture.h"
#include "hours/shift_dial.h"
#include "sim.h"
#include "face.h"

#define v house_video
enum { ETCH = 1, GOLD, PAPER };
#include "letterpress.h"

static void center(const char *s, uint8_t edge, uint8_t color)
{
    uint8_t width = measure(s);
    if (width > edge) { v.invalid = 1; return; }
    print((edge+1u-width)/2u,s,color);
}

static void overture_heading(uint8_t row, const char *title)
{
    uint8_t edge = row < 3u ? 133u : 159u;
    uint8_t x = (edge+1u-measure(title))/2u;
    if (x < 6u || x >= 80u) { v.invalid = 3; return; }
    print(x,title,GOLD);
    for (uint8_t i=4u; i+6u<x; ++i) {
        ink(i,3,ETCH);
        ink(edge-i,3,ETCH);
    }
    for (uint8_t side=0; side<2u; ++side) {
        uint8_t tip = side ? edge-x+5u : x-5u;
        ink(tip,2,GOLD); ink(tip-1u,3,GOLD); ink(tip+1u,3,GOLD); ink(tip,4,GOLD);
    }
    house_ink(row);
}

static void overture_pair(uint8_t row, const char *left, const char *right)
{
    uint8_t x = (row < 3u ? 132u : 154u)-measure(right);
    if (measure(left)+9u > x) v.invalid = 2;
    print(6u,left,PAPER);
    print(x,right,GOLD);
    house_ink(row);
}

static const char *overture_number(uint16_t amount, char prefix)
{
    char *p = v.text+sizeof v.text-1u;
    *p = 0;
    do {
        *--p = '0'+amount%10u;
        amount /= 10u;
    } while (amount);
    if (prefix) *--p = prefix;
    return p;
}

static void overture_say(const char *name, const char *one, const char *two, const char *three)
{
    overture_heading(10u,name);
    print(6u,one,PAPER); house_ink(11u);
    print(6u,two,PAPER); house_ink(12u);
    if (three) print(6u,three,PAPER);
    house_ink(13u);
}

static void command(const char *label, const char *value, uint8_t selected)
{
    /* The painter lives in the viewer bank and reads this caption in RAM. */
    char text[40];
    strcpy(text,label);
    house_button_price(text,value,selected);
}

static void choice_row(uint8_t row)
{
    if (v.button[row]) command(v.button[row],0,row==house.cursor);
    house_ink(15u+row);
}

static void offer_payment(void)
{
    uint8_t net = house_principal(house.offer)-house.drum;
    uint16_t till = house.book.till;
    uint16_t after = till > 65535u-net ? 65535u : till+net;
    const char *supplier = "Supplier now";
    const char *remaining = "Till left";
    print(6u,supplier,PAPER);
    print(9u+measure(supplier),overture_number(house.drum,'$'),GOLD);
    const char *value = overture_number(after,'$');
    uint8_t right = 154u-measure(value);
    print(right-3u-measure(remaining),remaining,PAPER);
    print(right,value,GOLD);
}

void overture_repaint(uint8_t previous) MINE_BANKED
{
    choice_row(previous);
    choice_row(house.cursor);
}

static void overture_choices(const char *first, const char *second, const char *third)
{
    v.focus = 15u;
    v.choices = 1u+(second!=0)+(third!=0);
    if (v.choices != (v.ledger_visit ? 1u : house_choices())) v.invalid = 4;
    if (house.page==H_DISPATCH || house.page==H_FOLLOWUP) {
        uint16_t sent = house.page==H_DISPATCH ? house.incident : house.belt_sent;
        print(6u,"Sent",GOLD);
        print(29u,overture_number(sent,'T'),PAPER);
        print(84u,"Arrived",GOLD);
        print(119u,overture_number(sent+house.delay,'T'),PAPER);
    } else if (house.page==H_OFFER) offer_payment();
    else {
        for (uint8_t x=8u; x<152u; ++x) ink(x,3u,ETCH);
        for (uint8_t x=9u; x<16u; ++x) ink(x,3u,GOLD);
    }
    house_ink(14u);
    v.button[0] = first;
    v.button[1] = second;
    v.button[2] = third;
    choice_row(0);
    choice_row(1);
    if (third) choice_row(2);
    else {
        center(house.page==H_DEED ? "Sel Core    Start Journal" :
               "B Back   Sel Core   Start Journal",159u,GOLD);
        house_ink(17u);
    }
}

static void overture_street_heading(void)
{
    print(6u,"SAINT ORRA",GOLD);
    print(153u-measure("+ Site  B Station"),"+ Site  B Station",PAPER);
    house_ink(14u);
}

static void overture_site(const char *place)
{
    command(place,overture_number(house.book.till,'$'),1u);
    house_ink(15u);
    center("Sel Core    Start Journal",159u,GOLD);
    house_ink(17u);
}

static void overture_growth(void)
{
    print(47u,overture_number(house_principal(house.offer),'$'),GOLD);
    print(115u,"Due",PAPER);
    overture_pair(11u,"Advance",overture_number(house_due(house.offer),'$'));
}

static void overture_drum(void)
{
    uint8_t total = sim_repair_cost(SHAFT_X,WORLD_SURFACE_Y);
    print(34u,overture_number(house.drum,'$'),GOLD);
    print(58u,"+ fitting",PAPER);
    print(97u,overture_number(total-house.drum,'$'),GOLD);
    print(123u,"=",PAPER);
    overture_pair(13u,"Drum",overture_number(total,'$'));
}

#include "dialogue.inc"

void overture_dialogue(void) MINE_BANKED { dialogue(); }
void overture_town(void) MINE_BANKED { town_panel(); }
void overture_place(void) MINE_BANKED { site_panel(); }
