#include "album.h"
#include "journal.c"
#include "hours/cases.h"
#include "hours/market.h"
#include <assert.h>
#include <stdio.h>

Album album;

#define V5_FIXTURE "../acceptance/undertaking-balance/pad/visits/shift-24.sav"
#define V6_PERMIT "../acceptance/undertaking-trials/journeys/warrant/completed-warrant.sav"
#define V6_CHAPEL "../acceptance/undertaking-trials/journeys/city/combined/visits.sav"

static void load_battery(const char *path)
{
    FILE *file=fopen(path,"rb");
    assert(file);
    assert(fread(storage,1,sizeof storage,file)==sizeof storage);
    assert(fgetc(file)==EOF);
    assert(!fclose(file));
}

static void write_fixture(const char *folder,const char *name,const void *data,size_t size)
{
    char path[1024];
    assert(snprintf(path,sizeof path,"%s/%s",folder,name)<(int)sizeof path);
    FILE *file=fopen(path,"wb");
    assert(file);
    assert(fwrite(data,1,size,file)==size);
    assert(!fclose(file));
}

/* The fixture's CRC uses the bitwise definition of the journal checksum. */
static uint16_t reference_crc(const uint8_t *data,uint16_t n,uint16_t sum)
{
    while (n--) {
        sum^=(uint16_t)*data++<<8;
        for (uint8_t bit=0;bit<8;++bit)
            sum=(sum<<1)^((sum&0x8000u) ? 0x1021u : 0u);
    }
    return sum;
}

static void seal(uint8_t slot,uint16_t size)
{
    volatile uint8_t *h=META(slot);
    h[10]=(uint8_t)size;
    h[11]=size>>8;
    uint16_t sum=reference_crc(PAGE(slot),size,0xffffu);
    sum=reference_crc(PAGE(slot)+LIMIT+7,6,sum^h[3]^(h[2]==PRIOR ? 0u : h[2]));
    h[5]=(uint8_t)sum;
    h[6]=sum>>8;
    assert(valid(slot));
}

