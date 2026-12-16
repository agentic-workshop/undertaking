#include "orders.h"
#include "geology.h"
#include "fuel.h"
#include "risk.h"
#include "talents.h"
#include "workers.h"
#include <string.h>

typedef struct {
    uint8_t mode, floor, survey, drainage, hands, protect, hot;
    uint8_t limit, blocked, ready;
    int16_t score;
} Survey;

uint8_t hours_plan_cap(uint8_t mode) MINE_BANKED
{
    static const uint8_t caps[HP_COUNT]={0u,48u,100u,56u,80u};
    if (mode>=16u) return 0;
    mode=HP_BASE(mode);
    if (mode==HP_NONE || mode>=HP_COUNT) return 0;
    return caps[mode]+2u*hours_level(HX_SURVEY);
}

uint8_t hours_plan_pending(uint8_t pit) MINE_BANKED
{
    if (pit>=PITS) return 0;
    const HoursPlanData *p=&HRS.plan[pit];
    return p->mode && p->result!=HPO_DONE && p->result!=HPO_OFFICER &&
        p->result!=HPO_REVOKED && p->result!=HPO_EXHAUSTED;
}

void hours_plan_recall(void) MINE_BANKED
{
    for (uint8_t id=0;id<PITS;++id) {
        HoursPlanData *p=&HRS.plan[id];
        if (hours_plan_pending(id) &&
            (!p->officer || p->officer>STAFF || R.site[id].officer!=p->officer ||
             R.officer[p->officer-1u].dead==DEAD)) {
            p->result=HPO_OFFICER;
        }
    }
}

static uint8_t drill(uint8_t kind)
{
    return kind==B_DRILL || kind==B_HEAVY_DRILL;
}

static uint8_t defence(uint8_t kind)
{
    return kind==B_TURRET || kind==B_ARC;
}

/* Return 1 for an idle hand or the exhausted rig's index plus 2. The
 * old post keeps its worker until every cart has finished calling there. */
static uint8_t available_hand(uint8_t id)
{
    if (hours_crew_posted(id)<HRS.crew[id].hands) return 1u;
    for (uint8_t i=0;i<mine_sim.machine_count;++i) {
        const SimMachine *m=&mine_sim.machines[i];
        if (drill(m->kind) && hours_staffed(id,i) && sim_retire_drill_reason(m->x,m->y)==P_OK)
            return i+2u;
    }
    return 0;
}

static void add_work(const Survey *s,HoursPlanQuote *q,uint8_t x,uint8_t y,uint8_t kind,uint8_t wet)
{
    uint8_t cost=kind==HOURS_PLAN_REPAIR ? sim_repair_cost(x,y) : sim_build_price(x,y,kind);
    uint8_t discount=0;
    if (kind==B_TUNNEL || kind==B_SINK) discount=s->survey;
    if (wet && s->drainage) discount+=s->drainage-1u;
    cost=discount<cost ? cost-discount : 1u;
    if (wet) {
        /* The next rank saves $1 only on wet work still above the floor.
         * A route has at most one gallery's worth of cuts. */
        uint8_t saves=s->drainage<HOURS_LEVELS && cost>1u;
        q->drainage|=HPD_WET_PLAN;
        q->drainage+=saves;
        if (!q->work) q->drainage|=HPD_WET_JOB|(saves ? HPD_JOB_SAVES : 0u);
    }
    if (!q->work) {
        q->work=kind;
        q->x=x;
        q->y=y;
        q->cost=cost;
    }
    q->total+=cost;
}

static uint8_t future_pad(const Survey *s,uint8_t x,uint8_t row,uint8_t bottom)
{
    return row>s->floor && row<=bottom && !(row%WORLD_SINK_STEP) &&
        hours_rock_row(row-1u) && hours_rock(mine_sim.seed,x,row-1u)==TERRAIN_CAVERN;
}

