/* The original deed ends after six officers. Insert the additional slots
 * there, then copy the remainder at its original version's exact length. */
typedef char LegacyHoursLayout[STAFF==12 && OFFICER_GROWTH==42u &&
    LEGACY_BYTES==912u && V5_BYTES==1008u && V6_BYTES==1013u &&
    sizeof(Realm)<=1344u ? 1 : -1];

static uint16_t read_hours(const uint8_t *data,uint16_t end,uint8_t version)
{
    uint16_t n;
    switch (version) {
    case PRIOR: n=LEGACY_BYTES; break;
    case VERSION: n=V5_BYTES; break;
    case TRIAL_VERSION: n=V6_BYTES; break;
    case JOURNAL_VERSION: n=sizeof(R); break;
    default: return 0;
    }
    if (n>end || end>LIMIT) return 0;
    if (version==JOURNAL_VERSION) {
        memcpy(&R,data,n);
    } else {
        const uint16_t split=offsetof(Realm,log)-OFFICER_GROWTH;
        uint8_t *book=(uint8_t *)&R;
        memset(book,0,sizeof(R));
        memcpy(book,data,split);
        memcpy(book+split+OFFICER_GROWTH,data+split,n-split);
        if ((version==PRIOR && R.home>=HEXES) || !trial_sane()) return 0;
        hours_init(1);
    }
    return n;
}

/* Preserve the editable cell data, including structure flags. An occupied
 * cell takes one nibble for a plain floor, two for ore stocks 1..127, or
 * three for a floor with a structure. Track state 3 is unused, so a 3
 * nibble introduces the full six flags. No structure consumes more
 * than two pads per machine (an arc anchor and its capacitor). */
enum {
    STRUCTURED_PAD=3, ORE_NIBBLE=8,
    MAX_STRUCTURE_CELLS=SIM_MACHINE_CAPACITY*2,
    MAX_HOURS_CLAIM=FIXED_BYTES+(MAX_PADS+1u)/2u+MAX_ORE+MAX_STRUCTURE_CELLS
};
typedef char HoursPadLayout[WORLD_CELL_FLOOR==128u && WORLD_CELL_FLAGS==63u &&
    WORLD_PAD_STRUCTURE==7u && WORLD_PAD_TRACK==24u && WORLD_PAD_LAMP==32u ? 1 : -1];
typedef char HoursJournalFits[sizeof(Realm)+PITS*MAX_HOURS_CLAIM<=LIMIT ? 1 : -1];

typedef struct {
    uint16_t at, stop;
    uint8_t half, byte;
} MineStream;

static uint8_t put_nibble(volatile uint8_t *data,MineStream *stream,uint8_t code)
{
    if (stream->at>=stream->stop) return NO_ROOM;
    if (!stream->half) {
        stream->byte=code<<4;
        stream->half=1;
        return OKAY;
    }
    code|=stream->byte;
    volatile uint8_t *dest=data+stream->at++;
    *dest=code;
    stream->half=0;
    return stored(dest,&code,1u) ? OKAY : CANNOT_SAVE;
}

static uint8_t get_nibble(const uint8_t *data,MineStream *stream)
{
    if (stream->at>=stream->stop) return 0xff;
    if (!stream->half) {
        stream->byte=data[stream->at];
        stream->half=1;
        return stream->byte>>4;
    }
    ++stream->at;
    stream->half=0;
    return stream->byte&15u;
}

static uint8_t put_cell(volatile uint8_t *data,MineStream *stream,uint8_t value)
{
    if (value<WORLD_CELL_FLOOR) {
        uint8_t result=put_nibble(data,stream,ORE_NIBBLE|(value>>4));
        if (result) return result;
        return put_nibble(data,stream,value&15u);
    }
    if ((value&WORLD_CELL_TAG)!=WORLD_CELL_FLOOR ||
        (value&WORLD_PAD_TRACK)==WORLD_PAD_TRACK) return NO_ROOM;
    uint8_t flags=value&WORLD_CELL_FLAGS;
    if (flags&WORLD_PAD_STRUCTURE) {
        if ((flags&WORLD_PAD_STRUCTURE)==WORLD_PAD_STRUCTURE) return NO_ROOM;
        uint8_t result=put_nibble(data,stream,STRUCTURED_PAD);
        if (result) return result;
        result=put_nibble(data,stream,flags>>4);
        if (result) return result;
        return put_nibble(data,stream,flags&15u);
    }
    return put_nibble(data,stream,flags>>3);
}