static void check_import(uint8_t version,uint8_t slot,uint16_t turn)
{
    uint8_t initial[sizeof storage];
    memcpy(initial,storage,sizeof storage);
    uint16_t n=version==PRIOR ? LEGACY_BYTES : version==VERSION ? V5_BYTES : V6_BYTES;
    const uint8_t *payload=PAGE(slot);
    unsigned split=offsetof(Realm,log)-OFFICER_GROWTH;
    Claim mines[PITS];
    memset(mines,0,sizeof mines);
    uint8_t patents=0;
    for (uint8_t pit=0;pit<PITS;++pit) {
        if (META(slot)[12]&(1u<<pit)) {
            n=unpack(payload,n,word(META(slot)+10),mines+pit);
            patents|=mines[pit].sim.tech;
        }
    }
    assert(n==word(META(slot)+10));

    Realm live=R;
    Claim running_mines[PITS];
    memcpy(running_mines,K,sizeof running_mines);
    SimState running=mine_sim;
    House accounts=house;
    campaign_files();
    assert(campaign_slot()==slot && campaign_saved_turn()==turn);
    assert(!memcmp(&R,&live,sizeof R) && !memcmp(K,running_mines,sizeof running_mines));
    assert(!memcmp(&house,&accounts,sizeof house) && !memcmp(&mine_sim,&running,sizeof mine_sim));
    assert(campaign_restore()==OKAY && R.turn==turn && !trial_imported());
    assert(!memcmp(initial,storage,sizeof storage));
    Realm retained=R;
    retained.shock=payload[offsetof(Realm,shock)];
    retained.trade=payload[offsetof(Realm,trade)];
    memcpy(retained.price,payload+offsetof(Realm,price),sizeof retained.price);
    assert(!memcmp(&retained,payload,offsetof(Realm,officer)));
    uint16_t prefix=version==PRIOR ? LEGACY_BYTES : V5_BYTES;
    assert(!memcmp((const uint8_t *)&R+offsetof(Realm,log),payload+split,prefix-split));
    for (uint8_t i=0;i<6u;++i)
        assert(!memcmp(&R.officer[i],payload+offsetof(Realm,officer)+i*sizeof(Officer),sizeof(Officer)));
    const Officer empty={0};
    for (uint8_t i=6u;i<STAFF;++i) assert(!memcmp(&R.officer[i],&empty,sizeof empty));
    assert(R.trial_rules==HOURS_RULES);
    assert(R.trial_chapel==(version==6u ? payload[V5_BYTES+1u] : 0u));
    for (uint8_t i=0;i<PITS;++i) {
        assert(!R.trial_permit[i]);
        if (R.site[i].owned) {
            mines[i].sim.tech=patents;
            assert(!memcmp(K+i,mines+i,sizeof(Claim)));
            uint8_t hands=0;
            for (uint8_t m=0;m<mines[i].sim.machine_count;++m) {
                uint8_t kind=mines[i].sim.machines[m].kind;
                uint8_t working=kind==B_DRILL || kind==B_HEAVY_DRILL || kind==B_TURRET || kind==B_ARC;
                assert(hours_staffed(i,m)==working);
                hands+=working;
            }
            assert(HRS.crew[i].hands==hands);
        }
    }
    for (uint8_t i=0;i<HOURS_CASES;++i) assert(!HRS.cases[i]);
    for (uint8_t i=0;i<sizeof HRS.relic;++i) assert(!HRS.relic[i]);

    assert(campaign_save()==OKAY && campaign_slot()==3u-slot);
    assert(META(3u-slot)[2]==JOURNAL_VERSION);
    assert(!memcmp(initial+(slot-1u)*SLOT_SIZE,PAGE(slot),SLOT_SIZE));
    Realm expected=R;
    assert(campaign_restore()==OKAY);
    assert(!memcmp(&R,&expected,sizeof R) && !trial_imported());
    for (uint8_t i=0;i<PITS;++i)
        if (R.site[i].owned) assert(!memcmp(K+i,mines+i,sizeof(Claim)));
    campaign_damage_slot(3u-slot);
    assert(campaign_restore()==OKAY && campaign_slot()==slot && R.turn==turn);
    assert(!memcmp(initial+(slot-1u)*SLOT_SIZE,PAGE(slot),SLOT_SIZE));
    printf("PASS v%u shift %u import, exact mine state, v7 write and legacy fallback\n",version,turn);
}

static void imports(const char *fixtures)
{
    load_battery(V5_FIXTURE);
    uint16_t size=word(META(1)+10);
    memmove(PAGE(1)+LEGACY_BYTES,PAGE(1)+V5_BYTES,size-V5_BYTES);
    META(1)[2]=PRIOR;
    seal(1,size-(V5_BYTES-LEGACY_BYTES));
    memset(PAGE(2),0,SLOT_SIZE);
    if (fixtures) write_fixture(fixtures,"hours-legacy-v4.sav",storage,sizeof storage);
    check_import(PRIOR,1,24);

    load_battery(V5_FIXTURE);
    check_import(VERSION,1,24);
    load_battery(V6_PERMIT);
    assert(PAGE(1)[V5_BYTES+2u]==PERMIT_DONE);
    check_import(6,1,31);
    load_battery(V6_CHAPEL);
    assert(PAGE(2)[V5_BYTES+1u]==TRIAL_CHAPEL_MAX);
    check_import(6,2,147);

    load_battery(V6_PERMIT);
    Claim first;
    size=word(META(1)+10);
    uint16_t second=unpack(PAGE(1),V6_BYTES,size,&first);
    assert(second<size && META(1)[12]==3u);
    PAGE(1)[V6_BYTES+offsetof(SimState,tech)]=TECH_HEAVY_DRILL;
    PAGE(1)[second+offsetof(SimState,tech)]=TECH_FAST_CART;
    seal(1,size);
    check_import(6,1,31);
    assert(HRS.science[HX_EXTRACTION]==1u && HRS.science[HX_HAULAGE]==1u);
}

