/* Walk the prerequisite links and return to the exact originating skill. */
#define main flow_layout_main
#include "../layout.c"
#undef main
#include "hours/talents.h"
#include "hours/research.h"

static unsigned branches, skills, returns;

static void follow(uint8_t op, uint8_t ref)
{
    uint8_t cursor=find_choice(op,ref);
    while (U.cursor!=cursor) press(U.cursor<cursor ? UI_DOWN : UI_UP);
    press(UI_A);
    inspect();
}

static void restore(const Album *source, const Realm *before)
{
    press(UI_B);
    inspect();
    assert(U.page==source->page && U.ref==source->ref && U.tab==source->tab &&
           U.leaf==source->leaf && U.cursor==source->cursor && U.scroll==source->scroll);
    assert(!memcmp(&R,before,sizeof R));
    for (uint8_t y=0;y<18u;++y) assert(!strcmp(U.line[y],source->line[y]));
    ++returns;
}

static void chain(uint8_t target)
{
    /* A branch may need its peer foundation before the next rank.
     * Following an unmet prerequisite always leads to a simpler purchase. */
    Realm before=R;
    Album stack[4];
    uint8_t count=0;
    while (hours_research_check(target)==NEED_TECH) {
        uint8_t gate=hours_research_prereq(target);
        assert(gate<HX_TOTAL && count<4u);
        U.cursor=find_choice(PG_TECHNIQUE,gate);
        page_build();
        stack[count++]=U;
        follow(PG_TECHNIQUE,gate);
        assert(U.page==PG_TECHNIQUE && U.ref==gate);
        target=gate;
        ++branches;
    }
    assert(hours_research_check(target)==OKAY);
    U.cursor=find_choice(PG_MANUAL,HI_TECH_BASE+target);
    page_build();
    Album first=U;
    follow(PG_MANUAL,HI_TECH_BASE+target);
    assert(U.page==PG_MANUAL && U.ref==HI_TECH_BASE+target);
    restore(&first,&before);
    while (count) restore(&stack[--count],&before);
}

static void all_studies(void)
{
    opening(0x51a7u);
    at(CITY);
    R.cash=1000;
    for (uint8_t tech=0;tech<HX_TOTAL;++tech) {
        for (uint8_t held=0;held<=HOURS_LEVELS;++held) {
            memset(HRS.science,0,sizeof HRS.science);
            HRS.science[tech]=held;
            open_card(PG_TECHNIQUE,tech);
            page_build();
            inspect();
            if (tech==HX_HAULAGE && held==HOURS_LEVELS)
                assert(!strcmp(U.line[13],"Fast cart 300% of base"));
            if (tech==HX_GUNNERY) assert(strstr(U.line[13],"Patrol vs Wilds +"));
            if (tech==HX_SURVEY || tech==HX_DRAINAGE) assert(strstr(U.line[13],"at least $1"));
            if (held<HOURS_LEVELS) chain(tech);
        }
    }
}

static void all_skills(void)
{
    opening(0x51a7u);
    established(3);
    at(CITY);
    memset(HRS.science,0,sizeof HRS.science);
    HRS.kit[0]=0;
    for (uint8_t skill=1;skill<HS_TOTAL;skill++) {
        HoursSkillRule rule;
        hours_skill_rule(skill,&rule);
        assert(hours_skill_status(0,skill)==HS_TECH);
        open_card(PG_HOURS_DISPATCH,0);
        U.tab=skill>=HS_OPEN_BOOKS;
        uint8_t index=(skill-1u)%HOURS_SKILLS_PER_TAB;
        U.leaf=index/HOURS_SKILLS_PER_LEAF;
        page_build();
        inspect();
        uint8_t row=7u+4u*(index%HOURS_SKILLS_PER_LEAF);
        uint8_t i=0;
        while (i<U.choices && U.row[i]!=row) ++i;
        assert(i<U.choices && U.opcode[i]==PG_TECHNIQUE && U.param[i]==rule.tech);
        while (U.cursor!=i) press(UI_DOWN);
        Album source=U;
        Realm before=R;
        press(UI_A);
        assert(U.page==PG_TECHNIQUE && U.ref==rule.tech);
        inspect();
        chain(rule.tech);
        restore(&source,&before);
        ++skills;
    }
}

int main(void)
{
    all_studies();
    all_skills();
    printf("%u study links, %u skills, %u exact returns, %u cards, %u rows, %u failures\n",
           branches,skills,returns,cards,rows,failures);
    assert(!failures && skills==12u && branches>=96u);
    return 0;
}