static uint8_t cut(const Survey *s,uint8_t x,uint8_t y,uint8_t bottom,uint8_t *wet)
{
    for (uint8_t row=y-2u;row<=y+1u;++row) {
        if (world_terrain_cells[row][x]>=WORLD_CELL_FLOOR || future_pad(s,x,row,bottom) ||
            future_pad(s,x,row+1u,bottom)) return HPO_ROUTE;
    }
    if (!hours_rock_row(y) && !hours_rock_row(y-1u)) return HPO_NONE;
    Terrain a=world_terrain_cells[y][x] ? TERRAIN_ROCK : hours_rock(mine_sim.seed,x,y);
    Terrain b=world_terrain_cells[y-1u][x] ? TERRAIN_ROCK : hours_rock(mine_sim.seed,x,y-1u);
    if (a==TERRAIN_HARD_ROCK || b==TERRAIN_HARD_ROCK) return HPO_STONE;
    *wet=a==TERRAIN_WATER || b==TERRAIN_WATER;
    return *wet && !s->drainage ? HPO_WATER : HPO_NONE;
}

static uint8_t latest_stop(uint8_t prior,uint8_t next)
{
    /* Financial refusal takes precedence over obstructions elsewhere. */
    if (next==HPO_BUDGET || prior==HPO_EMPTY) return next;
    if (prior==HPO_BUDGET) return prior;
    if (next==HPO_LIMIT || next==HPO_CREW || next==HPO_FUEL) return next;
    if (prior==HPO_LIMIT || prior==HPO_CREW || prior==HPO_FUEL) return prior;
    if (next==HPO_WATER || next==HPO_STONE || next==HPO_TECH) return next;
    return prior;
}

static uint8_t stop_reason(PlacementReason reason)
{
    if (reason==P_LIMIT) return HPO_LIMIT;
    if (reason==P_FUNDS) return HPO_CASH;
    if (reason==P_LOCKED || reason==P_TIER) return HPO_TECH;
    if (reason==P_HARD_ROCK) return HPO_STONE;
    if (reason==P_WATER) return HPO_WATER;
    return HPO_ROUTE;
}

static uint8_t prospect(const Survey *s,HoursPlanQuote *q,uint8_t x,uint8_t y,uint8_t kind)
{
    uint8_t inward=x<SHAFT_X ? SHAFT_X-1u : SHAFT_X+1u;
    int8_t step=x<SHAFT_X ? -1 : 1;
    uint8_t lamp_distance=255u, distance=0;
    const SimMachine *machine=sim_machine_at(x,y);
    if (machine && !drill(machine->kind)) return HPO_ROUTE;
    if (machine && kind==B_TURRET) return HPO_ROUTE;
    if (machine && machine->hp && machine->connected) return HPO_EMPTY;
    if (!machine && mine_sim.machine_count>=SIM_MACHINE_CAPACITY) return HPO_LIMIT;
    if (!s->hands && (!machine || !hours_staffed(R.active,machine-mine_sim.machines)))
        return HPO_CREW;
    if (!machine && (world_pad_flags(x,y)&WORLD_PAD_STRUCTURE)) return HPO_ROUTE;

    q->target_x=x;
    q->target_y=y;
    uint8_t bottom=s->floor;
    for (;bottom<y;bottom+=WORLD_SINK_STEP)
        add_work(s,q,SHAFT_X,bottom,B_SINK,0);
    if (future_pad(s,x,y+1u,bottom) || future_pad(s,x,y+2u,bottom)) return HPO_ROUTE;
    for (uint8_t col=inward;;col=(uint8_t)(col+step)) {
        ++distance;
        if (!world_is_gallery_pad(col,y) && !future_pad(s,col,y,bottom)) {
            uint8_t wet=0;
            uint8_t reason=cut(s,col,y,bottom,&wet);
            if (reason) return reason;
            add_work(s,q,col,y,B_TUNNEL,wet);
        }
        if (world_has_lamp(col,y)) lamp_distance=distance;
        if (!world_is_lit(col,y) && (lamp_distance==255u || distance-lamp_distance>WORLD_LAMP_RADIUS)) {
            add_work(s,q,col,y,B_LAMP,0);
            lamp_distance=distance;
        }
        if (col==x) break;
        if (!world_rail_kind(col,y)) add_work(s,q,col,y,B_RAIL,0);
    }
    if (!machine) add_work(s,q,x,y,kind,0);
    else if (!machine->hp) add_work(s,q,x,y,HOURS_PLAN_REPAIR,0);
    if (!q->work) return HPO_ROUTE;
    if (q->work!=HOURS_PLAN_REPAIR) {
        PlacementReason reason=world_place_reason(q->x,q->y,q->work,mine_sim.tech);
        if (reason!=P_OK) return stop_reason(reason);
    }
    return HPO_PROGRESS;
}

