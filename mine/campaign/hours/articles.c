#include "type.h"
#include "articles.h"
#include "leaders.h"
#include "research.h"
#include "risk.h"
#include "standing.h"

enum { ARTICLE_FIRST_VOTE=128, ARTICLE_BACKER_GAIN=5, ARTICLE_RIVAL_LOSS=4 };

typedef struct {
    const char *name, *purpose, *burden;
    uint8_t office_a, office_b, study, fee, backer, rival;
    uint8_t eased, raised, relief, strain;
} Article;

static const Article articles[HOURS_ARTICLE_COUNT]={
    {"Foundry Article","Rivet shutters for the deep.","The levy draws ward petitions.",
     HO_WORKS,HO_PURSE,HX_METALLURGY,10,HF_UNION,HF_BANK,HZ_DARK,HZ_POLITICS,7,3},
    {"Ward Compact","Hear objections in daylight.","Night patrols lose their stipend.",
     HO_VOICE,HO_PURSE,HX_DIPLOMACY,12,HF_BANK,HF_CHAPEL,HZ_POLITICS,HZ_CRIME,8,4},
    {"Moor Passage","Mark safe lanes over the moor.","Pit oil goes to the beacons.",
     HO_WORKS,HO_LANTERN,HX_LOGISTICS,8,HF_CHAPEL,HF_UNION,HZ_WILDS,HZ_DARK,8,3},
    {"Watch Article","Keep borough keys under watch.","Take scouts off the moor.",
     HO_VOICE,HO_LANTERN,HX_WATCH,14,HF_CLUB,HF_CHAPEL,HZ_CRIME,HZ_WILDS,7,4}
};

static const char *const offices[]={"Master of Works","Keeper of the Purse",
    "House Envoy","Keeper of Lanterns"};
static const char *const ranks[]={"Retained","Lieutenant","Captain","Principal"};
static const char *const patents[]={"0","I","II","III","IV","V"};
static const char *const patrons[]={"Pit Union","Exchange Bank","Cinder Club","Ash Chapel"};
static const char *const hazards[]={"Darkness","Wilds","Politics","Crime"};

static const Article *article_at(uint8_t id)
{
    return id && id<=HOURS_ARTICLE_COUNT ? &articles[id-1u] : 0;
}

static uint8_t requirements(const Article *a,uint8_t filed)
{
    uint8_t first=filed ? hours_office_filed(a->office_a) : hours_office(a->office_a);
    uint8_t second=filed ? hours_office_filed(a->office_b) : hours_office(a->office_b);
    if (!first || !second || first==second) return NO_OFFICER;
    if (!HRS.leader[first-1u].rank && !HRS.leader[second-1u].rank) return NOT_READY;
    return hours_level(a->study) ? OKAY : NEED_TECH;
}

uint8_t hours_active_article(uint8_t filed) MINE_BANKED
{
    const Article *a=article_at(HRS.article);
    return a && requirements(a,filed)==OKAY ? HRS.article : 0;
}

int8_t hours_article_terms(uint8_t article,uint8_t hazard) MINE_BANKED
{
    const Article *a=article_at(article);
    if (!a) return 0;
    if (hazard==a->eased) return -(int8_t)a->relief;
    return hazard==a->raised ? (int8_t)a->strain : 0;
}

static uint8_t checked_order(uint8_t arg)
{
    if (arg<HOURS_ARTICLE_ORDER || arg>HOURS_ARTICLE_ORDER+HOURS_ARTICLE_COUNT ||
        HRS.article>HOURS_ARTICLE_COUNT) return BAD_SITE;
    if (!R.ready || R.looking || R.ending || R.route) return CLOSED;
    uint8_t id=arg-HOURS_ARTICLE_ORDER;
    if (id==HRS.article) return ALREADY;
    if (!id) return OKAY;
    if (HRS.article) return FULL;
    const Article *a=article_at(id);
    uint8_t result=requirements(a,1u);
    if (result!=OKAY) return result;
    return campaign_enough(a->fee) ? OKAY : SHORT_CASH;
}

static uint8_t ratified(uint8_t id)
{
    return HRS.ratified&(1u<<(id-1u));
}

uint8_t hours_article_order(uint8_t arg) MINE_BANKED
{
    uint8_t result=checked_order(arg);
    if (result!=OKAY) return result;
    uint8_t id=arg-HOURS_ARTICLE_ORDER;
    if (!id) {
        R.act_cost=0;
        R.act_value=HRS.article;
        HRS.article=0;
        return OKAY;
    }
    const Article *a=article_at(id);
    campaign_pay(a->fee);
    R.act_cost=a->fee;
    R.act_value=0;
    HRS.article=id;
    if (!ratified(id)) {
        uint8_t backing=hours_standing(a->backer), opposition=hours_standing(a->rival);
        hours_repute_for(a->backer,ARTICLE_BACKER_GAIN,HF_CAUSE_PETITION);
        hours_repute_for(a->rival,-ARTICLE_RIVAL_LOSS,HF_CAUSE_PETITION);
        /* Leave the actual signature deltas for the receipt, even if the
         * quarter closes a shift and other events move either standing. */
        uint8_t gain=hours_standing(a->backer)-backing;
        uint8_t loss=opposition-hours_standing(a->rival);
        R.act_value=ARTICLE_FIRST_VOTE|(loss<<3)|gain;
        HRS.ratified|=1u<<(id-1u);
    }
    return OKAY;
}