/* Fill the envelope used by the size proof. Include the maximum number
 * of both ore cells and galleries, full pads, and every arc capacitor. */
static void fill_terrain(Claim *pit)
{
    memset(pit->terrain[WORLD_SURFACE_Y+2u],0,WORLD_W*(WORLD_H-WORLD_SURFACE_Y-2u));
    memset(pit->surface,0,sizeof pit->surface);
    pit->depth=WORLD_LAST_LEVEL_Y;
    for (uint8_t y=0;y<=pit->depth;++y) pit->terrain[y][SHAFT_X]=WORLD_CELL_SHAFT;
    uint8_t machines=0;
    uint16_t pads=0,ore=0;
    for (uint8_t y=WORLD_FIRST_LEVEL_Y;y<=WORLD_LAST_LEVEL_Y;y+=3u) {
        for (uint8_t side=0;side<2;++side) for (uint8_t i=1;i<=8u;++i) {
            uint8_t x=side ? SHAFT_X+i : SHAFT_X-i;
            uint8_t flags=(i&1u ? WORLD_PAD_RAIL : WORLD_PAD_FAST)|WORLD_PAD_LAMP;
            if ((i&1u) && machines<SIM_MACHINE_CAPACITY) {
                pit->sim.machines[machines]=(SimMachine){x,y,B_ARC,19,20,7,0,1,0,0,0};
                pit->dispatch[machines]=machines;
                ++machines;
                flags|=5u;
            } else if (!(i&1u) && (pit->terrain[y][side ? x-1u : x+1u]&WORLD_PAD_STRUCTURE)==5u) {
                flags|=6u;
            }
            pit->terrain[y][x]=WORLD_CELL_FLOOR|flags;
            pit->terrain[y-1u][x]=WORLD_CELL_HEADROOM;
            ++pads;
        }
    }
    for (uint8_t y=WORLD_FIRST_LEVEL_Y;y<=WORLD_LAST_LEVEL_Y+1u && ore<MAX_ORE;++y) {
        for (uint8_t x=WORLD_GALLERY_LEFT;x<=WORLD_GALLERY_RIGHT && ore<MAX_ORE;++x) {
            if (x==SHAFT_X || pit->terrain[y][x]) continue;
            pit->terrain[y][x]=1u+ore%127u;
            ++ore;
        }
    }
    assert(pads==MAX_PADS && ore==MAX_ORE && machines==SIM_MACHINE_CAPACITY);
    pit->sim.machine_count=machines;
    pit->sim.tech=TECH_HEAVY_DRILL|TECH_ARC|TECH_FAST_CART|TECH_ARMOURED_LIFT;
    pit->sim.carts[0]=(SimCart){9,8,5,2,SIM_RETURNING,3,5};
    pit->sim.lift=(SimLift){9,8,3,1,SIM_RETURNING,2,8,10};
    pit->sim.enemies[0]=(SimEnemy){6,8,SIM_THREAT_FUNGUS,8,4,1,5};
    pit->sim.truck_load=7;
    pit->crew=5;
    pit->order=4;
}