static int16_t merit(const Survey *s,const HoursPlanQuote *q,uint8_t ore,uint8_t tier)
{
    switch (s->mode) {
    case HP_THRIFT:
        return (int16_t)(ore>>1)-((int16_t)q->total*7);
    case HP_YIELD:
        return (int16_t)ore*sim_ore_price(tier)-(int16_t)q->total*2;
    case HP_SAFETY:
        return (int16_t)(ore>>2)-(int16_t)q->total*3-
            (int16_t)(q->target_y-WORLD_FIRST_LEVEL_Y)*4+
            (world_is_lit(q->target_x,q->target_y) ? 24 : 0);
    default:
        return (int16_t)ore*4-(int16_t)q->total*3;
    }
}

static void consider(Survey *s,HoursPlanQuote *best,uint8_t x,uint8_t y,uint8_t kind,
                     uint8_t ore,uint8_t tier)
{
    HoursPlanQuote q={0};
    uint8_t result=prospect(s,&q,x,y,kind);
    if (result==HPO_PROGRESS && q.total>s->limit) result=HPO_BUDGET;
    if (result!=HPO_PROGRESS) {
        s->blocked=latest_stop(s->blocked,result);
        return;
    }
    int16_t score=merit(s,&q,ore,tier);
    if (s->ready && score<=s->score) return;
    s->ready=1;
    s->score=score;
    *best=q;
    best->result=result;
}

/* The works office sends one order to the ordinary construction system per
 * shift. The whole projected route must fit the mandate. Before each order
 * the survey reads live stock and every inward pad of each candidate. */
static void survey_faces(Survey *s,HoursPlanQuote *q)
{
    uint8_t last=s->floor+2u*WORLD_SINK_STEP;
    if (last>WORLD_LAST_LEVEL_Y) last=WORLD_LAST_LEVEL_Y;
    for (uint8_t y=WORLD_FIRST_LEVEL_Y;y<=last;++y) {
        uint8_t coal=hours_coal_column(mine_sim.seed,y);
        uint8_t first=s->mode==HP_FUEL ? coal : WORLD_GALLERY_LEFT;
        uint8_t end=s->mode==HP_FUEL ? coal : WORLD_GALLERY_RIGHT;
        if (!first) continue;
        for (uint8_t x=first;x<=end;++x) {
            if (x==SHAFT_X || (s->mode!=HP_FUEL && x==coal)) continue;
            uint8_t ore=world_ore_remaining(x,y);
            if (!ore) continue;
            uint8_t tier=world_ore_tier(x,y);
            if (!tier) continue;
            if (tier>1u && !(mine_sim.tech&TECH_HEAVY_DRILL)) {
                s->blocked=latest_stop(s->blocked,HPO_TECH);
                continue;
            }
            consider(s,q,x,y,tier>1u ? B_HEAVY_DRILL : B_DRILL,ore,tier);
        }
    }
}

