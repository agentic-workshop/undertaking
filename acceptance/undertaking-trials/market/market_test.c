#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "album.h"
#include "rail.h"
#include "streets.h"
#include "tenders.h"
#include "face.h"

#ifdef NDEBUG
#error Keep assertions enabled for the market trial
#endif

Album album;
void page_beep(uint8_t sound) {(void)sound;}

static void fixture(uint8_t rules)
{
    campaign_start(0x51a7);
    R.ready=1;
    R.where=CITY;
    R.home=R.posts[CITY];
    R.turn=22;
    R.heat=0;
    R.industry=SALT;
    R.cash=1000;
    R.trial_rules=rules;
    memset(&U,0,sizeof U);
}

/* An independent per-piece oracle uses explicit tier boundaries. */
static unsigned bid(uint8_t ware,unsigned shelf,unsigned base)
{
    static const uint8_t anchors[]={8,8,8,3,3,2,1};
    unsigned width=ware<RAW ? 4 : 16;
    unsigned first=anchors[ware]+width+3u*(ware<RAW && ware==R.industry);
    if (shelf>=first+2u*width) return base<4u ? 1u : base/4u;
    if (shelf>=first+width) return base<2u ? 1u : base/2u;
    if (shelf>=first) return base-base/4u;
    return base;
}

static void refused(uint8_t order,uint8_t ware,uint8_t count,uint8_t reason)
{
    Realm before=R;
    assert(campaign_lot_check(order,ware,count)==reason);
    assert(!memcmp(&R,&before,sizeof R));
    assert(campaign_lot(order,ware,count)==reason);
    assert(!memcmp(&R,&before,sizeof R));
}

static void draw(void)
{
    Realm before=R;
    U.invalid=U.choices=0;
    memset(U.line,0,sizeof U.line);
    memset(U.style,0,sizeof U.style);
    page_exchange();
    assert(!U.invalid && !memcmp(&R,&before,sizeof R));
    for (unsigned y=U.start;y<18;++y) {
        if (!U.line[y][0]) continue;
        unsigned width=U.style[y]==4 ? 14 : y==17 ? 0 : 5;
        for (const char *p=U.line[y];*p;++p) {
            assert(*p>=32 && *p<=124);
            width+=advance[*p-32];
        }
        assert(width<=160);
    }
}

static void recorded_ichor(uint8_t rules)
{
    fixture(rules);
    R.cash=323;
    R.receipts=739;
    R.expenses=416;
    R.inventory[ICHOR]=21;
    R.supply[ICHOR]=8;
    R.price[ICHOR]=21;
    R.clock=7;
    Realm before=R;
    unsigned trial=!!(rules&T_MARKET);
    unsigned proceeds=trial ? 208 : 399, after=323u+proceeds;
    assert(trial_sale_total(ICHOR,8,21)==proceeds && campaign_offer(ICHOR)==19);
    U.ref=ICHOR;
    U.cursor=1;
    draw();
    assert(!strcmp(U.line[11],"Sell one    $19"));
    exchange_key(UI_LEFT);
    assert(U.mark==21 && !memcmp(&R,&before,sizeof R));
    draw();
    const char *range=trial ? "First   $19   Last   $4" : "Each   $19";
    const char *total=trial ? "House earns    $208" : "House earns    $399";
    const char *cash=trial ? "Cash    $323   >   $531" : "Cash    $323   >   $722";
    assert(!strcmp(U.line[6],range) && !strcmp(U.line[10],total) && !strcmp(U.line[12],cash));
    exchange_key(UI_A);
    draw();
    assert(U.mark==149 && !strcmp(U.line[5],"SOLD   Ichor"));
    assert(!strcmp(U.line[6],range) && !strcmp(U.line[10],total) && !strcmp(U.line[12],cash));
    assert(!strcmp(U.line[11],"Held     21   >   0"));
    assert(R.cash==after && R.receipts==before.receipts+proceeds && R.expenses==before.expenses);
    assert(R.supply[ICHOR]==29 && !R.inventory[ICHOR] && R.act_value==(trial ? 4 : 19));
    assert(R.turn==before.turn && R.clock==before.clock && R.rng==before.rng);
    assert(campaign_offer(ICHOR)==(trial ? 4 : 19));
    Realm settled=R;
    exchange_key(UI_A);
    assert(!memcmp(&R,&settled,sizeof R));
    exchange_key(UI_B);
    draw();
    assert(!U.mark && !strcmp(U.line[11],trial ? "Sell one    $4" : "Sell one    $19"));
    printf("PASS 51A7 shift 22, 21 Ichor for $%u, purse $323 to $%u\n",proceeds,after);
}

