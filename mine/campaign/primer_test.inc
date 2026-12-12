/* Walk the real page links, including the row back to a live decision.
 * A read cannot spend money, move the map cursor, acknowledge mail or
 * disclose an incident still on the road. */
#include "primer.h"
#include "type.h"

static uint8_t primer_find(uint8_t page,uint8_t ref)
{
    for (uint8_t i=0;i<U.choices;++i)
        if (U.opcode[i]==page && U.param[i]==ref) return i;
    assert(0 && "missing primer link");
    return 0;
}

static void primer_return(uint8_t i,const Realm *before)
{
    uint8_t page=U.page,ref=U.ref,to=U.opcode[i],arg=U.param[i];
    U.cursor=i;
    page_key(UI_A);
    page_build();
    assert(U.page==to && U.ref==arg && U.depth==1);
    page_key(UI_B);
    page_build();
    assert(U.page==page && U.ref==ref && U.cursor==i && !U.depth);
    assert(!memcmp(&R,before,sizeof R));
}

static void primer_test(void)
{
    unsigned links=0;
    for (unsigned seed=0;seed<256;++seed) {
        campaign_start((uint16_t)(0x51a7u+40503u*seed));
        R.cash=65535;
        R.turn=54321;
        R.leverage=99;
        R.unread=1;
        memset(R.inventory,99,sizeof R.inventory);
        for (uint8_t city=0;city<2;++city) {
            R.where=city ? CITY : HOME_PIT;
            R.home=R.posts[R.where];
            R.focus=(R.home+1u)%HEXES;
            Realm before;
            memcpy(&before,&R,sizeof R);
            memset(&U,0,sizeof U);
            card(PG_GUIDE,0);
            primer_return(primer_find(PG_PRIMER,PR_INDEX),&before);
            if (city) for (uint8_t g=0;g<GOODS;++g) {
                card(PG_GOOD,g);
                primer_return(primer_find(PG_PRIMER,PR_CINDER+g),&before);
            }

            uint8_t seen[PR_TOTAL]={1},queue[PR_TOTAL]={PR_INDEX},count=1;
            for (uint8_t n=0;n<count;++n) {
                uint8_t ref=queue[n];
                card(PG_PRIMER,ref);
                if (ref>=PR_CINDER && ref<=PR_SEAL) {
                    uint8_t g=ref-PR_CINDER;
                    assert(!strcmp(U.line[0],wares[g]));
                    primer_find(city ? PG_GOOD : PG_RIDE,city ? g : R.posts[CITY]);
                    primer_find(PG_RECIPES,g);
                    if (g<RAW) {
                        for (uint8_t pit=0;pit<PITS;++pit)
                            if (R.mineral[pit]==g) assert(strstr(U.line[3],site(pit)));
                    } else {
                        assert(strstr(U.line[3],wards[g-GLASS]));
                        for (uint8_t j=0;j<2;++j)
                            assert(strstr(U.line[4],wares[campaign_supplies(g,j)]));
                    }
                }
                for (uint8_t i=0;i<U.choices;++i) {
                    uint8_t op=U.opcode[i],p=U.param[i];
                    assert(op==PG_PRIMER || op==PG_RECIPES || op==PG_GOOD || op==PG_RIDE);
                    if (op==PG_PRIMER) {
                        assert(p<PR_TOTAL);
                        if (!seen[p]) {
                            seen[p]=1;
                            queue[count++]=p;
                        }
                    }
                    primer_return(i,&before);
                    ++links;
                }
                /* Change the chosen power and undelivered letters. The
                 * rendered explanation must stay exactly the same. */
                char text[18][40];
                memcpy(text,U.line,sizeof text);
                R.sleeper=(R.sleeper+1u)%SPIRITS;
                for (uint8_t h=0;h<TITLES;++h) {
                    R.site[h].letter.fault=RAID;
                    R.site[h].letter.cargo=78;
                    R.site[h].bag=238;
                }
                page_build();
                for (uint8_t y=0;y<18;++y) assert(!strcmp(text[y],U.line[y]));
                memcpy(&R,&before,sizeof R);
            }
            assert(count==PR_TOTAL);
        }
    }
    printf("PASS %u primer pages, %u links across 256 deeds, town and field\n",PR_TOTAL,links);
}