static void survey_guard(Survey *s,HoursPlanQuote *q)
{
    if (!s->hands) { s->blocked=HPO_CREW; return; }
    if (mine_sim.machine_count==SIM_MACHINE_CAPACITY) { s->blocked=HPO_LIMIT; return; }
    uint8_t stock=0;
    for (uint8_t y=WORLD_FIRST_LEVEL_Y;y<=s->floor;++y) {
        for (uint8_t x=WORLD_GALLERY_LEFT;x<=WORLD_GALLERY_RIGHT;++x) {
            if (world_place_reason(x,y,B_TURRET,mine_sim.tech)!=P_OK) continue;
            /* Place a watch next to the greatest stock it can cover. */
            for (uint8_t i=0;i<mine_sim.machine_count;++i) {
                const SimMachine *m=&mine_sim.machines[i];
                if (!drill(m->kind) || !m->connected || !m->hp || m->y!=y) continue;
                if (m->x+3u<x || x+3u<m->x) continue;
                /* A dry property can still fortify the existing haulage
                 * before it develops a fresh face. */
                uint8_t nearby=world_ore_remaining(m->x,y)+1u;
                if (nearby<=stock) continue;
                HoursPlanQuote candidate={0};
                add_work(s,&candidate,x,y,B_TURRET,0);
                if (candidate.total>s->limit) {
                    s->blocked=HPO_BUDGET;
                    continue;
                }
                stock=nearby;
                candidate.target_x=x;
                candidate.target_y=y;
                candidate.result=HPO_PROGRESS;
                *q=candidate;
                s->ready=1;
            }
        }
    }
    if (s->ready) return;
    /* Protect the shaft mouth if there is no useful underground post. */
    for (uint8_t x=SHAFT_X-3u;x<=SHAFT_X+3u;++x) {
        if (world_place_reason(x,WORLD_SURFACE_Y,B_TURRET,mine_sim.tech)!=P_OK) continue;
        HoursPlanQuote candidate={0};
        add_work(s,&candidate,x,WORLD_SURFACE_Y,B_TURRET,0);
        if (candidate.total>s->limit) { s->blocked=HPO_BUDGET; return; }
        candidate.target_x=x;
        candidate.target_y=WORLD_SURFACE_Y;
        candidate.result=HPO_PROGRESS;
        *q=candidate;
        s->ready=1;
        return;
    }
}

static uint8_t surface_service(Survey *s,HoursPlanQuote *q)
{
    if (!mine_sim.lift.hp) {
        if (house.drum) return HPO_PLANT;
        add_work(s,q,SHAFT_X,WORLD_SURFACE_Y,HOURS_PLAN_REPAIR,0);
        return HPO_PROGRESS;
    }
    uint8_t boiler=0,crane=0;
    const SimMachine *broken=0;
    for (uint8_t i=0;i<mine_sim.machine_count;++i) {
        const SimMachine *m=&mine_sim.machines[i];
        if (m->kind==B_BOILER) {
            if (m->hp) {
                boiler=1;
                if (m->timer) s->hot=1;
            }
            else broken=m;
        }
        if (m->kind==B_CRANE) {
            if (m->hp) crane=1;
            else {
                add_work(s,q,m->x,m->y,HOURS_PLAN_REPAIR,0);
                return HPO_PROGRESS;
            }
        }
        if (defence(m->kind) && m->hp && hours_staffed(R.active,i)) s->protect=1;
    }
    if (!boiler && broken) {
        add_work(s,q,broken->x,broken->y,HOURS_PLAN_REPAIR,0);
        return HPO_PROGRESS;
    }
    return boiler && crane ? HPO_NONE : HPO_PLANT;
}

/* A standing instruction may keep a paid crew productive without committing
 * to a second hire or drawing on the separate coal order. Only consider a
 * sound route with stock, never an abandoned rig on a dry or severed line. */
