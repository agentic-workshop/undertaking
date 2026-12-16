#include "type.h"
#include "leaders.h"
#include "risk.h"

static const char *const vocations[]={"Mine","Rail","Ward"};
static const char *const office_names[]={"Master of Works","Keeper of the Purse",
    "House Envoy","Keeper of Lanterns"};
static const char *const office_duties[]={"Mine and rail authority +1.","Holding upgrades cost $1 less.",
    "Strengthens ward support.","Darkness protection +2."};
static const char *const ranks[]={"Retained","Lieutenant","Captain","Principal"};
static const char *const quirks[]={"Practical","Trackwise","Tactful","Methodical","Stubborn","Restless"};
static const char *const quirk_duties[]={"Mine +1  Ward -1","Rail +1  Mine -1","Ward +1  Rail -1",
    "Ward +1  Mine -1","Mine +1  Rail -1","Rail +1  Ward -1"};

static uint8_t received_alive(uint8_t slot)
{
    return slot<STAFF && R.officer[slot].hired && R.officer[slot].dead!=DEAD;
}

static uint8_t on_file(uint8_t slot)
{
    for (uint8_t office=0;office<HOURS_POSTS;++office)
        if (HRS.office[office]==slot+1u) return office;
    return NONE;
}

/* The seven framed paintings have permanent identity numbers. The
 * hiring lists are shuffled on each deed, so never use a list index. */
static uint8_t painting(uint8_t id)
{
    return id ? I_FACE0+id-1u : I_RIDER;
}

static void gallery(void)
{
    char name[HOURS_PROFILE_LENGTH];
    uint8_t id=U.leaf;
    art(painting(id),10u,0);
    hours_candidate_name(id,name);
    headline(11,name);
    gold(12,vocations[hours_candidate_vocation(id)]);
    hours_candidate_text(id,HL_ORIGIN,name);
    add(12,"   "); add(12,name);
    hours_candidate_text(id,HL_HISTORY,name);
    row(13,name);
    if (hours_candidate_signed(id)) hint(14,"Signed with the House");
    else { row(14,"Hiring fee "); money(14,hours_candidate_fee(id)); }
    option(15,PG_CANDIDATE,id,"Open interview");
}

void hours_retainer(uint8_t id,uint8_t seat) MINE_BANKED
{
    char name[HOURS_PROFILE_LENGTH];
    /* A cancelled appointment can replace the pending quote argument.
     * The new officer's seat still identifies the signed candidate. */
    if (seat && seat<=STAFF && R.officer[seat-1u].hired)
        id=HRS.leader[seat-1u].identity;
    hours_candidate_name(id,name);
    if (id<HALL_SITTERS) art(painting(id),10u,name);
    else {
        art(I_HOURS_FACE+id,5u,name);
        hours_candidate_text(id,HL_ORIGIN,name);
        gold(6,name);
        hours_candidate_text(id,HL_HISTORY,name);
        row(7,name);
        headline(10,"RETAINER SIGNED");
    }
    row(11,vocations[hours_candidate_vocation(id)]);
    add(11,"    No working post");
    row(12,"Retainer    "); money(12,R.act_cost);
    status_line(13);
    if (seat) {
        option(14,PG_WATCH,seat-1u,"Choose a working post");
        option(15,PG_OFFICE,seat-1u,"Choose a House office");
    }
}

static void hiring_hall(void)
{
    if (U.tab==HALL_PORTRAITS) { gallery(); return; }
    headline(1,"THE HIRING HALL");
    gold(2,"Free seats "); num(2,hours_free_seats());
    add(2,"  House "); money(2,R.cash);
    uint8_t first=4u*U.leaf;
    char name[HOURS_NAME_LENGTH];
    for (uint8_t i=0;i<4u;++i) {
        uint8_t id=hours_candidate_at(U.tab,first+i);
        uint8_t y=4u+2u*i;
        hours_candidate_name(id,name);
        option(y,PG_CANDIDATE,id,name);
        if (hours_candidate_signed(id)) hint(y+1u,"   Signed before");
        else {
            row(y+1u,"   Fee "); money(y+1u,hours_candidate_fee(id));
            add(y+1u,"    "); add(y+1u,quirks[hours_candidate_quirk(id)]);
        }
    }
    option(13,PG_OFFICERS,0,"Officers of the House");
    option(14,PG_MANUAL,HI_RETAIN,"[i] Signing an officer");
}

