/* Standalone host test. Use -fpack-struct=1 to match the SM83 record
 * layout. Replace journal.c with this file in the model link so tests
 * exercise the real codec and both physical 4 KiB slots. */
#include "album.h"
#include "journal.c"
#include "streets.h"
#include <assert.h>
#include <stdio.h>
Album album;

static void build(uint8_t x,uint8_t y,uint8_t k)
{
    uint8_t reason=sim_build(x,y,k);
    if (reason) fprintf(stderr,"build %u at %u,%u return %u\n",k,x,y,reason);
    assert(reason==P_OK);
}

static void order(uint8_t a,uint8_t b)
{
    uint8_t result=campaign_act(a,b);
    if (result) fprintf(stderr,"order %u.%u failed %u\n",a,b,result);
    assert(result==OKAY);
}

/* The stress fixture supplies construction capital and a repaired lift.
 * Every excavation, installation, trade and transfer still uses the game
 * rules. Stagger east and west galleries and alternate rail and lamps. */
static void develop(uint8_t spacing)
{
    mine_sim.cash=14000;
    for (uint8_t i=0;i<SIM_RESEARCH_COUNT;++i) assert(sim_research(i)==P_OK);
    build(SHAFT_X,WORLD_SURFACE_Y,B_ARMOURED_LIFT);
    while (world_shaft_bottom()<WORLD_LAST_LEVEL_Y)
        build(SHAFT_X,world_shaft_bottom(),B_SINK);
    for (uint8_t x=0;x<6;++x) build(x,WORLD_SURFACE_Y,B_BOILER);
    for (uint8_t d=0;d<=48;d+=spacing) for (uint8_t side=0;side<2;++side) {
        uint8_t y=WORLD_FIRST_LEVEL_Y+d+((side&&d)?spacing/2:0);
        if (y>WORLD_LAST_LEVEL_Y) continue;
        for (uint8_t offset=1;offset<=8;++offset) {
            uint8_t x=side ? SHAFT_X+offset : SHAFT_X-offset;
            if (!world_is_gallery_pad(x,y)) build(x,y,B_TUNNEL);
            if ((offset&1u) && !world_has_lamp(x,y)) build(x,y,B_LAMP);
            if (!world_rail_kind(x,y)) build(x,y,B_RAIL);
            if (!(offset&1u)) build(x,y,B_FAST_CART);
            if (mine_sim.machine_count<SIM_MACHINE_CAPACITY && world_ore_tier(x,y)) {
                build(x,y,B_HEAVY_DRILL);
            }
        }
    }
    for (uint8_t x=6;mine_sim.machine_count<SIM_MACHINE_CAPACITY && x<WORLD_W;++x) {
        if (sim_build_reason(x,WORLD_SURFACE_Y,B_BOILER)==P_OK) build(x,WORLD_SURFACE_Y,B_BOILER);
    }
    assert(mine_sim.machine_count==SIM_MACHINE_CAPACITY);
    for (uint16_t i=0;i<339u;++i) sim_tick();
}

static void large(uint16_t seed,uint8_t spacing)
{
    sim_init(seed);
    house_reset();
    campaign_ready();
    house.condition=WORKING;
    house_enter();
    R.cash=11000;
    for (uint8_t i=0;i<STAFF;++i) order(ACT_HIRE,i);
    for (uint8_t i=0;i<HEXES;++i) if (campaign_at(i)==NONE) {
        order(ACT_TRAVEL,i);
        order(ACT_SURVEY,0);
    }
    order(ACT_TRAVEL,R.posts[0]);
    for (uint8_t i=0;i<PITS;++i) {
        if (i) {
            order(ACT_TRAVEL,R.posts[i]);
            order(ACT_BUY,i);
        }
        order(ACT_ASSIGN,(i<<3)+i+1u);
        order(ACT_UPGRADE,i); order(ACT_UPGRADE,i);
        campaign_detail(i);
        develop(spacing);
        house_enter();
    }
    for (uint8_t i=PITS;i<=CITY;++i) {
        order(ACT_TRAVEL,R.posts[i]);
        if (i!=CITY) order(ACT_BUY,i);
    }
    order(ACT_STUDY,0);
    order(ACT_STUDY,0);
    for (uint8_t w=0;w<WARDS;++w) {
        order(ACT_BUY,DISTRICT+w);
        order(ACT_LEND,w);
    }
    for (uint8_t i=0;i<10;++i) order(ACT_WAIT,3);
    for (uint8_t w=0;w<WARDS;++w) order(ACT_LEND,w);
    for (uint8_t i=0;i<RAW;++i) for (uint8_t n=0;n<2;++n)
        if (R.inventory[i]<99u) order(ACT_BUY_GOOD,i);
    order(ACT_CREDIT,1);
}