static uint8_t get_cell(const uint8_t *data,MineStream *stream)
{
    uint8_t code=get_nibble(data,stream);
    if (code>15u) return 0;
    if (code>=ORE_NIBBLE) {
        uint8_t low=get_nibble(data,stream);
        return low<=15u ? ((code&7u)<<4)|low : 0;
    }
    if (code==STRUCTURED_PAD) {
        uint8_t high=get_nibble(data,stream);
        uint8_t low=get_nibble(data,stream);
        if (high>3u || low>15u) return 0;
        uint8_t flags=(high<<4)|low;
        uint8_t structure=flags&WORLD_PAD_STRUCTURE;
        if (!structure || structure==WORLD_PAD_STRUCTURE ||
            (flags&WORLD_PAD_TRACK)==WORLD_PAD_TRACK) return 0;
        return WORLD_CELL_FLOOR|flags;
    }
    if (code==7u) return 0;
    return WORLD_CELL_FLOOR|(code<<3);
}

static uint16_t pack_hours(uint8_t *data,uint16_t at,const Claim *pit)
{
    if (at>LIMIT-MAX_HOURS_CLAIM) return LIMIT+1u;
    MineStream stream={at+FIXED_BYTES,at+MAX_HOURS_CLAIM,0,0};
    memcpy(data+at,&pit->sim,sizeof(SimState));
    if (!stored(data+at,&pit->sim,sizeof(SimState))) return WRITE_FAULT;
    at+=sizeof(SimState);
    const uint8_t *tail=(const uint8_t *)pit+offsetof(Claim,surface);
    memcpy(data+at,tail,TAIL_BYTES);
    if (!stored(data+at,tail,TAIL_BYTES)) return WRITE_FAULT;
    volatile uint8_t *map=data+at+TAIL_BYTES;
    for (uint8_t y=WORLD_FIRST_LEVEL_Y;y<=WORLD_LAST_LEVEL_Y+1u;++y) {
        const uint8_t *cell=pit->terrain[y]+WORLD_GALLERY_LEFT;
        for (uint8_t side=0;side<2;++side) {
            uint8_t mask=0;
            for (uint8_t bit=1;bit;bit<<=1) {
                uint8_t value=*cell++;
                if (!value || value==WORLD_CELL_HEADROOM) continue;
                uint8_t result=put_cell(data,&stream,value);
                if (result) return result==CANNOT_SAVE ? WRITE_FAULT : LIMIT+1u;
                mask|=bit;
            }
            *map=mask;
            if (!stored(map,&mask,1u)) return WRITE_FAULT;
            ++map;
            ++cell;
        }
    }
    if (stream.half) {
        uint8_t result=put_nibble(data,&stream,0);
        if (result) return result==CANNOT_SAVE ? WRITE_FAULT : LIMIT+1u;
    }
    return stream.at;
}

static uint16_t unpack_hours(const uint8_t *data,uint16_t at,uint16_t end,Claim *pit)
{
    if (at>end || end>LIMIT || (uint16_t)(end-at)<FIXED_BYTES) return LIMIT+1u;
    MineStream stream={at+FIXED_BYTES,at+MAX_HOURS_CLAIM,0,0};
    if (stream.stop>end) stream.stop=end;
    memcpy(&pit->sim,data+at,sizeof(SimState));
    at+=sizeof(SimState);
    memcpy((uint8_t *)pit+offsetof(Claim,surface),data+at,TAIL_BYTES);
    const uint8_t *map=data+at+TAIL_BYTES;
    if (pit->depth<WORLD_FIRST_LEVEL_Y || pit->depth>WORLD_LAST_LEVEL_Y ||
        (pit->depth-WORLD_FIRST_LEVEL_Y)%WORLD_SINK_STEP) return LIMIT+1u;
    memset(pit->terrain,WORLD_CELL_SKY,WORLD_W*(WORLD_SURFACE_Y+1u));
    memset(pit->terrain[WORLD_SURFACE_Y+1u],WORLD_CELL_SURFACE,WORLD_W);
    memset(pit->terrain[WORLD_SURFACE_Y+2u],0,WORLD_W*(WORLD_H-WORLD_SURFACE_Y-2u));
    for (uint8_t y=0;y<=pit->depth;++y) pit->terrain[y][SHAFT_X]=WORLD_CELL_SHAFT;
    for (uint8_t y=WORLD_FIRST_LEVEL_Y;y<=WORLD_LAST_LEVEL_Y+1u;++y) {
        uint8_t *cell=(uint8_t *)&pit->terrain+y*WORLD_W+WORLD_GALLERY_LEFT;
        for (uint8_t side=0;side<2;++side) {
            uint8_t mask=*map++;
            for (uint8_t bit=1;bit;bit<<=1,++cell) {
                if (!(mask&bit)) continue;
                uint8_t value=get_cell(data,&stream);
                if (!value) return LIMIT+1u;
                if (value>=WORLD_CELL_FLOOR) {
                    if (y>pit->depth || *(cell-WORLD_W) ||
                        *(cell-2u*WORLD_W)>=WORLD_CELL_FLOOR) return LIMIT+1u;
                    *(cell-WORLD_W)=WORLD_CELL_HEADROOM;
                }
                *cell=value;
            }
            ++cell;
        }
    }
    if (stream.half && get_nibble(data,&stream)!=0) return LIMIT+1u;
    return stream.at;
}