static void intake_terms(uint8_t y,uint8_t xp,uint8_t loyalty)
{
    num(y,xp);
    add(y,"   Loyalty "); num(y,loyalty);
}

static void interview(void)
{
    uint8_t id=U.ref;
    if (id>=HOURS_CANDIDATES) return;
    char text[HOURS_PROFILE_LENGTH];
    hours_candidate_name(id,text);
    art(I_HOURS_FACE+id,5,text);
    uint8_t trade=hours_candidate_vocation(id);
    row(6,vocations[trade]);
    add(6," vocation");
    hours_candidate_text(id,HL_ORIGIN,text);
    add(6,"    "); add(6,text);
    hours_candidate_text(id,HL_HISTORY,text);
    row(7,text);
    uint8_t intake=3u*hours_level(HX_RECRUITING);
    uint8_t loyalty=60u+intake;
    uint8_t signed_before=hours_candidate_signed(id);
    uint8_t a=hours_candidate_grade(id)+(!signed_before && loyalty>=75u);
    row(8,"Base authority");
    option(9,PG_MANUAL,HI_AUTHORITY,"[i] Mine "); num(9,a+(trade==HV_MINE));
    add(9,"  Rail "); num(9,a+(trade==HV_RAIL));
    add(9,"  Ward "); num(9,a+(trade==HV_WARD));
    uint8_t quirk=hours_candidate_quirk(id);
    option(10,PG_MANUAL,HI_QUIRK_0+quirk,"[i] "); add(10,quirks[quirk]);
    row(11,quirk_duties[quirk]); add(11," at level 2");
    if (signed_before) {
        uint8_t seat=hours_candidate_seat(id);
        gold(13,"The House signed this name.");
        if (seat!=NONE) option(14,PG_OFFICER,seat,"Open personnel record");
    } else {
        option(12,PG_MANUAL,HI_XP,"[i] Starting XP ");
        intake_terms(12,intake,loyalty);
        review(14,ACT_RECRUIT,id,"Hire for ");
        money(14,hours_candidate_fee(id));
    }
    if (hours_office_filed(HO_WORKS)) hint(15,"Works adds 1 to Mine and Rail.");
    option(16,OP_BACK,0,"Return to the hall");
}

static void roster(void)
{
    headline(0,"OFFICERS OF THE HOUSE");
    gold(1,"Seats open    "); num(1,hours_free_seats());
    uint8_t first=4u*U.leaf;
    for (uint8_t i=0;i<4u;++i) {
        uint8_t slot=first+i,y=3u+2u*i;
        if (slot>=STAFF) break;
        if (!R.officer[slot].hired) {
            row(y,"Seat "); num(y,slot+1u); add(y,"    Vacant");
            continue;
        }
        option(y,PG_OFFICER,slot,person(slot+1u));
        if (R.officer[slot].dead==DEAD) hint(y+1u,"   In memoriam");
        else {
            uint8_t post=hours_appointment(slot);
            row(y+1u,"   "); add(y+1u,post==NONE ? "No working post" : site(post));
            add(y+1u,"    "); add(y+1u,ranks[HRS.leader[slot].rank]);
        }
    }
    option(12,PG_CANDIDATES,0,"Visit the hiring hall");
    option(13,PG_POST,CITY_COUNCIL,"Choose city regent");
    option(14,PG_MANUAL,HI_POST,"[i] Service and office");
}

