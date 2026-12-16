#include "type.h"
#include "country.h"
#include "primer.h"
#ifdef MINE_HOURS
#include "hours/leaders.h"
#include "hours/research.h"
#include "streets.h"
#include "menu/layout.h"
#endif

#ifndef MINE_HOURS
static uint8_t post(uint8_t o)
{
    if (R.regent==o) return CITY_COUNCIL;
    for (uint8_t i=0;i<TITLES;++i)
        if (R.site[i].officer==o) return i;
    return NONE;
}

static void roster(void)
{
    headline(0,"OFFICERS OF THE HOUSE");
    status_line(1);
    uint8_t first=U.leaf*3u;
    for (uint8_t i=first;i<first+3u;++i) {
        const Officer *o=R.officer+i;
        uint8_t y=3u+3u*(i-first),id=post(i+1u);
        option(y,PG_OFFICER,i,people[o->name]); add(y,"    "); add(y,agents[o->trade]);
        add(y," "); num(y,o->grade+(o->victories>=4u));
        if (o->dead==DEAD) gold(y+1u,"   In memoriam");
        else if (!o->hired) { gold(y+1u,"   Fee    "); money(y+1u,o->cost); }
        else { gold(y+1u,"   "); add(y+1u,id==NONE ? "At liberty" : site(id)); }
    }
    hint(12,"Trade +1. Four saves +1.");
    option(14,PG_POST,CITY_COUNCIL,"Regent    "); add(14,person(R.regent));
    option(15,PG_PRIMER,PR_STEWARD,"How authority works");
}

static void interview(void)
{
    uint8_t i=U.ref,j=post(i+1u);
    const Officer *o=R.officer+i;
    static const char *const line[]={
        "A shaft is a mouth. Feed it.",
        "The dead use the wires.",
        "I know iron by its scream.",
        "Your widow came to tea.",
        "Every eye has a blind spot.",
        "There is sap in the glass.",
        "My father left me his eye."
    };
    uint8_t face=i && o->name ? 1u+(o->name-1u)%6u : 0;
    art(face ? I_FACE0+face-1u : I_RIDER,10,people[o->name]);
    row(11,line[face]);
    row(12,agents[o->trade]); add(12,"   Rank "); num(12,o->grade+(o->victories>=4u));
    add(12,"   Saves "); num(12,o->victories);
    if (o->dead==DEAD) {
        gold(13,"Lost in service.");
        option(15,OP_BACK,0,"Remember");
    } else if (!o->hired) {
        row(13,"House   "); money(13,R.cash);
        order(14,ACT_HIRE,i,"Retain for    "); money(14,o->cost);
        option(15,PG_SHIFT,0,"Run the works");
    } else {
        gold(13,j==NONE ? "Available" : site(j));
        option(14,PG_WATCH,i,"Choose a post");
        if (j!=NONE) order(15,ACT_ASSIGN,j<<3,"Recall from duty");
    }
    option(16,OP_BACK,0,"Return");
}

static void jobs(void)
{
    uint8_t i=U.ref,y=4;
    headline(0,person(i+1u));
    row(1,"One appointment at a time.");
    gold(2,"Post    Authority here");
    for (uint8_t id=0;id<=CITY_COUNCIL;++id) {
        if (id<TITLES && !R.site[id].owned) continue;
        review(y,ACT_ASSIGN,(id<<3)+i+1u,site(id)); add(y,"    "); num(y,campaign_ability(i,id));
        if (post(i+1u)==id) add(y,"   Held");
        ++y;
    }
    option(15,OP_BACK,0,"Keep current post");
}

static void steward(void)
{
    uint8_t id=U.ref,at=id==CITY_COUNCIL ? R.regent : R.site[id].officer;
    headline(0,site(id));
    row(1,"Now   "); add(1,person(at));
    if (id==CITY_COUNCIL) {
        row(2,"Protects votes while away.");
    } else row(2,"Authority caps crisis grade.");
    status_line(3);
    for (uint8_t i=0;i<STAFF;++i) {
        const Officer *o=&R.officer[i];
        uint8_t y=i+5u;
        if (o->dead==DEAD) { row(y,"Lost   "); add(y,person(i+1u)); continue; }
        if (!o->hired) {
            option(y,PG_OFFICER,i,person(i+1u)); add(y,"    Hire "); money(y,o->cost);
        } else {
            review(y,ACT_ASSIGN,(id<<3)+i+1u,person(i+1u));
            add(y,"    Rank "); num(y,campaign_ability(i,id));
            if (at==i+1u) add(y,"   Here");
        }
    }
    if (at) order(12,ACT_ASSIGN,id<<3,"Leave vacant");
    option(13,PG_OFFICERS,0,"See full roster");
    option(14,PG_SHIFT,0,"Run the works");
    hint(16,"A transfer vacates old post.");
}
#endif

