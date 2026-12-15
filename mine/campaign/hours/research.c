#include "campaign.h"
#include "research.h"
#include "engineering.h"

typedef char PatentRanksFit[HX_TOTAL==4u*HOURS_SCHOOLS && HOURS_LEVELS==5u ? 1 : -1];

static const uint8_t foundations[4]={
    TECH_FAST_CART, TECH_HEAVY_DRILL, TECH_ARMOURED_LIFT, TECH_ARC
};
static const uint8_t entry_price[HX_TOTAL]={
    18,24,28,28, 12,15,24,24, 14,20,18,35,
    14,18,24,23, 12,14,17,22, 12,18,18,28
};
static const uint8_t rank_premium[HOURS_LEVELS]={0,9,22,39,60};

uint8_t hours_level(uint8_t tech) MINE_BANKED
{
    return tech<HX_TOTAL ? HRS.science[tech] : 0;
}

uint8_t hours_tech_flags(void) MINE_BANKED
{
    uint8_t mask=0;
    for (uint8_t i=0;i<sizeof foundations;++i)
        if (HRS.science[i]) mask|=foundations[i];
    return mask;
}

void hours_sync_college(void) MINE_BANKED
{
    /* The campaign's old public and recipe checks still read this field. */
    R.research=HRS.science[HX_BINDING] ? 2u : HRS.science[HX_METALLURGY] ? 1u : 0u;
}

void hours_import_tech(uint8_t flags) MINE_BANKED
{
    for (uint8_t i=0;i<sizeof foundations;++i)
        if ((flags&foundations[i]) && !HRS.science[i]) HRS.science[i]=1;
    if (R.research && !HRS.science[HX_METALLURGY]) HRS.science[HX_METALLURGY]=1;
    if (R.research>=2u && !HRS.science[HX_BINDING]) HRS.science[HX_BINDING]=1;
    hours_sync_college();
}

void hours_apply_tech(void) MINE_BANKED
{
    hours_sync_college();
    uint8_t flags=hours_tech_flags();
    mine_sim.tech=flags;
    for (uint8_t i=0;i<PITS;++i) {
        if (!R.site[i].owned) continue;
        uint8_t old=campaign_bank(PIT_BANK+i,0);
        PIT(i).sim.tech=flags;
        campaign_bank(old,0);
    }
    hours_field_sync();
}

uint8_t hours_research_cost(uint8_t tech) MINE_BANKED
{
    uint8_t level=hours_level(tech);
    if (tech>=HX_TOTAL || level>=HOURS_LEVELS) return 0;
    return entry_price[tech]+rank_premium[level];
}

uint8_t hours_research_minimum(uint8_t tech) MINE_BANKED
{
    uint8_t level=hours_level(tech);
    if (tech>=HX_TOTAL || level>=HOURS_LEVELS) return 0;
    if (tech&2u) return level+1u;
    return level>1u ? level-1u : 0;
}

uint8_t hours_research_prereq(uint8_t tech) MINE_BANKED
{
    if (!hours_research_minimum(tech)) return NONE;
    /* Each advanced study follows its foundation. Higher foundation
     * ranks draw on the other foundation in the same branch. */
    return tech&2u ? tech-2u : tech^1u;
}

uint8_t hours_research_gate(uint8_t tech) MINE_BANKED
{
    if (tech>=HX_TOTAL) return BAD_SITE;
    if (HRS.science[tech]>=HOURS_LEVELS) return FULL;
    uint8_t prerequisite=hours_research_prereq(tech);
    if (prerequisite!=NONE && HRS.science[prerequisite]<hours_research_minimum(tech))
        return NEED_TECH;
    return OKAY;
}

uint8_t hours_research_check(uint8_t tech) MINE_BANKED
{
    uint8_t gate=hours_research_gate(tech);
    if (gate!=OKAY) return gate;
    if (!R.ready || R.looking || R.travelling || R.route || R.ending) return CLOSED;
    return campaign_enough(hours_research_cost(tech)) ? OKAY : SHORT_CASH;
}

uint8_t hours_research(uint8_t tech) MINE_BANKED
{
    uint8_t result=hours_research_check(tech);
    if (result!=OKAY) return result;
    uint8_t cost=hours_research_cost(tech);
    campaign_pay(cost);
    R.act_cost=cost;
    R.act_value=++HRS.science[tech];
    hours_apply_tech();
    campaign_record(EV_STUDY,tech,R.act_value);
    return OKAY;
}