static void largest_book(void)
{
    sim_init(0x51a7);
    house_reset();
    campaign_start(mine_sim.seed);
    campaign_ready();
    house.condition=WORKING;
    house_enter();
    assert(R.ready && !R.looking);
    for (uint8_t i=0;i<PITS;++i) {
        R.site[i].owned=1;
        if (i) campaign_new_pit(i);
    }
    for (uint8_t i=0;i<PITS;++i) {
        fill_terrain(K+i);
        R.site[i].officer=i+1u;
        HRS.crew[i].assigned[0]=i+1u;
        HRS.crew[i].hands=3;
        HRS.crew[i].bunker=27u+i;
        HRS.plan[i]=(HoursPlanData){HP_YIELD,i+1u,42,2,5,8,1,1};
    }
    for (uint8_t i=0;i<STAFF;++i) {
        R.officer[i]=(Officer){i+1u,1,i%3u,6,1,ALIVE,3};
        HRS.leader[i]=(HoursLeader){i,30,2,4,50,50,1};
    }
    HRS.leader[0].talent=0x14;
    HRS.leader[0].xp=48;
    HRS.article=1;
    HRS.ratified=15;
    memset(HRS.hired,0xff,sizeof HRS.hired);
    for (uint8_t i=0;i<HOURS_POSTS;++i) HRS.office[i]=i+PITS+1u;
    for (uint8_t i=0;i<HOURS_CASES;++i) {
        uint8_t verdict=i%(CASE_LAST_VERDICT+1u);
        uint8_t bit=1u<<(i&7u);
        HRS.cases[i]=verdict;
        if (verdict>=CASE_CLOSED) HRS.relic[i>>3]|=bit;
        if (verdict==CASE_LAST_VERDICT) HRS.case_flags[i>>3]|=bit;
    }
    for (uint8_t i=0;i<HX_TOTAL;++i) HRS.science[i]=1;
    R.research=2;
    R.log[0]=(Chronicle){R.turn,EV_KILLED,HOME_PIT,HOURS_ARCHIVED_NAME+HOURS_CANDIDATES-1u};
    R.log[1]=(Chronicle){R.turn,EV_STUDY,HX_WARDING,1};
    HRS.quarter=3;
    hours_market_refresh();
    campaign_fetch(R.active);
    assert(hours_sane());
}

