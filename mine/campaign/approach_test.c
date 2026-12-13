/* ONO-132. Compare the survey with a forward, multi-source flood and
 * compare the first offer with a real order on the same holding. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "album.h"
#include "streets.h"
#include "face.h"

Album album;
static StreetTile town[STREET_CELLS];
static unsigned distance[STREET_CELLS];
static unsigned checked,detours,borders,bridges,blocked,longest,cards,widest;

static unsigned taxi(int a,int b)
{
    return abs(a%13-b%13)+abs(a/13-b/13);
}

/* Begin at every House block and workshop. Only the very first side
 * can be in a neighbouring ward. Every other link is a new local deed. */
static void flood(void)
{
    unsigned queue[STREET_CELLS],end=0;
    for (unsigned i=0;i<STREET_CELLS;++i) {
        street_tile(i,town+i);
        distance[i]=town[i].held ? 0 : NONE;
        if (town[i].held) queue[end++]=i;
    }
    for (unsigned i=0;i<end;++i) {
        int c=queue[i],around[]={c-1,c+1,c-13,c+13};
        for (unsigned j=0;j<4;++j) {
            int n=around[j];
            if (n<0 || n>=STREET_CELLS || taxi(c,n)!=1 || distance[n]!=NONE) continue;
            const StreetTile *t=town+n;
            if (t->kind==ST_HALL || t->kind==ST_CANAL || t->kind==ST_MARSH) continue;
            if (!town[c].held && t->ward!=town[c].ward) continue;
            distance[n]=distance[c]+1;
            queue[end++]=n;
        }
    }
}

static void card(uint8_t page,uint8_t goal)
{
    memset(&U,0,sizeof U);
    U.page=page;
    U.ref=goal;
    if (page==PG_APPROACH) page_approach();
    else page_blocks();
    ++cards;
    assert(!U.invalid && U.choices && U.choices<=12);
    for (unsigned i=0;i<U.choices;++i) {
        assert(U.row[i]<17 && (!i || U.row[i]>U.row[i-1]));
        assert(U.style[U.row[i]]==4 && U.line[U.row[i]][0]);
        if (page==PG_APPROACH) assert(U.opcode[i]<OP_ACTION);
    }
    for (unsigned i=0;i<18;++i) {
        if (!U.line[i][0]) continue;
        unsigned width=U.style[i]==4 ? 14 : i==17 ? 0 : 5;
        for (const char *s=U.line[i];*s;++s) {
            assert(*s>=32 && *s<=124);
            width+=advance[*s-32];
        }
        --width;
        if (width>widest) widest=width;
        if (width>159) {
            fprintf(stderr,"Seed %04x lot %u row %u at %u pixels: %s\n",R.seed,goal,i,width,U.line[i]);
            abort();
        }
    }
}

static void check(unsigned goal,unsigned render)
{
    StreetRoute route;
    street_approach(goal,&route);
    ++checked;
    if (render) card(PG_APPROACH,goal);
    if (!distance[goal] || distance[goal]==NONE) {
        assert(!route.count && route.from==NONE);
        if (render) assert(U.opcode[0]!=PG_BLOCK);
        ++blocked;
        return;
    }
    assert(route.count==distance[goal] && route.count<=ST_ROUTE_MAX);
    unsigned at=route.from;
    assert(at<STREET_CELLS && town[at].held);
    if (route.count>longest) longest=route.count;
    detours+=route.count>taxi(at,goal);
    borders+=town[at].ward!=town[goal].ward;
    for (unsigned i=0;i<route.count;++i) {
        unsigned next=route.lots[i];
        assert(next<STREET_CELLS && taxi(at,next)==1 && distance[next]==i+1);
        assert(town[next].ward==town[goal].ward && !town[next].held);
        bridges+=town[next].kind==ST_BRIDGE;
        at=next;
    }
    assert(at==goal);
    if (!render) return;
    uint8_t first=route.lots[0];
    StreetQuote q;
    street_quote(first,&q);
    assert(q.sides && q.cost && U.opcode[0]==PG_BLOCK && U.param[0]==first);
    assert((strstr(U.line[11],"+1 support")!=NULL)==q.support);
    char offer[40];
    snprintf(offer,sizeof offer,"Inspect %c%u    $%u",'A'+first/13,first%13+1u,q.cost);
    assert(!strcmp(U.line[14],offer));
    assert(U.opcode[1]==OP_LOCATE && U.param[1]==first);
    if (route.count>1) {
        assert(U.opcode[2]==OP_LOCATE && U.param[2]==goal);
        card(PG_BLOCK,goal);
        assert(U.opcode[0]==OP_LOCATE && U.opcode[1]==PG_APPROACH && U.param[1]==goal);
    }
    card(PG_BLOCK,first);
    assert(U.opcode[0]==OP_REVIEW+ACT_BLOCK && U.param[0]==first);
}