static void titles(void)
{
    headline(0,U.leaf ? "LEASES   CITY" : "LEASES   REGION");
    status_line(1);
#ifdef MINE_HOURS
    hint(2,"Each date is the report shift.");
#else
    hint(2,"Age of report in shifts");
#endif
    uint8_t first=U.leaf ? DISTRICT : 0;
    for (uint8_t id=first;id<(U.leaf ? TITLES : DISTRICT);++id) {
        const Holding *h=R.site+id;
        uint8_t y=4u+2u*(id-first);
        if (h->owned) {
            option(y,PG_REPORT,id,site(id)); add(y,"   "); add(y,faults[h->known.fault]);
#ifdef MINE_HOURS
            if (R.turn==h->known.tick) add(y,"   Now");
            else { add(y,"   Shift "); num(y,h->known.tick); }
#else
            add(y,"   "); num(y,R.turn-h->known.tick);
#endif
        } else {
            if (id>=DISTRICT) {
#ifdef MINE_HOURS
                /* The four ward offers used to open the same journey. Use
                 * the actual door card so a signed visit lands there. */
                if (R.where!=CITY)
                    option(y,PG_OVERVIEW,street_address(id-DISTRICT),site(id));
                else
#endif
                    option(y,OP_STREET,id-DISTRICT,site(id));
            }
            else option(y,OP_ATLAS,id,site(id));
            add(y,"    Lease "); money(y,campaign_price(id));
        }
    }
    option(14,PG_LETTERS,0,"Dispatches    "); num(14,R.letters);
    option(15,PG_OFFICERS,0,"Officers & regent");
    option(16,PG_SHIFT,0,"Run the works");
}

#ifdef MINE_HOURS
#include "hours/statements.inc"
#else
static void report(void)
{
    uint8_t id=U.ref,p=id>=DISTRICT ? CITY : id;
    const Holding *h=R.site+id;
    const Ledger *l=&h->known;
    headline(0,site(id));
    gold(1,faults[l->fault]); add(1,"    Report   "); num(1,l->tick);
    caption(2,"Now   ",R.turn); add(2,"     Next mail   "); num(2,h->due);
    if (!U.leaf) {
        if (id<PITS) {
            row(4,"Pit till    "); money(4,l->till);
            caption(5,"Ore under drills    ",l->stock);
            caption(6,"Sold   ",l->units); add(6,"    Gross   "); money(6,l->gross);
            row(7,"Costs   "); money(7,l->cost);
            add(7,l->gross>=l->cost ? "    Net   " : "    Loss   ");
            money(7,l->gross>=l->cost ? l->gross-l->cost : l->cost-l->gross);
            caption(8,"Warehouse now    ",R.inventory[h->product]);
            add(8," "); add(8,wares[h->product]);
        } else {
            row(4,"Income to date    "); money(4,l->till);
            row(5,"Costs to date    "); money(5,l->stock);
            row(6,"Income   "); money(6,l->gross); add(6,"   Cost   "); money(6,l->cost);
            if (id>=DISTRICT) { caption(7,"Made   ",l->units); add(7," "); add(7,wares[GLASS+id-DISTRICT]); }
        }
        if (l->cargo) { row(9,"Brought   "); num(9,l->cargo); add(9," "); add(9,wares[h->product]); }
        if (l->fault) { gold(10,"Severity   "); num(10,l->strength); }
        hint(11,"Right   Steward & orders");
        if (id==HOME_PIT) option(13,PG_NOTE,0,"Opening agreement");
        option(14,PG_PRIMER,PR_REPORT,"How reports travel");
        option(15,PG_TITLES,0,"All holdings");
    } else {
        gold(4,"Orders and authority");
        row(5,"On file    "); add(5,person(l->officer));
        if (l->officer!=h->officer) { row(6,"Order   "); add(6,person(h->officer)); }
        if (id>=DISTRICT) {
            caption(7,"Support    ",l->sway);
            if (h->autonomous) add(7,"    Auto");
        }
#ifdef MINE_TRIAL
        if (TRIAL_ON(T_STEWARD) && id<PITS) {
            uint8_t permit=R.trial_permit[id];
            if (permit==PERMIT_REVIEW) gold(7,"East permit needs review.");
            else if (permit==PERMIT_DONE) row(7,"East permit paid   $23");
            else if (permit) row(7,"East permit signed   $23");
            else hint(7,"No East permit.");
            if (l->officer && l->strength>=5u && l->fault && l->fault!=DRY)
                gold(9,"Steward at risk. Ride now.");
        }
#endif
        if (l->fault) { gold(8,"Severity   "); num(8,l->strength); }
        if (p!=R.where) option(10,OP_ATLAS,p,"Find on map");
        else if (p==CITY) option(10,PG_WARD,id-DISTRICT,"Visit the ward");
        else option(10,OP_HERE,0,"Visit in person");
        option(11,PG_POST,id,"Appoint a steward");
        option(12,PG_SHIFT,0,"Run the works");
        option(13,PG_LETTERS,0,"Dispatches");
        option(15,PG_TITLES,0,"All holdings");
    }
}
#endif