static uint8_t standing_service(uint8_t id,const Survey *s,HoursPlanQuote *q)
{
    const SimMachine *idle=0,*fuel=0;
    uint8_t working=0;
    for (uint8_t i=0;i<mine_sim.machine_count;++i) {
        const SimMachine *m=&mine_sim.machines[i];
        uint8_t rig=drill(m->kind);
        if (!rig && !defence(m->kind)) continue;
        if (rig && (!m->connected || !world_ore_remaining(m->x,m->y))) continue;
        uint8_t coal=rig && hours_coal(mine_sim.seed,m->x,m->y);
        if (hours_staffed(id,i)) {
            if (!m->hp) {
                add_work(s,q,m->x,m->y,HOURS_PLAN_REPAIR,0);
                return HPO_PROGRESS;
            }
            if (coal && !fuel) fuel=m;
            if (rig && (s->mode==HP_FUEL)==coal) working=1;
        } else if (!idle && m->hp && s->hands &&
                   (rig ? ((s->mode==HP_FUEL)==coal) : (s->mode==HP_SAFETY && !s->protect))) {
            idle=m;
        }
    }
    if (!HRS.crew[id].bunker && !s->hot && s->mode==HP_FUEL && fuel) {
        q->work=HOURS_PLAN_HEW;
        q->x=fuel->x;
        q->y=fuel->y;
        return HPO_PROGRESS;
    }
    if (idle) {
        q->work=HOURS_PLAN_POST;
        q->x=idle->x;
        q->y=idle->y;
        return HPO_PROGRESS;
    }
    if (!HRS.crew[id].bunker && !s->hot && s->mode!=HP_FUEL) return HPO_FUEL;
    /* Bypass the full gallery scan while every hand is productive. A later
     * exhaustion, breakdown, hire or staff change will wake the survey. */
    if (!s->hands) return working ? HPO_RUNNING : HPO_CREW;
    if (s->mode==HP_FUEL && working && HRS.crew[id].bunker>=HH_BUNKER_MAX)
        return HPO_RUNNING;
    return HPO_NONE;
}

void hours_plan_quote(uint8_t id,uint8_t mode,uint8_t budget,HoursPlanQuote *q) MINE_BANKED
{
    memset(q,0,sizeof *q);
    if (mode>=16u) return;
    uint8_t standing=mode&HP_STANDING;
    mode=HP_BASE(mode);
    if (id>=PITS || id!=R.active || !R.site[id].owned || !mode || mode>=HP_COUNT) return;
    if (standing && !budget) { q->result=HPO_EXHAUSTED; return; }
    if (mine_sim.debt || R.site[id].fault==STRIKE) { q->result=HPO_DEBT; return; }
    if (R.site[id].fault==FALLEN || R.site[id].fault==RUIN) { q->result=HPO_PLANT; return; }
    if (mine_sim.cash<hours_crew_pay(id)) { q->result=HPO_RESERVE; return; }
    Survey s={0};
    s.mode=mode;
    s.floor=world_shaft_bottom();
    s.survey=hours_level(HX_SURVEY)+hours_post_talent(id,HS_SECOND_SURVEY);
    s.drainage=hours_level(HX_DRAINAGE);
    s.limit=budget;
    s.blocked=HPO_EMPTY;
    q->result=surface_service(&s,q);
    if (q->result==HPO_PLANT) return;
    if (!q->work) s.hands=available_hand(id);
    if (standing && !q->work) {
        q->result=standing_service(id,&s,q);
        if (!q->work && q->result!=HPO_NONE) return;
    }
    if (!q->work) {
        if (!HRS.crew[id].bunker && !s.hot && mode!=HP_FUEL) {
            q->result=HPO_FUEL;
            return;
        }
        HoursCover cover;
        uint8_t chances[HZ_COUNT];
        hours_cover(id,0,&cover);
        hours_forecast(id,&cover,chances);
        uint8_t risk=chances[HZ_DARK]+chances[HZ_WILDS];
        if (risk>=24u && !s.protect) {
            if (mode==HP_SAFETY) survey_guard(&s,q);
            else { q->result=HPO_RISK; return; }
            if (!s.ready) { q->result=s.blocked==HPO_EMPTY ? HPO_RISK : s.blocked; return; }
        } else survey_faces(&s,q);
        if (!s.ready) { q->result=s.blocked; return; }
    } else {
        q->target_x=q->x;
        q->target_y=q->y;
    }
    if (q->total>budget) q->result=HPO_BUDGET;
    else if (q->cost && !campaign_enough((uint16_t)q->cost+HOURS_PLAN_HOUSE_FLOOR)) q->result=HPO_CASH;
}