static void info(uint8_t y,uint8_t topic,const char *text)
{
    option(y,PG_MANUAL,topic,"[i] ");
    add(y,text);
}

static void signed_change(uint8_t y,int8_t change)
{
    if (change) add(y,change<0 ? "-" : "+");
    num(y,change<0 ? -change : change);
}

static void hazard_term(uint8_t y,uint8_t hazard,int8_t delta)
{
    info(y,HI_DARK+hazard,hazards[hazard]);
    add(y,"   ");
    signed_change(y,delta);
    add(y,"/64");
}

static void patron_term(uint8_t y,uint8_t patron,int8_t delta)
{
    info(y,HI_STANDING,patrons[patron-WARDS]);
    add(y,"   ");
    signed_change(y,delta);
    add(y," standing");
}

static void patron_quote(uint8_t y,uint8_t id,const Article *a)
{
    if (ratified(id)) {
        info(y,HI_STANDING,"Backer   "); add(y,patrons[a->backer-WARDS]);
        info(y+1u,HI_STANDING,"Rival   "); add(y+1u,patrons[a->rival-WARDS]);
        return;
    }
    int8_t gain=(int8_t)hours_relation_after(a->backer,ARTICLE_BACKER_GAIN)-hours_standing(a->backer);
    int8_t loss=(int8_t)hours_relation_after(a->rival,-ARTICLE_RIVAL_LOSS)-hours_standing(a->rival);
    patron_term(y,a->backer,gain);
    patron_term(y+1u,a->rival,loss);
}

static void filing_fee(uint8_t y,const char *label,uint8_t amount)
{
    info(y,HI_CASH,label);
    money(y,amount);
}

static void study_term(uint8_t y,uint8_t study)
{
    char name[12];
    hours_research_name(study,name);
    info(y,HI_TECH_BASE+study,name);
    add(y," I   Held ");
    add(y,patents[hours_level(study)]);
}

static uint8_t sample_holding(uint8_t id)
{
    if (id==2u || id==4u) {
        for (uint8_t w=DISTRICT;w<TITLES;++w)
            if (R.site[w].owned) return w;
    }
    if (id==3u) {
        if (R.site[RELAY].owned) return RELAY;
        if (R.site[DEPOT_YARD].owned) return DEPOT_YARD;
    }
    if (R.where<DISTRICT && R.site[R.where].owned) return R.where;
    for (uint8_t h=0;h<TITLES;++h)
        if (R.site[h].owned) return h;
    return NONE;
}

static void odds(uint8_t y,uint8_t h,const uint8_t *before,const uint8_t *after)
{
    row(y,hazards[h]);
    add(y,"   "); num(y,before[h]); add(y," > "); num(y,after[h]); add(y," /64");
}

static void forecast(uint8_t id,const Article *a)
{
    uint8_t location=sample_holding(id);
    if (location==NONE) {
        hint(13,"Lease a holding for a forecast.");
        return;
    }
    uint8_t before[HZ_COUNT],after[HZ_COUNT];
    hours_article_forecast(location,hours_active_article(1u),before);
    hours_article_forecast(location,HRS.article==id ? 0u : id,after);
    option(12,PG_RISK,location,"Forecast at "); add(12,site(location));
    hint(13,HRS.article==id ? "Filed odds > If repealed" : "Filed odds > If staffed and signed");
    odds(14,a->eased,before,after);
    odds(15,a->raised,before,after);
}

static void overview(uint8_t id,const Article *a)
{
    uint8_t on_file=HRS.article==id;
    if (on_file) gold(2,hours_active_article(1u) ? "Filed and in force" : "Filed, provisions suspended");
    else gold(2,HRS.article ? "Another article is on file" : "Proposed article");
    row(3,a->purpose);
    row(4,a->burden);
    hint(5,"Exposure across the estate");
    hazard_term(6,a->eased,-(int8_t)a->relief);
    hazard_term(7,a->raised,(int8_t)a->strain);
    patron_quote(8,id,a);
    filing_fee(10,on_file ? "Repeal fee   " : "Filing fee   ",on_file ? 0u : a->fee);
    info(11,HI_TIME,on_file ? "Repeal costs no time" : "Signature takes 1/4 shift");
    forecast(id,a);
}

static const char *rank_name(uint8_t seat)
{
    return ranks[HRS.leader[seat-1u].rank];
}

static void sponsor(uint8_t y,uint8_t office)
{
    uint8_t seat=hours_office_filed(office);
    gold(y,offices[office]);
    if (seat) {
        char name[HOURS_NAME_LENGTH];
        hours_name(seat-1u,name);
        option(y+1u,PG_OFFICER,seat-1u,name);
        info(y+2u,HI_RANK,"Rank   "); add(y+2u,rank_name(seat));
    } else row(y+1u,"Vacant on file");
}