static void officer_card(void)
{
    uint8_t slot=U.ref;
    if (slot>=STAFF) return;
    if (!R.officer[slot].hired) {
        headline(0,"VACANT SEAT");
        option(4,PG_CANDIDATES,0,"Visit the hiring hall");
        return;
    }
    const HoursLeader *p=&HRS.leader[slot];
    art(I_HOURS_FACE+p->identity,5,person(slot+1u));
    if (R.officer[slot].dead==DEAD) {
        gold(7,"Lost in service.");
        char history[HOURS_PROFILE_LENGTH];
        hours_candidate_text(p->identity,HL_HISTORY,history);
        row(9,history);
        option(12,PG_LETTERS,0,"Read the night post");
        option(15,OP_BACK,0,"Return");
        return;
    }
    uint8_t post=hours_appointment(slot),office=on_file(slot);
    row(6,vocations[hours_leader_vocation(slot)]);
    add(6,"  "); add(6,post==NONE ? "No working post" : site(post));
    uint8_t level=hours_level_earned(slot),quirk=hours_quirk(slot);
    option(7,PG_MANUAL,HI_XP,"[i] XP "); num(7,p->xp);
    option(8,PG_MANUAL,HI_LEVEL,"[i] Service level "); num(8,level);
    option(9,PG_MANUAL,HI_RANK,"[i] Rank "); add(9,ranks[p->rank]);
    option(10,PG_MANUAL,HI_OFFICE,"[i] ");
    add(10,office==NONE ? "No House office" : office_names[office]);
    option(11,PG_MANUAL,HI_QUIRK_0+quirk,"[i] "); add(11,quirks[quirk]);
    add(11,level<2u ? "   At level 2" : "   Active");
    option(12,PG_WATCH,slot,"Choose a working post");
    option(13,PG_OFFICE,slot,"Choose a House office");
    if (p->rank<3u) review(14,ACT_RANK,slot,"Review promotion");
    option(15,PG_SHEET,SHEET_PERSON+slot,"Read complete sheet");
    if (post==NONE && office==NONE)
        review(16,ACT_RETIRE_STAFF,slot,"Review retirement");
    else option(16,PG_HOURS_DISPATCH,slot,"Choose tactical kit");
}

static uint8_t occupant(uint8_t post)
{
    return post==CITY_COUNCIL ? R.regent : R.site[post].officer;
}

static void working_posts(void)
{
    uint8_t slot=U.ref;
    if (!received_alive(slot)) {
        headline(0,"NO ACTIVE OFFICER");
        option(4,PG_OFFICERS,0,"See the House roster");
        return;
    }
    headline(0,person(slot+1u));
    gold(1,"WORKING POSTS");
    uint8_t post=hours_appointment(slot);
    if (post==NONE) row(2,"Available for a post");
    else {
        row(2,"Current post "); add(2,site(post));
    }
    uint8_t first=5u*U.leaf;
    for (uint8_t i=0;i<5u;++i) {
        uint8_t place=first+i,y=4u+2u*i;
        if (place>CITY_COUNCIL) break;
        if (place<TITLES && !R.site[place].owned) {
            row(y,site(place));
            hint(y+1u,"   No lease");
            continue;
        }
        if (place==post) {
            gold(y,site(place));
            hint(y+1u,"   Current post");
        } else {
            review(y,ACT_ASSIGN,HOURS_ASSIGN(place,slot+1u),site(place));
            uint8_t seat=occupant(place);
            row(y+1u,seat ? "   Held by " : "   Vacant");
            if (seat) add(y+1u,person(seat));
        }
    }
    option(14,PG_MANUAL,HI_POST,"[i] How appointments work");
    if (post!=NONE) review(15,ACT_ASSIGN,HOURS_ASSIGN(post,0),"Recall from current post");
}

static void post_staff(void)
{
    uint8_t post=U.ref;
    if (post>CITY_COUNCIL) return;
    uint8_t seat=occupant(post);
    headline(0,site(post));
    row(2,post==CITY_COUNCIL ? "Current Regent " : "Current steward ");
    add(2,person(seat));
    if (post<TITLES && !R.site[post].owned) {
        gold(5,"The House needs a lease here.");
        option(14,PG_TITLES,0,"Consult the deeds");
        return;
    }
    uint8_t first=3u*U.leaf;
    for (uint8_t i=0;i<3u;++i) {
        uint8_t slot=first+i,y=4u+2u*i;
        if (slot>=STAFF) break;
        if (seat==slot+1u) {
            gold(y,person(seat));
            hint(y+1u,"   Already serving here");
        } else if (received_alive(slot)) {
            uint8_t current=hours_appointment(slot);
            review(y,ACT_ASSIGN,HOURS_ASSIGN(post,slot+1u),"Appoint ");
            add(y,person(slot+1u));
            row(y+1u,current==NONE ? "   Available" : "   From ");
            if (current!=NONE) add(y+1u,site(current));
        } else {
            row(y,"Seat "); num(y,slot+1u);
            add(y,R.officer[slot].hired ? "    In memoriam" : "    Vacant");
        }
    }
    option(12,PG_CANDIDATES,0,"Visit the hiring hall");
    option(13,PG_OFFICERS,0,"Officers of the House");
    if (seat) review(14,ACT_ASSIGN,HOURS_ASSIGN(post,0),"Recall current officer");
    option(15,PG_MANUAL,post==CITY_COUNCIL ? HI_POST : HI_STEWARD,
           post==CITY_COUNCIL ? "[i] How appointments work" : "[i] What stewards do");
}