static void erase(void)
{
    memset(storage,0,sizeof storage);
    campaign_files();
    assert(!campaign_slot() && !campaign_saved_turn());
}

static void geology(void)
{
    uint8_t data[SLOT_SIZE];
    Claim copy;
    uint16_t max=0;
    for (uint32_t seed=0;seed<65536u;++seed) {
        sim_init((uint16_t)seed);
        campaign_archive();
        uint16_t end=pack(data,0,K);
        assert(end<=FIXED_BYTES+MAX_ORE+3u);
        if (end>max) max=end;
        memset(&copy,0xff,sizeof copy);
        assert(unpack(data,0,end,&copy)==end);
        assert(!memcmp(&copy,K,sizeof copy));
    }
    printf("PASS 65536 starter surveys, largest single claim %u bytes\n",max);
}

static void continue_shift(void)
{
    uint8_t id=R.active;
    order(ACT_TRAVEL,R.posts[id]);
    campaign_detail(id);
    for (uint16_t tick=0;tick<2u*FIELD_TICKS;++tick) sim_tick();
    house_enter();
    campaign_archive();
}

static void mature(void)
{
    enum { N=128 };
    erase();
    unsigned loaded=0;
    for (uint8_t spacing=3;spacing<=6;++spacing) {
        uint16_t min=LIMIT,max=0;
        unsigned sum=0;
        for (unsigned n=0;n<N;++n) {
            large((uint16_t)(40503u*n),spacing);
            assert(campaign_count(N_SITES)==TITLES);
            assert(campaign_save()==OKAY);
            uint16_t bytes=word(META(campaign_slot())+10);
            assert(bytes<=sizeof(Realm)+PITS*MAX_CLAIM);
            if (bytes<min) min=bytes;
            if (bytes>max) max=bytes;
            sum+=bytes;
            Realm book=R;
            Claim pits[PITS];
            memcpy(pits,K,sizeof pits);
            for (uint8_t i=0;i<PITS;++i) {
                assert(pits[i].depth==WORLD_LAST_LEVEL_Y);
                for (uint8_t j=0;j<SIM_CART_COUNT;++j)
                    if (pits[i].sim.carts[j].load) ++loaded;
            }
            Realm later;
            Claim moved[PITS];
            if (!n) {
                continue_shift();
                later=R;
                memcpy(moved,K,sizeof K);
            }
            sim_init(0xffff);
            house_reset();
            campaign_files();
            assert(campaign_restore()==OKAY);
            assert(campaign_saved_turn()==book.turn);
            assert(!memcmp(&R,&book,sizeof R));
            assert(!memcmp(&house,&book.copy,sizeof house));
            assert(!memcmp(K,pits,sizeof K));
            for (uint8_t i=0;i<PITS;++i) {
                campaign_fetch(i);
                assert(!memcmp(&mine_sim,&pits[i].sim,sizeof mine_sim));
                campaign_archive();
                assert(!memcmp(K+i,pits+i,sizeof *K));
            }
            if (!n) {
                continue_shift();
                assert(!memcmp(&later,&R,sizeof R));
                assert(!memcmp(moved,K,sizeof K));
            }
        }
        printf("PASS %u funded three-pit restores, spacing %u, payload %u/%u/%u min/mean/max\n",
               N,spacing,min,sum/N,max);
    }
    assert(loaded);
    printf("PASS preserved %u loaded carts, field timers, mixed rail, lamps, 72 machines per game\n",loaded);
}

static void rollover(void)
{
    erase();
    sim_init(0);
    house_reset();
    campaign_ready();
    house.condition=WORKING;
    assert(campaign_save()==CANNOT_SAVE);
    house_enter();
    R.turn=65278;
    for (uint16_t i=1;i<=260;++i) {
        order(ACT_WAIT,1);
        assert(campaign_save()==OKAY);
        campaign_files();
        uint8_t n=campaign_slot();
        assert(n==((i&1u) ? 1u : 2u) && META(n)[3]==(uint8_t)i);
        assert(campaign_saved_turn()==R.turn);
    }
    assert(campaign_restore()==OKAY && R.turn==2);
    puts("PASS 260 alternating writes across sequence and shift rollover");
}