static void save_resume(const char *fixtures)
{
    memset(storage,0,sizeof storage);
    campaign_files();
    largest_book();
    assert(campaign_save()==OKAY && campaign_slot()==1 && !campaign_volatile());
    uint16_t size=word(META(1)+10);
    assert(size==sizeof R+PITS*MAX_HOURS_CLAIM);
    assert(META(1)[12]==7u && META(1)[2]==JOURNAL_VERSION);
    Realm expected=R;
    Claim mines[PITS];
    memcpy(mines,K,sizeof mines);
    memset(&R,0xa5,sizeof R);
    memset(K,0xa5,sizeof mines);
    assert(campaign_restore()==OKAY && !memcmp(&R,&expected,sizeof R));
    assert(!memcmp(K,mines,sizeof mines));
    assert(!memcmp(&mine_sim,&mines[R.active].sim,sizeof mine_sim));
    printf("PASS exact %u-byte v7 payload, 72 machines, 12 officers, cases, plans and crews\n",size);
    if (fixtures) {
        uint8_t frame[sizeof R+sizeof mines];
        memcpy(frame,&R,sizeof R);
        memcpy(frame+sizeof R,mines,sizeof mines);
        write_fixture(fixtures,"hours-full.sav",storage,sizeof storage);
        write_fixture(fixtures,"hours-full.bin",frame,sizeof frame);
    }

    META(1)[3]=255;
    META(1)[4]=0;
    seal(1,size);
    ++R.turn;
    assert(campaign_save()==OKAY && campaign_slot()==2);
    assert(META(2)[3]==0u && select_slot()==2);
    uint8_t replacement[SLOT_SIZE],oldest[SLOT_SIZE];
    memcpy(replacement,PAGE(2),SLOT_SIZE);
    memcpy(oldest,PAGE(1),SLOT_SIZE);
    memset(PAGE(2),0,SLOT_SIZE);
    META(2)[1]=replacement[LIMIT+1u];
    for (uint16_t pos=0;pos<size;++pos) {
        PAGE(2)[pos]=replacement[pos];
        assert(select_slot()==1);
    }
    const uint8_t metadata[]={2,3,4,7,8,9,10,11,12,5,6};
    for (unsigned i=0;i<sizeof metadata;++i) {
        uint8_t pos=metadata[i];
        META(2)[pos]=replacement[LIMIT+pos];
        assert(select_slot()==1);
    }
    META(2)[0]=replacement[LIMIT];
    assert(select_slot()==2);

    campaign_damage_slot(2);
    assert(campaign_restore()==OKAY && campaign_slot()==1 && R.turn==expected.turn);
    memcpy(PAGE(2),replacement,SLOT_SIZE);
    PAGE(2)[offsetof(Realm,hours)+offsetof(Hours,quarter)]=0xff;
    seal(2,size);
    assert(select_slot()==1);
    const struct { unsigned field; uint8_t value; } corrupt[]={
        {offsetof(Hours,leader)+offsetof(HoursLeader,talent),0x74},
        {offsetof(Hours,leader)+offsetof(HoursLeader,talent),0x10},
        {offsetof(Hours,leader)+offsetof(HoursLeader,xp),47},
        {offsetof(Hours,article),5},
        {offsetof(Hours,ratified),0},
        {offsetof(Hours,ratified),16},
        {offsetof(Hours,acclaim),1}
    };
    for (unsigned i=0;i<sizeof corrupt/sizeof corrupt[0];++i) {
        memcpy(PAGE(2),replacement,SLOT_SIZE);
        PAGE(2)[offsetof(Realm,hours)+corrupt[i].field]=corrupt[i].value;
        seal(2,size);
        assert(select_slot()==1);
    }
    memcpy(PAGE(2),replacement,SLOT_SIZE);
    PAGE(2)[offsetof(Realm,log)+offsetof(Chronicle,value)]=HOURS_ARCHIVED_NAME+HOURS_CANDIDATES;
    seal(2,size);
    assert(select_slot()==1);
    memcpy(PAGE(2),replacement,SLOT_SIZE);
    PAGE(2)[sizeof(Realm)+FIXED_BYTES]=0x70;
    seal(2,size);
    META(1)[0]=0;
    House accounts=house;
    SimState running=mine_sim;
    assert(campaign_restore()==NO_SAVE);
    assert(!memcmp(&R,&expected,sizeof R) && !memcmp(K,mines,sizeof mines));
    assert(!memcmp(&house,&accounts,sizeof house) && !memcmp(&mine_sim,&running,sizeof mine_sim));
    memcpy(PAGE(1),oldest,SLOT_SIZE);
    campaign_files();
    uint8_t dormant_pit=(R.active+1u)%PITS;
    memset(K[dormant_pit].terrain,1,sizeof K[dormant_pit].terrain);
    assert(campaign_save()==NO_ROOM && campaign_slot()==1);
    assert(!memcmp(PAGE(1),oldest,SLOT_SIZE) && !valid(2));
    assert(campaign_restore()==OKAY && !memcmp(K,mines,sizeof mines));
    printf("PASS %u torn prefixes, corrupt data and malformed replacement isolation\n",
           size+(unsigned)sizeof metadata);

    uint8_t image[sizeof storage];
    memcpy(image,storage,sizeof storage);
    temporary=1;
    assert(campaign_save()==OKAY && campaign_volatile());
    assert(!memcmp(image,storage,sizeof storage));
    memset(&R,0xcc,sizeof R);
    memset(K,0xcc,sizeof mines);
    assert(campaign_restore()==OKAY && !memcmp(&R,&expected,sizeof R));
    assert(!memcmp(K,mines,sizeof mines));
    assert(!memcmp(&mine_sim,&mines[R.active].sim,sizeof mine_sim));
    printf("PASS %lu-byte temporary bookmark with all claims and no SRAM writes\n",
           (unsigned long)(sizeof R+PITS*BOOKMARK_CLAIM));
}

int main(int argc,char **argv)
{
    assert(argc==1 || argc==2);
    const char *fixtures=argc==2 ? argv[1] : NULL;
    imports(fixtures);
    save_resume(fixtures);
    return 0;
}