static const char *const news[]={
#ifdef MINE_HOURS
    "-","Lease signed","Fray","Guard held","Fixed","Rigs idle","Dividend","Killed",
#else
    "-","Lease signed","Fray","Guard held","Fixed","Seam dry","Dividend","Killed",
#endif
    "Halted","Support","Favour called","Advanced","Repaid","Inspection",
    "Sworn","Awake","Borrowed","Arrears","Town grows","Customs writ","Theft",
#ifdef MINE_HOURS
    "Pit works",
#else
    "East drill",
#endif
    "Vote lost","Oath","Research","Elected","Reckoning","Survey",
    "Appointed","Truce","Uprising"
};

#ifdef MINE_HOURS
static void dispatch_name(uint8_t y,uint8_t value)
{
    if (value&HOURS_ARCHIVED_NAME) {
        char name[HOURS_NAME_LENGTH];
        hours_candidate_name(value&127u,name);
        add(y,name);
        return;
    }
    add(y,person(value));
}
#else
#define dispatch_name(y,value) add(y,person(value))
#endif

static void letters(void)
{
    headline(0,"THE NIGHT POST");
    caption(1,"Shift   ",R.turn); add(1,"    Latest first");
    uint8_t first=U.leaf*3u;
    for (uint8_t i=first;i<R.notices && i<first+3u;++i) {
        const Chronicle *c=&R.log[(R.index+LOG_SIZE-1u-i)%LOG_SIZE];
        uint8_t y=3u+4u*(i-first),k=c->kind,id=c->ref;
        gold(y,""); num(y,c->tick); add(y,"    "); add(y,k==EV_OFFICER && !c->value ? "Recalled" : news[k]);
        switch (k) {
        case EV_KILLED: case EV_FIX: case EV_ESCALATE: case EV_GUARD:
        case EV_EMPTY: case EV_LEASE: case EV_SUPPLY: case EV_LOST:
            option(y+1u,PG_REPORT,id,site(id));
            if (k==EV_KILLED) { add(y+1u,"   "); dispatch_name(y+1u,c->value); }
            else if (c->value && k!=EV_LOST) { add(y+1u,"    "); money(y+1u,c->value); }
            break;
        case EV_FOUND: country_label(y+1u,id); break;
        case EV_OFFICER:
            option(y+1u,PG_POST,id,site(id));
            if (c->value) { add(y+1u,"   "); dispatch_name(y+1u,c->value); }
            break;
        case EV_WRIT:
            option(y+1u,PG_LOANS,0,c->value ? "Fine   " : "Case dismissed");
            if (c->value) money(y+1u,c->value);
            break;
        case EV_VOTE: case EV_LENT: case EV_FAVOUR:
            row(y+1u,wards[id]); add(y+1u,"   "); num(y+1u,c->value); break;
        case EV_AUDIT: option(y+1u,PG_NOTE,0,c->value==1 ? "$40 penalty" : "Cleared"); break;
        case EV_WAKE: case EV_PACT: case EV_DARK: row(y+1u,powers[id]); break;
        case EV_STUDY:
#ifdef MINE_HOURS
            if (id<HX_TOTAL && c->value<=HOURS_LEVELS) {
                char name[12];
                hours_research_name(id,name);
                option(y+1u,PG_TECHNIQUE,id,name);
                add(y+1u,"    Rank ");
                num(y+1u,c->value);
                break;
            }
#endif
            row(y+1u,id==1 ? "Coils" : "Seals");
            break;
        case EV_BOOM: case EV_ELECTION: row(y+1u,"Saint Orra"); break;
        case EV_REPAID:
#ifdef MINE_HOURS
            if (id>=DISTRICT && id<DISTRICT+WARDS) {
                add(y,"   "); money(y,c->value);
                option(y+1u,PG_LOANS,0,site(id));
                add(y+1u,"   "); add(y+1u,families[R.dynasty[id-DISTRICT]]);
                break;
            }
#endif
            /* Fall through for a debt the House paid to a lender. */
        case EV_CREDIT: case EV_BREACH:
            option(y+1u,PG_LOANS,0,id>=DISTRICT ? site(id) : "House debt"); break;
        default: row(y+1u,"Cash    "); money(y+1u,c->value); break;
        }
    }
    if (!R.notices) row(4,"The night train is empty.");
    option(15,PG_PRIMER,PR_REPORT,"How dispatches work");
    option(16,PG_TITLES,0,"All holdings");
}