/* Damage fixtures never change production metadata or the real cartridge.
 * In addition to accidental bit errors, give malformed records correct
 * checksums to exercise the decoder and staging logic independently. */
static void checksum(void)
{
    volatile uint8_t *h=META(1);
    uint16_t sum=crc(PAGE(1),word(h+10),0xffffu);
    sum=crc(PAGE(1)+LIMIT+7,6,sum^h[3]^(h[2]==PRIOR ? 0u : VERSION));
    h[5]=(uint8_t)sum;
    h[6]=(uint8_t)(sum>>8);
    assert(valid(1));
}

static void malformed(const uint8_t *whole,uint16_t prior)
{
    size_t start=sizeof(Realm);
    const size_t fields[]={
        offsetof(Realm,rail)+23u,offsetof(Realm,rail_data)+10u,
        offsetof(Realm,outer)+23u,offsetof(Realm,contracts)+1u,offsetof(Realm,freight),
        offsetof(Realm,city_data),offsetof(Realm,tutor),offsetof(Realm,focus),
        offsetof(Realm,active),offsetof(Realm,street)+4u,offsetof(Realm,index),
        offsetof(Realm,log)+offsetof(Chronicle,kind),
        start+offsetof(SimState,machine_count),start+sizeof(SimState)+WORLD_W,
        start+offsetof(SimState,machines)+offsetof(SimMachine,x),
        start+offsetof(SimState,carts)+offsetof(SimCart,phase),
        start+FIXED_BYTES
    };
    unsigned checks=0;
    uint16_t full=word(META(1)+10);
    const uint16_t lengths[]={1,sizeof(Realm)-1u,sizeof(Realm)+FIXED_BYTES-1u,full-1u,full+1u};
    for (unsigned i=0;i<sizeof fields/sizeof *fields;++i) {
        PAGE(1)[fields[i]]=255;
        checksum();
        assert(select_slot()==2);
        memcpy(PAGE(1),whole,SLOT_SIZE);
        ++checks;
    }
    for (unsigned i=0;i<sizeof lengths/sizeof *lengths;++i) {
        META(1)[10]=lengths[i]&255u;
        META(1)[11]=lengths[i]>>8;
        checksum();
        assert(select_slot()==2);
        memcpy(PAGE(1),whole,SLOT_SIZE);
        ++checks;
    }
    /* This mismatch appears only after the full third mine is decoded. */
    META(1)[12]=1;
    checksum();
    META(2)[0]=0;
    Realm live=R;
    Claim pits[PITS];
    memcpy(pits,K,sizeof pits);
    SimState running=mine_sim;
    House account=house;
    assert(campaign_restore()==NO_SAVE);
    assert(!memcmp(&live,&R,sizeof R) && !memcmp(pits,K,sizeof K));
    assert(!memcmp(&running,&mine_sim,sizeof running) && !memcmp(&account,&house,sizeof house));
    META(2)[0]=0x55;
    campaign_files();
    assert(campaign_slot()==2 && campaign_saved_turn()==prior);
    assert(campaign_restore()==OKAY && R.turn==prior);
    printf("PASS %u malformed records with matching CRC, rollback and live game intact\n",checks+1);
}