/* Never detach a hand until the destination is a real, vacant post.
 * No stock, wages or equipment change when a transfer is refused. */
static uint8_t take_post(uint8_t id,uint8_t hand,uint8_t index)
{
    if (!hand || hours_staffed(id,index)) return 0;
    uint8_t value=R.act_value,cost=R.act_cost;
    if (hand>1u &&
        hours_crew_order(ACT_CREW,HOURS_CREW_ARG(id,HOURS_CREW_RELIEVE+hand-2u))!=OKAY)
        return 0;
    uint8_t result=hours_crew_order(ACT_CREW,HOURS_CREW_ARG(id,index));
    if (result!=OKAY && hand>1u)
        hours_crew_order(ACT_CREW,HOURS_CREW_ARG(id,hand-2u));
    R.act_value=value;
    R.act_cost=cost;
    return result==OKAY;
}

static uint8_t execute(uint8_t id,const HoursPlanQuote *q)
{
    if (q->work==HOURS_PLAN_HEW) {
        uint8_t value=R.act_value,cost=R.act_cost,good=R.act_good;
        uint8_t result=hours_fuel_order(HH_FUEL_ARG(id,HH_FUEL_HAND));
        R.act_value=value;
        R.act_cost=cost;
        R.act_good=good;
        return result==OKAY ? HPO_PROGRESS : HPO_FUEL;
    }
    uint8_t hand=available_hand(id);
    if (q->work==HOURS_PLAN_POST) {
        const SimMachine *post=sim_machine_at(q->x,q->y);
        if (!post || !take_post(id,hand,(uint8_t)(post-mine_sim.machines))) return HPO_CREW;
        campaign_credit(id);
        return HPO_PROGRESS;
    }
    uint8_t price=q->work==HOURS_PLAN_REPAIR ? sim_repair_cost(q->x,q->y) :
        sim_build_price(q->x,q->y,q->work);
    uint16_t old_cash=mine_sim.cash,old_spent=mine_sim.spent;
    /* Supply just this order's credit to the existing mine works, then post
     * the actual House debit once. The pit's till and spending meter remain
     * unchanged, even if the original balance was at the journal's limit. */
    mine_sim.cash=price;
    uint8_t reason=q->work==HOURS_PLAN_REPAIR ? sim_repair(q->x,q->y) :
        sim_build(q->x,q->y,q->work);
    mine_sim.cash=old_cash;
    mine_sim.spent=old_spent;
    if (reason!=P_OK) return stop_reason(reason);
    campaign_pay(q->cost);
    R.site[id].spent=campaign_total(R.site[id].spent,q->cost);
    const SimMachine *m=sim_machine_at(q->target_x,q->target_y);
    if (hand && m && m->hp && ((drill(m->kind) && m->connected) || defence(m->kind)) &&
        !hours_staffed(id,m-mine_sim.machines)) {
        take_post(id,hand,(uint8_t)(m-mine_sim.machines));
    }
    campaign_credit(id);
    campaign_record(EV_SUPPLY,id,q->cost);
    return HPO_PROGRESS;
}