static void every_shelf(void)
{
    static const uint8_t asks[]={3,7,21,28,106,157,255};
    fixture(T_MARKET);
    unsigned comparisons=0;
    for (uint8_t ware=0;ware<GOODS;++ware) {
        R.price[ware]=asks[ware];
        for (unsigned shelf=0;shelf<99;++shelf) {
            R.supply[ware]=shelf;
            R.inventory[ware]=99;
            R.cash=1000;
            Realm start=R,singles=R;
            unsigned total=0;
            for (unsigned n=1;n+shelf<=99;++n) {
                R=singles;
                unsigned next=bid(ware,shelf+n-1u,asks[ware]-2u);
                assert(campaign_offer(ware)==next && next<asks[ware]);
                assert(campaign_act(ACT_SELL_GOOD,ware)==OKAY && R.act_value==next);
                singles=R;
                R=start;
                total+=next;
                assert(trial_sale_total(ware,shelf,n)==total);
                assert(campaign_lot(ACT_SELL_GOOD,ware,n)==OKAY);
                assert(R.cash==start.cash+total && !memcmp(&R,&singles,sizeof R));
                ++comparisons;
            }
            R=start;
            if (shelf) {
                --R.inventory[ware];
                assert(campaign_act(ACT_BUY_GOOD,ware)==OKAY);
                assert(R.cash==start.cash-asks[ware] && R.act_cost==asks[ware]);
                assert(campaign_act(ACT_SELL_GOOD,ware)==OKAY);
                assert(R.cash<start.cash && R.supply[ware]==shelf);
            }
            R=start;
        }
    }
    printf("PASS %u lot sizes against single orders, plus same-shift round trips\n",comparisons);
}

static void limits(void)
{
    fixture(T_MARKET);
    R.price[SALT]=7;
    for (unsigned sell=0;sell<2;++sell) {
        uint8_t code=sell ? ACT_SELL_GOOD : ACT_BUY_GOOD;
        for (unsigned held=0;held<=99;++held) for (unsigned shelf=0;shelf<=99;++shelf) {
            R.inventory[SALT]=held;
            R.supply[SALT]=shelf;
            unsigned funds=(held*17u+shelf*29u)%183u;
            R.cash=sell ? 65535u-funds : funds;
            unsigned stock=sell ? held : shelf, fill=0, total=0;
            unsigned space=99u-(sell ? shelf : held);
            unsigned next=sell ? bid(SALT,shelf,5) : 7;
            while (fill<stock && fill<space && total+next<=funds) {
                total+=next;
                ++fill;
                if (sell) next=bid(SALT,shelf+fill,5);
            }
            Realm start=R;
            assert(campaign_lot_limit(code,SALT)==fill && !memcmp(&R,&start,sizeof R));
            if (fill<99u) {
                uint8_t why=fill==stock ? (sell ? NEED_GOODS : NO_STOCK) :
                    (sell || fill==space ? FULL : SHORT_CASH);
                refused(code,SALT,fill+1u,why);
            }
            if (fill) {
                assert(campaign_lot(code,SALT,fill)==OKAY);
                assert(R.cash==(sell ? start.cash+total : start.cash-total));
                assert(!campaign_lot_limit(code,SALT));
            }
        }
    }

    fixture(T_MARKET);
    R.inventory[CINDER]=99;
    R.supply[CINDER]=8;
    R.price[CINDER]=11;
    assert(campaign_lot_limit(ACT_SELL_GOOD,CINDER)==91);
    refused(ACT_SELL_GOOD,CINDER,92,FULL);
    assert(campaign_lot(ACT_SELL_GOOD,CINDER,91)==OKAY);
    assert(R.supply[CINDER]==99 && R.inventory[CINDER]==8 && R.cash==1238);
    refused(ACT_SELL_GOOD,CINDER,1,FULL);
    R.supply[CINDER]=100;
    refused(ACT_SELL_GOOD,CINDER,1,FULL);
    R.supply[CINDER]=0;
    R.price[CINDER]=2;
    refused(ACT_SELL_GOOD,CINDER,1,CLOSED);
    refused(ACT_SELL_GOOD,CINDER,0,BAD_SITE);
    refused(ACT_SELL_GOOD,CINDER,100,BAD_SITE);
    refused(ACT_SELL_GOOD,NONE,1,BAD_SITE);
    assert(!trial_sale_total(NONE,0,1) && !campaign_offer(NONE));
    R.travelling=1;
    refused(ACT_SELL_GOOD,CINDER,1,BAD_SITE);
    R.travelling=0;

    R.inventory[SEAL]=0;
    R.supply[SEAL]=99;
    R.price[SEAL]=255;
    R.cash=99u*255u;
    R.expenses=65534u;
    assert(campaign_lot(ACT_BUY_GOOD,SEAL,99)==OKAY && !R.cash && R.expenses==65535u);
    unsigned cost=0;
    for (unsigned shelf=0;shelf<99;++shelf) cost+=bid(SEAL,shelf,253);
    R.cash=65536u-cost;
    R.receipts=65534u;
    assert(campaign_lot_limit(ACT_SELL_GOOD,SEAL)==98);
    refused(ACT_SELL_GOOD,SEAL,99,FULL);
    --R.cash;
    assert(campaign_lot(ACT_SELL_GOOD,SEAL,99)==OKAY && R.cash==65535u && R.receipts==65535u);
    puts("PASS 20,000 buy and sell capacity cases, full shelves, closed bids and 16-bit ceilings");
}