static void interruption(void)
{
    uint8_t oldest[SLOT_SIZE],whole[SLOT_SIZE],previous[SLOT_SIZE];
    erase();
    large(0x51a7,3);
    assert(campaign_save()==OKAY && campaign_slot()==1);
    memcpy(oldest,PAGE(1),SLOT_SIZE);
    order(ACT_WAIT,1);
    assert(campaign_save()==OKAY && campaign_slot()==2);
    uint16_t prior=R.turn;
    memcpy(previous,PAGE(2),SLOT_SIZE);
    order(ACT_WAIT,1);
    /* An unrepresentable test grid must not write over a header or slot. */
    Claim old=K[RED_PIT];
    memset(K[RED_PIT].terrain,1,sizeof old.terrain);
    assert(campaign_save()==NO_ROOM && campaign_slot()==2);
    assert(!memcmp(PAGE(2),previous,SLOT_SIZE) && !valid(1));
    K[RED_PIT]=old;
    assert(campaign_save()==OKAY && campaign_slot()==1);
    uint16_t bytes=word(META(1)+10);
    memcpy(whole,PAGE(1),SLOT_SIZE);

    /* The old target remains valid until its commit marker is cleared.
     * A replacement becomes visible only after every payload and header
     * byte is present. Power can fail at any prefix of that write. */
    memcpy(PAGE(1),oldest,SLOT_SIZE);
    assert(select_slot()==2);
    META(1)[0]=0;
    META(1)[1]=whole[LIMIT+1u];
    assert(select_slot()==2);
    for (uint16_t i=0;i<bytes;++i) {
        PAGE(1)[i]=whole[i];
        assert(select_slot()==2);
    }
    const uint8_t order_written[]={2,3,4,7,8,9,10,11,12,5,6};
    for (uint8_t i=0;i<sizeof order_written;++i) {
        uint8_t j=order_written[i];
        META(1)[j]=whole[LIMIT+j];
        assert(select_slot()==2);
    }
    META(1)[0]=whole[LIMIT];
    assert(select_slot()==1);
    unsigned flips=0;
    for (uint16_t i=0;i<LIMIT+13u;++i) {
        if (i>=bytes && i<LIMIT) continue;
        for (uint8_t bit=1;bit;bit<<=1) {
            PAGE(1)[i]^=bit;
            assert(!valid(1));
            PAGE(1)[i]^=bit;
            ++flips;
        }
    }
    assert(!memcmp(PAGE(2),previous,SLOT_SIZE));
    printf("PASS refused overflow, %u torn write prefixes, %u single-bit errors detected\n",
           bytes+12u,flips);
    malformed(whole,prior);
}

/* Bridge a fully excavated v4 game. The older header protects the
 * shorter prefix and its original terrain stream. Its second slot is
 * reused only on an explicit save. */
static void migrate(void)
{
    unsigned checked=0;
    for (unsigned i=0;i<16;++i) {
        uint8_t old[SLOT_SIZE];
        erase();
        large((uint16_t)(0x51a7u+i*40503u),3u+i%4u);
        assert(campaign_save()==OKAY);
        Realm before=R;
        Claim pits[PITS];
        memcpy(pits,K,sizeof pits);
        uint8_t *p=PAGE(1);
        volatile uint8_t *h=META(1);
        uint16_t length=word(h+10);
        memmove(p+LEGACY_BYTES,p+sizeof R,length-sizeof R);
        length-=sizeof R-LEGACY_BYTES;
        memset(p+length,0xb5,LIMIT-length);
        h[2]=PRIOR; h[10]=length; h[11]=length>>8;
        checksum();
        memcpy(old,p,SLOT_SIZE);
        h[2]=VERSION;
        assert(!valid(1));
        h[2]=PRIOR;
        memset(&R,0xc3,sizeof R);
        memset(K,0xc3,sizeof K);
        campaign_files();
        assert(campaign_slot()==1 && campaign_restore()==OKAY);
        assert(!memcmp(&before,&R,sizeof R) && !memcmp(K,pits,sizeof K));
        assert(!memcmp(old,p,SLOT_SIZE));
        R.tutor[0]=1;
        order(ACT_CONNECT,rail_pair(HOME_PIT,CITY));
        order(ACT_TRAVEL,reach_hex(8));
        order(ACT_EXPLORE,R.home);
        order(ACT_CHARTER,8);
        assert(campaign_save()==OKAY && campaign_slot()==2 && META(2)[2]==VERSION);
        assert(!memcmp(old,p,SLOT_SIZE));
        Realm now=R;
        campaign_start(4u);
        assert(campaign_restore()==OKAY && !memcmp(&now,&R,sizeof R));
        assert(rail_linked(CITY,HOME_PIT) && reach_charter(8) && reach_running(8));
        campaign_damage_slot(2);
        assert(campaign_restore()==OKAY && !memcmp(&before,&R,sizeof R));
        assert(!memcmp(K,pits,sizeof K));
        ++checked;
    }
    printf("PASS %u mixed v4/v5 three-pit imports, charter saves and rollback\n",checked);
}

/* Capacity is independent of play style. Put every extension on one
 * late three-mine deed. This is a storage fixture, not a balance claim.
 * We supply capital, suppress the clock and fill the municipal deeds
 * directly. Quotes, branch orders and service appointments are real. */