static uint8_t advance(uint8_t id,uint8_t mode,HoursPlanData *p)
{
    HoursPlanQuote q;
    uint8_t standing=mode&HP_STANDING;
    if (standing && p->spent>=p->budget) {
        p->result=HPO_EXHAUSTED;
        return 0;
    }
    hours_plan_quote(id,mode,p->budget-p->spent,&q);
    if (q.result==HPO_PROGRESS) q.result=execute(id,&q);
    if (q.result==HPO_PROGRESS) {
        p->work=q.work;
        p->spent+=q.cost;
        /* Keep the actual last job together with its location while a
         * repeated survey waits. Old project records name the destination. */
        p->target_x=standing ? q.x : q.target_x;
        p->target_y=standing ? q.y : q.target_y;
        const SimMachine *m=sim_machine_at(q.target_x,q.target_y);
        if (standing && p->spent==p->budget) q.result=HPO_EXHAUSTED;
        else if (m && m->hp && (defence(m->kind) || (drill(m->kind) && m->connected))) {
            if (!standing) q.result=HPO_DONE;
            else if (q.work!=HOURS_PLAN_HEW && hours_staffed(id,m-mine_sim.machines))
                q.result=HPO_STAFFED;
        }
        p->result=q.result;
        /* A zero-price posting or hand-cut coal still changes a remote
         * claim. Local owner actions always have a real nonzero price. */
        return q.cost ? q.cost : 1u;
    }
    p->result=q.result;
    return 0;
}

void hours_plans(void) MINE_BANKED
{
    if (R.looking) return;
    hours_plan_recall();
    for (uint8_t id=0;id<PITS;++id) {
        HoursPlanData *p=&HRS.plan[id];
        if (!R.site[id].owned || !hours_plan_pending(id)) continue;
        const Officer *o=&R.officer[p->officer-1u];
        /* A death cancels authority immediately. Until its letter is
         * delivered, the visible sheet has only its last received result. */
        if (!o->hired || o->dead) continue;
        uint8_t active=R.active;
        if (id!=active) {
            campaign_archive();
            campaign_fetch(id);
        }
        uint8_t changed=advance(id,p->mode,p);
        if (id!=active) {
            if (changed) campaign_archive();
            campaign_fetch(active);
        }
    }
}

static uint8_t refusal(uint8_t result)
{
    switch (result) {
    case HPO_CASH: return SHORT_CASH;
    case HPO_DEBT: return OVERDRAWN;
    case HPO_LIMIT: case HPO_BUDGET: return FULL;
    case HPO_EMPTY: return NO_DRILL;
    case HPO_WATER: case HPO_TECH: return NEED_TECH;
    case HPO_RISK: return RISK;
    default: return NOT_READY;
    }
}

uint8_t hours_plan_order(uint8_t code,uint8_t arg) MINE_BANKED
{
    uint8_t mode=code==ACT_PLAN ? arg&15u : HP_THRIFT;
    uint8_t id=code==ACT_PLAN ? arg>>4 : arg;
    if (id>=PITS || HP_BASE(mode)>=HP_COUNT || mode==HP_STANDING ||
        R.looking || R.travelling) return BAD_SITE;
    if (!R.site[id].owned) return NEED_TITLES;
    HoursPlanData *p=&HRS.plan[id];
    if (code==ACT_LOCAL_BUILD) {
        if (R.where!=id || R.active!=id) return BAD_SITE;
        if (hours_plan_pending(id)) return ALREADY;
        HoursPlanData local={0};
        local.budget=hours_plan_cap(mode);
        uint8_t cost=advance(id,mode,&local);
        if (!cost) return refusal(local.result);
        *p=local;
        R.act_cost=cost;
        R.act_value=local.work;
        campaign_report(id,1);
        return OKAY;
    }
    if (code!=ACT_PLAN) return BAD_SITE;
    if (!mode) {
        if (!hours_plan_pending(id)) return ALREADY;
        p->mode=HP_NONE;
        p->result=HPO_REVOKED;
        return OKAY;
    }
    if (hours_plan_pending(id)) return ALREADY;
    uint8_t officer=R.site[id].officer;
    if (!officer || officer>STAFF || !R.officer[officer-1u].hired ||
        R.officer[officer-1u].dead==DEAD) return NO_OFFICER;
    memset(p,0,sizeof *p);
    p->mode=mode;
    p->officer=officer;
    p->budget=hours_plan_cap(mode);
    p->result=HPO_SIGNED;
    return OKAY;
}