uint8_t hours_role_pages(void) MINE_BANKED
{
    uint8_t living=0;
    for (uint8_t slot=0;slot<STAFF;++slot)
        if (received_alive(slot)) ++living;
    return living>ROLE_PAGE_SIZE ? 2u : 1u;
}

/* Use the same review and signing path as Officer > Choose a House
 * office. Only living retainers appear here. Skip gaps in the roster. */
static void fill_role(uint8_t office)
{
    uint8_t seat=HRS.office[office],skip=U.leaf*ROLE_PAGE_SIZE,y=5;
    headline(0,office_names[office]);
    gold(1,office_duties[office]);
    if (seat && received_alive(seat-1u)) {
        option(3,PG_OFFICER,seat-1u,"Serving   ");
        add(3,person(seat));
        review(4,ACT_OFFICE,office<<4,"Relinquish office");
    } else row(3,"This office is vacant.");
    for (uint8_t slot=0;slot<STAFF && y<5u+ROLE_PAGE_SIZE;++slot) {
        if (!received_alive(slot)) continue;
        if (skip) { --skip; continue; }
        if (seat!=slot+1u) {
            review(y,ACT_OFFICE,(office<<4)|(slot+1u),"Appoint ");
            add(y,person(slot+1u));
        } else row(y,"Already in office.");
        ++y;
    }
    if (y==5u) hint(5,"Hire an officer first.");
    option(14,PG_CANDIDATES,0,"Hiring hall");
    option(15,PG_MANUAL,HI_OFFICE,"[i] How offices work");
}

static void offices(void)
{
    if (U.ref>=HOUSE_ROLE && U.ref<HOUSE_ROLE+HOURS_POSTS) {
        fill_role(U.ref-HOUSE_ROLE);
        return;
    }
    uint8_t slot=U.ref;
    if (!received_alive(slot)) {
        headline(0,"NO ACTIVE OFFICER");
        option(4,PG_OFFICERS,0,"See the House roster");
        return;
    }
    headline(0,person(slot+1u));
    gold(1,"OFFICES OF THE HOUSE");
    uint8_t held=on_file(slot);
    for (uint8_t office=0;office<HOURS_POSTS;++office) {
        uint8_t y=3u+3u*office,seat=HRS.office[office];
        if (held==office) {
            review(y,ACT_OFFICE,office<<4,"Relinquish office");
            gold(y+2u,office_names[office]);
        } else {
            review(y,ACT_OFFICE,(office<<4)|(slot+1u),office_names[office]);
            row(y+2u,seat ? "Held by " : "Vacant");
            if (seat) add(y+2u,person(seat));
        }
        row(y+1u,office_duties[office]);
    }
    option(15,PG_MANUAL,HI_OFFICE,"[i] How offices work");
}

void hours_page_roster(void) MINE_BANKED
{
    switch (U.page) {
    case PG_CANDIDATES: hiring_hall(); break;
    case PG_CANDIDATE: interview(); break;
    case PG_OFFICERS: roster(); break;
    case PG_OFFICER: officer_card(); break;
    case PG_POST: post_staff(); break;
    case PG_WATCH: working_posts(); break;
    case PG_OFFICE: offices(); break;
    }
}

void hours_page_leaders(void) MINE_BANKED
{
    hours_page_roster();
}

static uint8_t quote_recruitment(uint8_t id)
{
    char title[HOURS_NAME_LENGTH];
    hours_candidate_name(id,title);
    gold(4,title);
    row(6,"Hiring takes one free seat.");
    row(7,"Fee    "); money(7,hours_candidate_fee(id));
    caption(8,"Seats available    ",hours_free_seats());
    row(9,"House cash    "); money(9,R.cash);
    uint8_t intake=3u*hours_level(HX_RECRUITING);
    row(10,"Starting XP "); intake_terms(10,intake,60u+intake);
    row(11,"Choose their duty after hiring.");
    if (hours_candidate_signed(id)) {
        gold(12,"Already signed with the House.");
        return ALREADY;
    }
    if (!hours_free_seats()) {
        gold(12,"All twelve seats are held.");
        return FULL;
    }
    if (!campaign_enough(hours_candidate_fee(id))) {
        gold(12,"Insufficient House cash.");
        return SHORT_CASH;
    }
    return OKAY;
}