static void news_card(void)
{
    uint8_t n=U.ref;
    if (!n) { country_news(); return; }
    art(n==ACT_PACT ? I_CHAPEL : I_PAPER,5,"RECORDED");
    status_line(6);
    if (n==ACT_PACT) {
        gold(8,powers[R.patron]); row(9,"A second shadow follows.");
    } else if (n==ACT_STUDY) {
        gold(8,R.research==1 ? "Coils unlocked" : "Seals unlocked");
        row(9,R.research==1 ? "Visit Engine Hall." : "Visit Seal Court.");
    } else if (n==ACT_LEND) {
#ifdef MINE_HOURS
        uint8_t ward=HRS.last_arg;
        if (ward<WARDS) {
            uint8_t left=R.maturity[ward];
            gold(8,families[R.dynasty[ward]]); add(8," owes "); money(8,R.claim[ward]);
            caption(9,"Auto payment in ",left); add(9,left==1u ? " shift." : " shifts.");
        }
#else
        gold(8,"You hold the note.");
        row(9,"Four shifts until collection.");
#endif
    } else if (n==ACT_CREDIT) {
        gold(8,"Your signature is enough.");
        row(9,"House debt    "); money(9,R.debt);
#ifndef MINE_HOURS
    } else if (n==ACT_LOCAL_BUILD) {
        gold(8,"East gallery opened.");
        row(9,"A second drill is installed.");
#endif
    } else if (n==ACT_TRADE) {
        gold(8,"No witnesses. So far.");
        caption(9,"Heat   ",R.heat);
        if (R.hearing) {
            gold(8,"The customs clerk saw you.");
            option(13,PG_LOANS,0,"Hearing in "); num(13,R.hearing); add(13,R.hearing==1u ? " shift" : " shifts");
        }
    } else if (n==ACT_QUASH) {
        gold(8,"The clerk lost the file.");
        row(9,"Hearing dismissed.");
        caption(11,"Leverage left   ",R.leverage);
    } else if (n==ACT_CONTRACT) gold(8,"One favour earned.");
    else gold(8,"Debt cleared.");
    if (R.act_value) { row(11,"Received    "); money(11,R.act_value); }
    if (R.act_cost) { row(12,"Paid    "); money(12,R.act_cost); }
    option(15,OP_BACK,0,"Continue");
}

void page_directory(void) MINE_BANKED
{
    switch (U.page) {
    case PG_TITLES: titles(); break;
    case PG_REPORT: report(); break;
    case PG_LETTERS: letters(); break;
#ifndef MINE_HOURS
    case PG_OFFICERS: roster(); break;
    case PG_OFFICER: interview(); break;
    case PG_WATCH: jobs(); break;
    case PG_POST: steward(); break;
#endif
    case PG_NEWS: news_card(); break;
    }
}
