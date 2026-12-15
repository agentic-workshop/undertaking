/* ONO-218. Exercise the installed page builders without a controller. */
#include <assert.h>
#include <ctype.h>
#include <stdio.h>
#include <string.h>

#define HOUSE_LETTERPRESS_MARKS
#include "type.h"
#include "face.h"
#include "hours/cases.h"
#include "hours/leaders.h"
#include "hours/security.h"
#include "hours/talents.h"

Album album;
Realm realm;

static unsigned rows, pages, widest, widest_index;

static unsigned width(const char *s)
{
    unsigned total=0;
    while (*s) {
        unsigned c=(unsigned char)*s++;
        if (c=='[') {
            if (s[0]=='i' && s[1]==']') { c=INFO_MARK; s+=2; }
            else c=OPEN_MARK;
        } else if (c==']') c=CLOSE_MARK;
        if (c>=WARE_MARK && c<=CLOSE_MARK) total+=mark_advance[c-WARE_MARK];
        else {
            assert(c>=32u && c<32u+sizeof advance);
            total+=advance[c-32u];
        }
    }
    return total ? total-1u : 0u;
}

static void draw(uint8_t topic,uint8_t leaf)
{
    unsigned entries=0;
    Realm before=R;
    memset(&U,0,sizeof U);
    U.page=PG_MANUAL;
    U.ref=topic;
    U.leaf=leaf;
    hours_page_manual();
    assert(!memcmp(&before,&R,sizeof R));
    assert(U.invalid==0);
    assert(U.choices<=sizeof U.opcode);
    assert(U.style[1]==3 && *U.line[1]);
    assert(strstr(U.line[17],"B Back"));
    ++pages;
    for (unsigned y=0;y<18;++y) {
        const char *s=U.line[y];
        if (!*s) continue;
        unsigned w=width(s);
        unsigned limit=U.style[y]==4 ? 137u : 150u;
        if (w>limit)
            fprintf(stderr,"Topic %u leaf %u row %u: %u px > %u: %s\n",topic,leaf,y,w,limit,s);
        assert(w<=limit && strlen(s)<=39u);
        ++rows;
        if (w>widest) widest=w;
        if (U.style[y]==4 && w>widest_index) widest_index=w;
        if (y>=4 && y<17) ++entries;
    }
    assert(entries>0);
    if (topic!=HI_INDEX) {
        assert(!U.choices);
        assert(hours_manual_chunks(topic)==1);
        assert(strcmp(U.line[1],"NO ENTRY FILED"));
    }
}

static const char *unmarked(const char *s)
{
    return (unsigned char)*s>=WARE_MARK ? s+1 : s;
}

static void folded(char out[40],const char *s)
{
    s=unmarked(s);
    for (;*s;++s) *out++=(char)tolower((unsigned char)*s);
    *out=0;
}

static void public_index(void)
{
    uint8_t seen[256]={0}, count=0;
    char before[40]="";
    uint8_t leaves=hours_manual_chunks(HI_INDEX);
    assert(leaves==16);
    for (uint8_t leaf=0;leaf<leaves;++leaf) {
        char names[10][40];
        uint8_t refs[10];
        draw(HI_INDEX,leaf);
        uint8_t choices=U.choices;
        assert(choices>0 && choices<=10);
        for (uint8_t i=0;i<choices;++i) {
            assert(U.opcode[i]==PG_MANUAL);
            uint8_t ref=U.param[i];
            assert(!seen[ref]++);
            assert(ref<HI_RELIC_BASE || ref>=HI_GEAR_BASE);
            const char *label=U.line[U.row[i]];
            assert(!strncmp(label,"[i] ",4));
            folded(names[i],label+4);
            assert(strcmp(before,names[i])<0);
            strcpy(before,names[i]);
            refs[i]=ref;
            ++count;
        }
        for (uint8_t i=0;i<choices;++i) {
            char article[40];
            draw(refs[i],0);
            folded(article,U.line[1]);
            assert(!strcmp(names[i],article));
        }
    }
    for (uint8_t topic=0;topic<HI_TERM_COUNT;++topic) assert(seen[topic]==1);
    for (uint8_t topic=HI_LEASE;topic<HI_DETAIL_END;++topic) assert(seen[topic]==1);
    for (uint8_t i=0;i<HX_TOTAL;++i) assert(seen[HI_TECH_BASE+i]==1);
    for (uint8_t i=1;i<HS_TOTAL;++i) assert(seen[HI_SKILL_BASE+i]==1);
    for (uint8_t i=0;i<GOODS;++i) assert(seen[HI_GOOD_BASE+i]==1);
    for (uint8_t i=0;i<HG_COUNT;++i) assert(seen[HI_GEAR_BASE+i]==1);
    for (uint8_t i=0;i<HV_COUNT;++i) assert(seen[HI_CLASS_BASE+i]==1);
    printf("%u alphabetical entries on %u leaves\n",count,leaves);
}

static void patents(void)
{
    for (uint8_t level=0;level<=HOURS_LEVELS;++level) {
        memset(HRS.science,level,sizeof HRS.science);
        for (uint8_t id=0;id<HX_TOTAL;++id) {
            draw(HI_TECH_BASE+id,0);
            assert(U.line[2][10]=='0'+level);
            if (level<HOURS_LEVELS) assert(!strncmp(U.line[13],"Next rank $",11));
            else assert(!strcmp(U.line[14],"Patent complete."));
        }
    }
    printf("%u rank-specific patent views\n",HX_TOTAL*(HOURS_LEVELS+1u));
}

static void heirlooms(void)
{
    for (uint8_t id=0;id<HOURS_CASES;++id) {
        draw(HI_RELIC_BASE+id,0);
        assert(!strcmp(U.line[1],"Sealed case"));
        char name[CASE_TEXT_BYTES];
        hours_case_relic_name(id,name);
        HRS.cases[id]=CASE_FIRST_VERDICT;
        draw(HI_RELIC_BASE+id,0);
        assert(!strcmp(U.line[1],name));
        assert(!strcmp(U.line[3],"Verdict due"));
        HRS.cases[id]=CASE_CLOSED;
        HRS.relic[id/8u]|=1u<<(id%8u);
        draw(HI_RELIC_BASE+id,0);
        assert(!strcmp(U.line[1],name));
    }
    printf("%u sealed, due and filed heirloom views\n",3u*HOURS_CASES);
}

int main(void)
{
    R.cash=209;
    R.turn=9;
    R.rng=823;
    R.ready=1;
    R.site[HOME_PIT].owned=1;
    public_index();
    patents();
    heirlooms();
    printf("%u page builds, %u rows, largest ink %u px, index %u px\n",
           pages,rows,widest,widest_index);
}
