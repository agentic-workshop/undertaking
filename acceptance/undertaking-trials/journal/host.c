/* Reuse the sourced fixtures and the production codec from the Classic test. */
#define main classic_journal_tests
#include "journal_test.c"
#undef main

#define TWO_PIT "../acceptance/undertaking-balance/pad/visits/shift-24.sav"
#define STAFFED "../acceptance/undertaking-pit-books/orders/tonic/shift-23-staffed.sav"

static void read_battery(const char *path)
{
    FILE *file=fopen(path,"rb");
    assert(file);
    assert(fread(storage,1,sizeof storage,file)==sizeof storage);
    assert(fgetc(file)==EOF);
    assert(!fclose(file));
}

#ifdef MINE_TRIAL
static void write_fixture(const char *path,const void *data,size_t size)
{
    FILE *file=fopen(path,"wb");
    assert(file);
    assert(fwrite(data,1,size,file)==size);
    assert(!fclose(file));
}

/* Use the format's bitwise reference CRC to build fixtures independently of
 * the compiled journal's nibble-table implementation. */
static uint16_t reference_crc(const uint8_t *data,uint16_t n,uint16_t sum)
{
    while (n--) {
        sum^=(uint16_t)*data++<<8;
        for (uint8_t bit=0;bit<8;++bit)
            sum=(sum<<1)^((sum&0x8000u) ? 0x1021u : 0u);
    }
    return sum;
}

static void seal(uint8_t slot)
{
    volatile uint8_t *h=META(slot);
    uint16_t sum=reference_crc(PAGE(slot),word(h+10),0xffffu);
    sum=reference_crc(PAGE(slot)+LIMIT+7,6,sum^h[3]^(h[2]==4u ? 0u : h[2]));
    h[5]=(uint8_t)sum;
    h[6]=sum>>8;
    assert(valid(slot));
}

static void trial_fields_clear(void)
{
    const uint8_t empty[5]={0};
    assert(!memcmp((const uint8_t *)&R+V5_BYTES,empty,sizeof empty));
}

static void restore_expected(uint8_t slot,uint8_t legacy)
{
    campaign_files();
    assert(!trial_imported() && campaign_slot()==slot);
    assert(campaign_restore()==OKAY && campaign_slot()==slot);
    assert(trial_imported()==legacy);
    assert(R.turn==campaign_saved_turn());
}

static void r8_pair(const char *path)
{
    uint8_t original[sizeof storage],replacement[SLOT_SIZE];
    read_battery(STAFFED);
    memcpy(original,storage,sizeof original);
    restore_expected(2,1);
    assert(R.turn==23 && R.site[RED_PIT].owned && R.site[DISTRICT+1].officer==2);
    trial_fields_clear();
    assert(!memcmp(original,storage,sizeof storage));

    read_battery(TWO_PIT);
    memcpy(original,storage,sizeof original);
    restore_expected(1,1);
    assert(R.turn==24 && R.site[RED_PIT].owned && !R.site[DEEP_PIT].owned);
    assert(!memcmp(&R,PAGE(1),V5_BYTES));
    trial_fields_clear();
    assert(!memcmp(original,storage,sizeof storage));
    Claim mines[PITS];
    memcpy(mines,K,sizeof mines);

    R.turn++;
    R.trial_rules=T_ALL;
    R.trial_chapel=3;
    R.trial_permit[HOME_PIT]=PERMIT_DONE;
    R.trial_permit[RED_PIT]=PERMIT_REVIEW;
    assert(campaign_save()==OKAY && campaign_slot()==2 && META(2)[2]==6);
    assert(!memcmp(original,PAGE(1),SLOT_SIZE));
    assert(word(META(2)+10)==word(META(1)+10)+5u);
    Realm signed_terms=R;
    restore_expected(2,0);
    assert(!memcmp(&R,&signed_terms,sizeof R) && !memcmp(K,mines,2u*sizeof *K));
    write_fixture(path,storage,sizeof storage);

    memcpy(replacement,PAGE(2),sizeof replacement);
    memcpy(PAGE(2),original+SLOT_SIZE,SLOT_SIZE);
    assert(select_slot()==1);
    META(2)[0]=0;
    assert(select_slot()==1);
    for (uint16_t i=0;i<word(replacement+LIMIT+10u);++i) {
        PAGE(2)[i]=replacement[i];
        assert(select_slot()==1);
    }
    const uint8_t header_order[]={2,3,4,7,8,9,10,11,12,5,6};
    for (uint8_t i=0;i<sizeof header_order;++i) {
        uint8_t j=header_order[i];
        META(2)[j]=replacement[LIMIT+j];
        assert(select_slot()==1);
    }
    restore_expected(1,1);
    META(2)[0]=replacement[LIMIT];
    restore_expected(2,0);
    PAGE(2)[V5_BYTES]^=1;
    assert(!valid(2));
    restore_expected(1,1);
    trial_fields_clear();
    assert(!memcmp(original,PAGE(1),SLOT_SIZE));
    printf("PASS paired release v5 journals, v6 resume, %u torn prefixes and v5 fallback\n",
           word(replacement+LIMIT+10u)+12u);
}