static void hot_frontage(void)
{
    fixture(T_MARKET);
    R.city_stage=2;
    memset(R.inventory,24,sizeof R.inventory);
    for (uint8_t w=0;w<WARDS;++w) {
        R.site[DISTRICT+w].owned=1;
        R.votes[w]=3;
    }
    uint8_t cell=NONE,ward=NONE;
    for (uint8_t i=0;i<TOWN_SIZE;++i) {
        StreetQuote q;
        street_quote(i,&q);
        if (!q.cost) continue;
        R.blocks[i>>3]|=1u<<(i&7u);
        ++R.city_data[q.tile.ward];
        if (q.office==ST_EXCHANGE && cell==NONE) {
            cell=i;
            ward=q.tile.ward;
        }
    }
    assert(cell!=NONE && street_sane());
    assert(campaign_act(ACT_IMPROVE,cell)==OKAY && street_privilege(ST_EXCHANGE));
    R.heat=6;
    R.price[GLASS]=22;
    R.inventory[GLASS]=2;
    R.supply[GLASS]=18;
    assert(campaign_offer(GLASS)==20 && trial_sale_total(GLASS,18,2)==35);
    R.site[DISTRICT+ward].fault=STRIKE;
    assert(!street_privilege(ST_EXCHANGE) && campaign_offer(GLASS)==19);
    R.site[DISTRICT+ward].fault=CLEAR;
    R.cash=65500u;
    R.receipts=65534u;
    U.ref=GLASS;
    U.cursor=1;
    draw();
    assert(!strcmp(U.line[11],"Sell one    $20   Base bid bonus"));
    exchange_key(UI_LEFT);
    for (unsigned signed_lot=0;signed_lot<2;++signed_lot) {
        draw();
        assert(!strcmp(U.line[6],"First   $20   Last   $15"));
        assert(!strcmp(U.line[10],"House earns    $35"));
        assert(!strcmp(U.line[12],"Cash    $65500   >   $65535"));
        assert(!strcmp(U.line[13],"Bonus in base bid   High Heat"));
        if (!signed_lot) exchange_key(UI_A);
    }
    assert(R.cash==65535u && R.receipts==65535u && R.supply[GLASS]==20 && R.act_value==15);
    puts("PASS warm sponsored counter, exact proceeds and marginal bids before and after signing");
}

static void buy_ticket(void)
{
    fixture(T_MARKET);
    R.supply[SEAL]=99;
    R.price[SEAL]=255;
    R.cash=65535u;
    R.turn=65535u;
    R.heat=6;
    U.ref=SEAL;
    draw();
    assert(!strcmp(U.line[10],"Buy one    $255"));
    exchange_key(UI_LEFT);
    draw();
    assert(U.mark==99 && !strcmp(U.line[6],"Each   $255"));
    assert(!strcmp(U.line[10],"House pays    $25245"));
    exchange_key(UI_B);
    assert(!U.mark && R.cash==65535u && !R.inventory[SEAL]);
    exchange_key(UI_LEFT);
    exchange_key(UI_A);
    draw();
    assert(U.mark==227 && !strcmp(U.line[5],"BOUGHT   Seal") && !strcmp(U.line[6],"Each   $255"));
    assert(!strcmp(U.line[12],"Cash    $65535   >   $40290"));
    assert(R.cash==40290u && R.inventory[SEAL]==99 && R.turn==65535u);
    puts("PASS buy previews, cancellation and signed receipts at the full shelf and maximum ask");
}

static void other_orders(void)
{
    static const uint8_t orders[]={ACT_LEND,ACT_INVOICE,ACT_SPONSOR};
    fixture(0);
    uint8_t ward=1;
    R.turn=21;
    R.site[DISTRICT+ward].owned=1;
    R.site[DISTRICT+ward].timer=12;
    R.votes[ward]=2;
    Tender quote,trial;
    tender_quote(ward,0,&quote);
    assert(campaign_act(ACT_CONNECT,rail_pair(CITY,quote.station))==OKAY);
    R.inventory[TONIC]=2;
    R.supply[TONIC]=19;
    tender_quote(ward,0,&quote);
    assert(quote.cash_result==OKAY && quote.support_result==OKAY);
    uint8_t lend=campaign_lending_quote(ward);
    Realm start=R;
    for (unsigned i=0;i<sizeof orders;++i) {
        R=start;
        assert(campaign_act(orders[i],ward)==OKAY);
        Realm control=R;
        R=start;
        R.trial_rules=T_MARKET;
        tender_quote(ward,0,&trial);
        assert(!memcmp(&quote,&trial,sizeof quote) && campaign_lending_quote(ward)==lend);
        assert(campaign_act(orders[i],ward)==OKAY);
        control.trial_rules=T_MARKET;
        assert(!memcmp(&R,&control,sizeof R));
    }
    puts("PASS native lending, railway invoices and sponsorship give the same quotes and effects");
}

int main(void)
{
    recorded_ichor(0);
    recorded_ichor(T_STEWARD);
    recorded_ichor(T_MARKET);
    every_shelf();
    limits();
    hot_frontage();
    buy_ticket();
    other_orders();
    return 0;
}