static void metropolis(void)
{
    erase();
    large(0x51a7u,3);
    assert(campaign_save()==OKAY && campaign_slot()==1);
    Realm prior=R;
    uint16_t first=word(META(1)+10);
    R.cash=30000;
    R.agitation=R.crisis=0;
    for (uint8_t i=0;i<RAIL_PAIRS;++i) {
        R.agitation=0;
        assert(rail_order(ACT_CONNECT,i)==OKAY);
    }
    Railway all;
    rail_ledger(&all);
    assert(all.stops==19 && all.lines==190 && all.loops==171 && all.fares==9);
    R.where=NONE;
    for (uint8_t h=HEXES;h<ATLAS_SIZE;++h) {
        R.agitation=0;
        R.home=R.focus=h;
        assert(reach_order(ACT_EXPLORE,h)==OKAY);
        uint8_t n=reach_node(h);
        if (n==NONE) continue;
        assert(reach_order(ACT_CHARTER,n)==OKAY);
        if (!reach_running(n)) assert(reach_order(ACT_SERVICE,n)==OKAY);
    }
    R.where=CITY;
    R.home=R.posts[CITY];
    R.city_stage=2;
    R.cash=1000;
    memset(R.inventory,99,sizeof R.inventory);
    for (uint8_t w=0;w<WARDS;++w) {
        R.votes[w]=3;
        R.site[DISTRICT+w].fault=CLEAR;
    }
    unsigned leases=0;
    for (uint8_t cell=0;cell<TOWN_SIZE;++cell) {
        StreetQuote q;
        street_quote(cell,&q);
        if (!q.cost) continue;
        R.blocks[cell>>3]|=1u<<(cell&7u);
        ++R.city_data[q.tile.ward];
        ++leases;
    }
    assert(leases>=120 && street_sane());
    for (uint8_t cell=0;cell<TOWN_SIZE;++cell) {
        StreetQuote q;
        street_quote(cell,&q);
        if (q.cost && !R.city_data[4u+q.tile.ward] && q.earns!=NONE)
            assert(street_order(ACT_IMPROVE,cell)==OKAY);
    }
    for (uint8_t w=0;w<WARDS;++w) {
        if (R.city_data[4u+w]) continue;
        for (uint8_t cell=0;cell<TOWN_SIZE;++cell) {
            StreetQuote q;
            street_quote(cell,&q);
            if (q.cost && q.tile.ward==w) {
                assert(street_order(ACT_IMPROVE,cell)==OKAY);
                break;
            }
        }
        assert(R.city_data[4u+w]);
    }
    memset(R.tutor,255,sizeof R.tutor);
    R.tutor[0]=1;
    assert(sane() && campaign_save()==OKAY && campaign_slot()==2);
    Realm after=R;
    Claim pits[PITS];
    memcpy(pits,K,sizeof pits);
    uint16_t last=word(META(2)+10);
    assert(last<=LIMIT);
    campaign_start(5);
    assert(campaign_restore()==OKAY);
    assert(!memcmp(&after,&R,sizeof R) && !memcmp(pits,K,sizeof pits));
    for (uint8_t n=PLACES;n<STATIONS;++n)
        assert(reach_charter(n) && reach_running(n) && reach_frequency(n)==3u);
    for (uint8_t h=HEXES;h<ATLAS_SIZE;++h) assert(reach_seen(h));
    for (uint8_t pair=0;pair<RAIL_PAIRS;++pair)
        assert(rail_linked(rail_from(pair),rail_to(pair)));
    /* A forged, internally inconsistent district count must be skipped
     * even if its CRC is correct and its payload otherwise decodes. */
    PAGE(2)[offsetof(Realm,city_data)]--;
    volatile uint8_t *head=META(2);
    uint16_t sum=crc(PAGE(2),last,0xffffu);
    sum=crc(PAGE(2)+LIMIT+7,6,sum^head[3]^VERSION);
    head[5]=(uint8_t)sum;
    head[6]=(uint8_t)(sum>>8);
    assert(valid(2) && select_slot()==1);
    assert(campaign_restore()==OKAY && !memcmp(&prior,&R,sizeof R));
    printf("PASS 72 machines, %u deeds, 4 services, 186 surveys, 12 orders, "
           "190 lines and 40 tips. Payload %u to %u of %u, rollback intact.\n",
           leases,first,last,LIMIT);
}

int main(void)
{
    assert(LEGACY_BYTES==912 && sizeof(Realm)==1008 && sizeof(Claim)==1721 && sizeof(House)==44);
    assert(sizeof storage==8192 && VERSION==5);
    printf("Journal v%u, bound %zu/%u, temporary checkpoint %zu/6176 bytes\n",
           VERSION,sizeof(Realm)+PITS*MAX_CLAIM,LIMIT,sizeof R+sizeof K);
    geology();
    mature();
    rollover();
    interruption();
    migrate();
    metropolis();
    return 0;
}
