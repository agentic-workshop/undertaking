/* The real page builders and letterpress with an isolated replay fixture. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "primer.h"
#include "tutorial.h"
#include "face.h"

Realm realm;
Album album;
static struct {
    uint8_t line[320];
    uint8_t invalid;
} v;
#define HOUSE_LETTERPRESS_MARKS
#include "letterpress.h"

/* Keep the same recipes and rank convention as campaign/trade.c. */
uint8_t campaign_need(uint8_t ware)
{
    static const uint8_t rank[]={0,0,1,2};
    return rank[ware-GLASS];
}

uint8_t campaign_supplies(uint8_t ware,uint8_t side)
{
    static const uint8_t recipe[][2]={{CINDER,SALT},{SALT,ICHOR},{CINDER,GLASS},{COIL,TONIC}};
    return recipe[ware-GLASS][side];
}

static unsigned widest;
static unsigned rows;

static void check_rows(unsigned modal,unsigned id)
{
    assert(!U.invalid && U.choices<=12u);
    for (uint8_t y=0;y<18u;++y) {
        const char *s=U.line[y];
        if (!*s) continue;
        unsigned width=measure(s);
        unsigned inset=modal || y==17u ? 0u : U.style[y]==4u ? 14u : 5u;
        unsigned max=modal ? 142u : 159u;
        if (width+inset>max) {
            fprintf(stderr,"Page %u row %u needs %u px: %s\n",id,y,width+inset,s);
            abort();
        }
        memset(&v,0,sizeof v);
        print((uint8_t)inset,s,3);
        assert(!v.invalid);
        if (width+inset>widest) widest=width+inset;
        ++rows;
    }
}

int main(void)
{
    unsigned primers=0, tutorials=0, index=0;
    R.name[0]=0;
    R.name[1]=2;
    R.name[2]=9;
    R.cash=65535u;
    R.leverage=99u;
    memset(R.inventory,99,sizeof R.inventory);
    memset(R.tutor,255,sizeof R.tutor);
    for (R.where=HOME_PIT;R.where<=CITY;R.where+=CITY) {
        for (uint8_t salt=0;salt<3u;++salt) {
            R.mineral[salt]=SALT;
            R.mineral[(salt+1u)%3u]=CINDER;
            R.mineral[(salt+2u)%3u]=ICHOR;
            for (uint8_t ref=0;ref<PR_TOTAL;++ref) {
                memset(&U,0,sizeof U);
                U.ref=ref;
                page_primer();
                assert(U.choices);
                check_rows(0,ref);
                ++primers;
            }
        }
    }
    for (uint8_t ref=0;ref<8u;++ref) {
        memset(&U,0,sizeof U);
        U.ref=ref;
        page_tutorial();
        check_rows(0,ref);
        ++index;
    }
    for (uint8_t id=1;id<TIP_COUNT;++id) {
        for (uint8_t review=0;review<2u;++review) {
            memset(&U,0,sizeof U);
            U.page=PG_INTRO;
            assert(tutorial_lesson(id,review)!=I_NONE);
            check_rows(1,id);
            ++tutorials;
        }
    }
    printf("{\"primer_pages\":%u,\"tutorial_cards\":%u,\"chapter_pages\":%u,"
           "\"rows\":%u,\"widest_with_inset\":%u}\n",primers,tutorials,index,rows,widest);
    return 0;
}