static void v4_bridge(void)
{
    uint8_t original[SLOT_SIZE];
    read_battery(TWO_PIT);
    uint16_t size=word(META(1)+10);
    memmove(PAGE(1)+LEGACY_BYTES,PAGE(1)+V5_BYTES,size-V5_BYTES);
    size-=V5_BYTES-LEGACY_BYTES;
    memset(PAGE(1)+size,0xb5,LIMIT-size);
    META(1)[2]=4;
    META(1)[10]=(uint8_t)size;
    META(1)[11]=size>>8;
    seal(1);
    memcpy(original,PAGE(1),SLOT_SIZE);
    memset(PAGE(2),0,SLOT_SIZE);

    restore_expected(1,1);
    assert(!memcmp(&R,PAGE(1),LEGACY_BYTES));
    const uint8_t empty[sizeof(Realm)-LEGACY_BYTES]={0};
    assert(!memcmp((const uint8_t *)&R+LEGACY_BYTES,empty,sizeof empty));
    Claim mines[2];
    memcpy(mines,K,sizeof mines);
    R.trial_rules=T_SEAMS;
    assert(campaign_save()==OKAY && campaign_slot()==2 && META(2)[2]==6);
    assert(!memcmp(original,PAGE(1),SLOT_SIZE));
    restore_expected(2,0);
    assert(R.trial_rules==T_SEAMS && !memcmp(K,mines,sizeof mines));

    /* Recompute the old checksum after declaring the new field positions.
     * A payload with the wrong prefix must still fail to decode. */
    META(2)[2]=5;
    seal(2);
    restore_expected(1,1);
    trial_fields_clear();
    assert(!memcmp(K,mines,sizeof mines));
    puts("PASS v4 prefix migration, untouched mines and mixed v4/v6 fallback");
}

static void invalid_fields(void)
{
    read_battery(TWO_PIT);
    restore_expected(1,1);
    R.where=CHAPEL;
    R.home=R.posts[CHAPEL];
    R.trial_rules=T_ALL;
    assert(campaign_save()==OKAY && campaign_slot()==2);
    uint8_t scratch[SLOT_SIZE];
    memcpy(scratch,PAGE(2),sizeof scratch);
    const size_t offsets[]={
        offsetof(Realm,trial_rules),offsetof(Realm,trial_chapel),
        offsetof(Realm,trial_permit)+HOME_PIT,offsetof(Realm,trial_permit)+RED_PIT,
        offsetof(Realm,trial_permit)+DEEP_PIT
    };
    unsigned rejected=0;
    for (unsigned i=0;i<sizeof offsets/sizeof *offsets;++i) {
        for (unsigned value=0;value<256;++value) {
            PAGE(2)[offsets[i]]=value;
            seal(2);
            uint8_t okay;
            if (i==0) okay=value<=T_ALL;
            else if (i==1)
                okay=value<=TRIAL_CHAPEL_MAX ||
                    (value>TRIAL_OFFERED && value<=TRIAL_OFFERED+TRIAL_CHAPEL_MAX);
            else if (i==4) okay=value==PERMIT_NONE;
            else okay=value<=PERMIT_REVIEW;
            assert(select_slot()==(okay ? 2 : 1));
            rejected+=!okay;
        }
        memcpy(PAGE(2),scratch,sizeof scratch);
    }
    /* A recognised field can still be incompatible with another field. */
    PAGE(2)[offsets[0]]=T_STEWARD;
    PAGE(2)[offsets[1]]=1;
    seal(2);
    assert(select_slot()==1);
    PAGE(2)[offsets[0]]=T_CHAPEL;
    PAGE(2)[offsets[2]]=1;
    seal(2);
    assert(select_slot()==1);
    memcpy(PAGE(2),PAGE(1),SLOT_SIZE);
    uint16_t original_size=word(META(2)+10);
    memmove(PAGE(2)+sizeof R,PAGE(2)+V5_BYTES,original_size-V5_BYTES);
    memcpy(PAGE(2)+V5_BYTES,scratch+V5_BYTES,sizeof R-V5_BYTES);
    uint16_t size=original_size+sizeof R-V5_BYTES;
    META(2)[2]=6;
    META(2)[3]=2;
    META(2)[4]=(uint8_t)~2u;
    META(2)[10]=(uint8_t)size;
    META(2)[11]=size>>8;
    PAGE(2)[offsets[1]]=TRIAL_OFFERED|1;
    seal(2);
    assert(select_slot()==1);

    META(1)[0]=0;
    Realm before=R;
    Claim mines[PITS];
    memcpy(mines,K,sizeof mines);
    assert(campaign_restore()==NO_SAVE && !trial_imported());
    assert(!memcmp(&R,&before,sizeof R) && !memcmp(K,mines,sizeof mines));
    META(1)[0]=0x55;
    restore_expected(1,1);
    R.trial_rules=T_CHAPEL;
    R.trial_chapel=TRIAL_OFFERED|1;
    memcpy(scratch,PAGE(2),sizeof scratch);
    assert(campaign_save()==CANNOT_SAVE && campaign_slot()==1);
    assert(!memcmp(scratch,PAGE(2),SLOT_SIZE));
    printf("PASS %u malformed Trial byte values, three incompatible states and atomic refusal\n",
           rejected);
}