static void sweep(int all)
{
    for (unsigned seed=0;seed<65536;++seed) {
        campaign_start(seed);
        R.where=CITY;
        R.turn=65535;
        R.cash=(seed&1) ? 65535 : 0;
        R.crisis=1;
        R.clock=33;
        for (unsigned w=0;w<WARDS;++w) {
            R.site[DISTRICT+w].owned=1;
            R.votes[w]=1;
        }
        for (R.city_stage=0;R.city_stage<3;++R.city_stage) {
            flood();
            Realm before;
            memcpy(&before,&R,sizeof R);
            /* Check all four farthest lots on every deed. Render every
             * address on 256 plans. With --all check all cells on all
             * deeds against the flood, keeping the same rendered set. */
            unsigned render=(uint16_t)(seed*40503u)<256u;
            unsigned far[WARDS]={0},length[WARDS]={0};
            for (unsigned c=0;c<STREET_CELLS;++c) {
                unsigned w=town[c].ward;
                if (distance[c]!=NONE && distance[c]>length[w]) {
                    length[w]=distance[c];
                    far[w]=c;
                }
                if (all || render) check(c,render);
            }
            for (unsigned w=0;w<WARDS;++w) {
                assert(length[w]);
                check(far[w],0);
            }
            assert(!memcmp(&before,&R,sizeof R));
        }
    }
}

static void refused(uint8_t goal)
{
    StreetRoute route;
    street_approach(goal,&route);
    assert(!route.count && route.from==NONE);
    card(PG_APPROACH,goal);
    assert(U.opcode[0]!=PG_BLOCK);
}

static void orders(void)
{
    campaign_start(0x51a7);
    R.ready=1;
    R.where=CITY;
    R.home=R.posts[CITY];
    R.cash=3000;
    R.month=0;
    refused(26);
    assert(campaign_act(ACT_BUY,DISTRICT)==OKAY);
    R.site[DISTRICT].timer=200;
    R.city_stage=2;
    R.where=HOME_PIT;
    refused(26);
    R.where=CITY;
    R.site[DISTRICT].fault=RUIN;
    refused(26);
    R.site[DISTRICT].fault=CLEAR;
    R.votes[0]=0;
    refused(26);
    R.votes[0]=1;
    for (unsigned i=STREET_CELLS;i<=255;++i) refused(i);
    for (uint8_t n=3;n;--n) {
        StreetRoute route;
        street_approach(26,&route);
        assert(route.count==n && route.lots[0]==25+n);
        card(PG_APPROACH,26);
        assert(U.param[0]==25+n && U.opcode[0]==PG_BLOCK);
        unsigned turn=R.turn;
        StreetQuote q;
        street_quote(25+n,&q);
        assert(campaign_act(ACT_BLOCK,25+n)==OKAY);
        assert(R.turn==turn+1 && R.act_cost==q.cost && street_sane());
    }
    refused(26);
    assert(!strcmp(U.line[4],"Goal held   C1"));
    puts("PASS three C4-C1 purchases repriced after each shift, closed and completed routes withdrawn");
}

static void holdings(void)
{
    /* Expand from multiple sources through a real ward boundary. Keep
     * the geometry fixed to isolate the effect of each additional deed. */
    for (unsigned seed=0;seed<32;++seed) {
        campaign_start(seed*40503u);
        R.where=CITY;
        R.city_stage=2;
        for (unsigned w=0;w<WARDS;++w) {
            R.site[DISTRICT+w].owned=1;
            R.votes[w]=2;
        }
        for (unsigned i=0;i<50;++i) {
            flood();
            for (unsigned c=0;c<STREET_CELLS;++c) check(c,i%10==0);
            unsigned c=(seed+i*73u)%STREET_CELLS;
            for (unsigned n=0;n<STREET_CELLS && distance[c]!=1;++n)
                c=(c+1)%STREET_CELLS;
            assert(distance[c]==1);
            R.blocks[c>>3]|=1u<<(c&7);
            ++R.city_data[town[c].ward];
            assert(street_sane());
        }
    }
}

int main(int argc,char **argv)
{
    if (argc>2 || (argc==2 && strcmp(argv[1],"--all"))) {
        fprintf(stderr,"Usage: %s [--all]\n",argv[0]);
        return 2;
    }
    orders();
    holdings();
    sweep(argc==2);
    assert(detours && bridges && borders && blocked && longest<=20);
    printf("PASS 65536 deeds, three stages, %u goals, %u blocked or held, longest %u\n",
           checked,blocked,longest);
    printf("PASS %u detours, %u links over bridges, %u starts in a neighbouring ward\n",
           detours,bridges,borders);
    printf("PASS %u cards, right edge %u/160 pixels, inspection before review\n",cards,widest);
    return 0;
}