static uint8_t quote_promotion(uint8_t slot)
{
    gold(4,person(slot+1u));
    uint8_t rank=HRS.leader[slot].rank;
    row(6,"Bestow    "); add(6,ranks[rank<3u ? rank+1u : rank]);
    row(7,"Fee    "); money(7,hours_rank_cost(slot));
    caption(8,"Experience    ",HRS.leader[slot].xp);
    add(8," / "); num(8,hours_rank_need(slot));
    row(9,"House cash    "); money(9,R.cash);
    row(10,"Rank adds 1 authority.");
    uint8_t loyalty=HRS.leader[slot].loyalty;
    caption(11,"Loyalty rises by    ",loyalty>92u ? 100u-loyalty : 8u);
    if (rank>=3u) {
        gold(12,"Highest rank already held.");
        return FULL;
    }
    if (HRS.leader[slot].xp<hours_rank_need(slot)) {
        gold(12,"More service required.");
        return NOT_READY;
    }
    if (!campaign_enough(hours_rank_cost(slot))) {
        gold(12,"Insufficient House cash.");
        return SHORT_CASH;
    }
    return OKAY;
}

static uint8_t quote_post(uint8_t post,uint8_t seat)
{
    gold(4,site(post));
    if (post<TITLES && !R.site[post].owned) {
        gold(6,"Lease this holding first.");
        return NEED_TITLES;
    }
    if (seat && !received_alive(seat-1u)) {
        gold(6,"This officer is unavailable.");
        return NO_OFFICER;
    }
    uint8_t current=occupant(post);
    row(5,"Current "); add(5,person(current));
    if (current==seat) {
        gold(6,seat ? "Already serving here." : "The post is vacant.");
        return ALREADY;
    }
    if (seat) { row(6,"Appoint "); add(6,person(seat)); }
    else { row(6,"Recall "); add(6,person(current)); }
    if (seat) {
        uint8_t prior=hours_appointment(seat-1u);
        if (prior!=NONE && prior!=post) {
            row(7,"Vacates    "); add(7,site(prior));
        }
    }
    if (post<TITLES) hours_risk_post_review(post,seat);
    else {
        row(10,"Regency protects votes.");
        row(13,"House pays $0.");
    }
    return OKAY;
}

static void quote_office(uint8_t office,uint8_t seat)
{
    gold(4,office_names[office]);
    row(6,"On file    "); add(6,person(HRS.office[office]));
    row(7,"Incoming    "); add(7,person(seat));
    if (seat) {
        uint8_t prior=on_file(seat-1u);
        if (prior!=NONE && prior!=office) {
            row(9,"Vacates   "); add(9,office_names[prior]);
        }
    }
    row(11,office_duties[office]);
    row(12,"Working posts stay in force.");
    row(13,"No fee is due.");
}

static void quote_retirement(uint8_t slot)
{
    gold(4,person(slot+1u));
    row(6,"Retire from House service.");
    caption(7,"Frees seat    ",slot+1u);
    gold(8,"The signature closes for good.");
    row(9,"House pays $0. Refund $0.");
    row(10,"Past dispatches keep this name.");
    uint8_t status=hours_retirement_check(slot);
    if (status==NOT_READY) gold(12,"End the post, office or order.");
    else if (status==WAIT_DUE) gold(12,"Wait for the officer's mail.");
    else if (status!=OKAY) gold(12,"Officer unavailable for release.");
}

uint8_t hours_leader_review(uint8_t code,uint8_t arg) MINE_BANKED
{
    uint8_t duty=arg>>4,seat=arg&15u;
    if (code==ACT_RECRUIT && arg<HOURS_CANDIDATES) return quote_recruitment(arg);
    else if (code==ACT_RANK && received_alive(arg)) return quote_promotion(arg);
    else if (code==ACT_RETIRE_STAFF && arg<STAFF) quote_retirement(arg);
    else if (code==ACT_ASSIGN && duty<=CITY_COUNCIL && seat<=STAFF) return quote_post(duty,seat);
    else if (code==ACT_OFFICE && duty<HOURS_POSTS && seat<=STAFF) quote_office(duty,seat);
    else {
        gold(5,"The order cannot be filed.");
        return NO_OFFICER;
    }
    return OKAY;
}