static void three_pits(const char *battery,const char *checkpoint)
{
    erase();
    large(0x51a7,3);
    R.where=CHAPEL;
    R.home=R.posts[CHAPEL];
    R.trial_rules=T_ALL;
    R.trial_chapel=TRIAL_OFFERED|TRIAL_CHAPEL_MAX;
    R.trial_permit[HOME_PIT]=1;
    R.trial_permit[RED_PIT]=PERMIT_DONE;
    R.trial_permit[DEEP_PIT]=PERMIT_REVIEW;
    assert(campaign_save()==OKAY);
    Realm before=R;
    Claim mines[PITS];
    memcpy(mines,K,sizeof mines);
    for (uint8_t i=0;i<PITS;++i)
        assert(mines[i].depth==WORLD_LAST_LEVEL_Y && mines[i].sim.machine_count==SIM_MACHINE_CAPACITY);
    memset(&R,0xff,sizeof R);
    memset(K,0xff,sizeof mines);
    restore_expected(1,0);
    assert(!memcmp(&R,&before,sizeof R) && !memcmp(K,mines,sizeof mines));
    assert(word(META(1)+10)<=sizeof R+PITS*MAX_CLAIM && META(1)[12]==7);
    write_fixture(battery,storage,sizeof storage);
    uint8_t frame[sizeof R+sizeof mines];
    memcpy(frame,&R,sizeof R);
    memcpy(frame+sizeof R,mines,sizeof mines);
    write_fixture(checkpoint,frame,sizeof frame);
    printf("PASS three full-depth pits and %u machines, v6 payload %u bytes\n",
           PITS*SIM_MACHINE_CAPACITY,word(META(1)+10));
}
#endif

int main(int argc,char **argv)
{
#ifdef MINE_TRIAL
    assert(argc==4);
    assert(sizeof(Realm)==1013 && sizeof(Claim)==1721 && LEGACY_BYTES==912 && V5_BYTES==1008);
    assert(sizeof(Realm)+PITS*MAX_CLAIM==3998);
    assert(sizeof(Realm)+sizeof K==6176);
    r8_pair(argv[1]);
    v4_bridge();
    invalid_fields();
    three_pits(argv[2],argv[3]);
    rollover();
#else
    assert(argc==2);
    read_battery(argv[1]);
    assert(META(1)[2]==5 && META(2)[2]==6);
    uint8_t before[sizeof storage];
    memcpy(before,storage,sizeof before);
    campaign_files();
    assert(campaign_slot()==1 && campaign_restore()==OKAY && R.turn==24);
    assert(!memcmp(before,storage,sizeof storage));
    META(1)[0]=0;
    campaign_files();
    assert(campaign_restore()==NO_SAVE);
    puts("PASS Classic uses retained v5 and refuses v6-only on a separate copy");
#endif
    return 0;
}