static void sponsorship(uint8_t id,const Article *a)
{
    info(2,HI_OFFICE,"Sponsors on file");
    sponsor(3,a->office_a);
    sponsor(6,a->office_b);
    study_term(9,a->study);
    hint(10,"Two different sponsors required.");
    hint(11,"One Lieutenant or above.");
    hint(12,ratified(id) ? "Standing changes only once." : "First standing may sway Politics.");
    option(13,PG_OFFICERS,0,"Review appointments");
    hint(14,"Vacancies suspend both terms.");
    hint(15,"Replacements can restore them.");
}

void hours_article_caption(uint8_t y) MINE_BANKED
{
    static const char *const tabs[]={"Foundry","Wards","Moor","Watch"};
    for (uint8_t i=0;i<HOURS_ARTICLE_COUNT;++i) {
        if (i) add(y," ");
        if (U.tab==i) add(y,"[");
        add(y,tabs[i]);
        if (U.tab==i) add(y,"]");
    }
}

void hours_page_articles(void) MINE_BANKED
{
    uint8_t id=U.tab<HOURS_ARTICLE_COUNT ? U.tab+1u : 1u;
    const Article *a=article_at(id);
    headline(1,a->name);
    if (!U.leaf) overview(id,a);
    else sponsorship(id,a);
    if (HRS.article==id) review(16,ACT_OFFICE,HOURS_ARTICLE_ORDER,"Review repeal");
    else review(16,ACT_OFFICE,HOURS_ARTICLE_ORDER+id,"Review ratification");
}

static void quote_sponsor(uint8_t y,uint8_t office)
{
    uint8_t seat=hours_office_filed(office);
    info(y,HI_OFFICE,offices[office]);
    if (seat) {
        char name[HOURS_NAME_LENGTH];
        hours_name(seat-1u,name);
        row(y+1u,name);
        add(y+1u,"   "); add(y+1u,rank_name(seat));
    } else row(y+1u,"Vacant on file");
}

static const char *objection(uint8_t result)
{
    switch (result) {
    case CLOSED: return "The chamber is closed.";
    case ALREADY: return "Already on file.";
    case FULL: return "Repeal the other article first.";
    case NO_OFFICER: return "Fill both offices with two people.";
    case NOT_READY: return "Need one Lieutenant or above.";
    case NEED_TECH: return "Study the patent to rank I.";
    case SHORT_CASH: return "Insufficient House cash.";
    default: return "Need a Lieutenant or above.";
    }
}

uint8_t hours_article_review(uint8_t arg) MINE_BANKED
{
    uint8_t result=checked_order(arg);
    if (result==BAD_SITE) {
        gold(4,"This article cannot be filed.");
        return result;
    }
    uint8_t id=arg-HOURS_ARTICLE_ORDER;
    if (!id) {
        const Article *old=article_at(HRS.article);
        if (old) {
            gold(2,old->name);
            row(4,"Repeal both provisions.");
            hint(5,"Standing stays on file.");
            uint8_t active=hours_active_article(1u);
            hazard_term(7,old->eased,active ? (int8_t)old->relief : 0);
            hazard_term(8,old->raised,active ? -(int8_t)old->strain : 0);
            if (!active) hint(9,"Provisions already suspended.");
        } else gold(4,"No article to repeal.");
        filing_fee(12,"Repeal fee   ",0u);
        if (result==CLOSED) gold(13,objection(result));
        return result;
    }
    const Article *a=article_at(id);
    gold(2,a->name);
    quote_sponsor(3,a->office_a);
    quote_sponsor(5,a->office_b);
    study_term(7,a->study);
    hazard_term(8,a->eased,-(int8_t)a->relief);
    hazard_term(9,a->raised,(int8_t)a->strain);
    patron_quote(10,id,a);
    filing_fee(12,"Filing fee   ",a->fee);
    if (result==OKAY) hint(13,ratified(id) ? "Prior standing carries forward." : objection(result));
    else gold(13,objection(result));
    return result;
}

void hours_article_receipt(uint8_t arg) MINE_BANKED
{
    if (arg<HOURS_ARTICLE_ORDER || arg>HOURS_ARTICLE_ORDER+HOURS_ARTICLE_COUNT) {
        gold(4,"No article in this record.");
        return;
    }
    uint8_t id=arg-HOURS_ARTICLE_ORDER;
    const Article *a=article_at(id ? id : R.act_value);
    if (a) gold(3,a->name);
    row(4,id ? "Article ratified." : "Article repealed.");
    filing_fee(5,"House paid   ",R.act_cost);
    if (id && (R.act_value&ARTICLE_FIRST_VOTE)) {
        hint(6,"Standing entered at signature.");
        patron_term(7,a->backer,R.act_value&7u);
        patron_term(8,a->rival,-(int8_t)((R.act_value>>3)&7u));
    } else hint(6,"Prior standing stays on file.");
    if (id && !hours_active_article(1u)) gold(10,"Filed, provisions suspended");
    uint8_t location=sample_holding(id ? id : R.act_value);
    if (location!=NONE) option(12,PG_RISK,location,"See the current forecast");
    option(14,PG_OFFICE,NONE,"Read the public articles");
}
