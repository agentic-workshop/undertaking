/* This signature stakes the original shallow East face. Later tunnel
 * work can change the ordinary recovery offer, but cannot move this stake. */
enum { STEWARD_PRICE=23, STEWARD_HOUSE_FLOOR=12, STEWARD_WEST_TRIGGER=12 };

static uint8_t steward_post(uint8_t id,uint8_t officer)
{
    if (!officer || officer>STAFF || R.site[id].officer!=officer) return 0;
    const Officer *o=&R.officer[officer-1u];
    return o->hired && !o->dead && campaign_grade(id);
}

static void steward_recall(void)
{
    for (uint8_t id=0;id<PITS;++id) {
        uint8_t p=R.trial_permit[id];
        if (!p || p>STAFF || steward_post(id,p)) continue;
        /* No work is authorised after a loss. The House only learns
         * that the posting has ended when its letter arrives. */
        if (R.site[id].officer==p && R.officer[p-1u].dead==UNREPORTED) continue;
        R.trial_permit[id]=PERMIT_REVIEW;
    }
}

static uint8_t steward_service(const SimState *s,uint8_t fault)
{
    if (s->debt) return OVERDRAWN;
    if ((fault && fault!=DRY) || !s->lift.hp) return NOT_READY;
    if (s->cash<SHIFT_RESERVE) return NO_TRANSFER;
    uint8_t boiler=0;
    for (uint8_t i=0;i<s->machine_count;++i) {
        const SimMachine *m=&s->machines[i];
        if (m->kind==B_BOILER && m->hp) boiler=1;
        if (m->kind==B_CRANE && !m->hp) return NOT_READY;
    }
    return boiler ? OKAY : NOT_READY;
}

/* Check the signed face against the live gallery. Each placement still
 * goes through the mine works and the whole build rolls back on refusal. */
static uint8_t steward_survey(void)
{
    uint8_t x=SHAFT_X+1u,y=WORLD_FIRST_LEVEL_Y,d=WORLD_BACKUP_DRILL_X;
    if (!world_ore_remaining(d,y) || (world_pad_flags(d,y)&WORLD_PAD_STRUCTURE)) return NO_DRILL;
    if (!world_is_gallery_pad(x,y) && world_tunnel_reason(x,y)!=P_OK) return NO_DRILL;
    const SimMachine *west=sim_machine_at(WORLD_START_DRILL_X,y);
    if (!west || (west->kind!=B_DRILL && west->kind!=B_HEAVY_DRILL)) return NO_DRILL;
    return west->hp && west->connected ? OKAY : NOT_READY;
}

uint8_t trial_local_service(void) MINE_BANKED
{
    uint8_t result=steward_service(&mine_sim,R.site[R.active].fault);
    return result ? result : steward_survey();
}

static uint8_t warrant(uint8_t id)
{
    if (!TRIAL_ON(T_STEWARD)) return CLOSED;
    if (id>=PITS || id!=R.where || id!=R.active || R.looking || R.travelling) return BAD_SITE;
    const Holding *h=&R.site[id];
    if (!h->owned) return NEED_TITLES;
    uint8_t permit=R.trial_permit[id];
    if (permit==PERMIT_DONE) return ALREADY;
    if (permit && permit<=STAFF) {
        R.trial_permit[id]=PERMIT_NONE;
        return OKAY;
    }
    if (!steward_post(id,h->officer)) return NO_OFFICER;
    uint8_t result=steward_survey();
    if (result!=OKAY) return result;
    result=steward_service(&mine_sim,h->fault);
    if (result!=OKAY) return result;
    if (!campaign_enough(STEWARD_PRICE+STEWARD_HOUSE_FLOOR)) return SHORT_CASH;
    R.trial_permit[id]=h->officer;
    return OKAY;
}

/* Read the two cheap preconditions without unloading the owner's pit.
 * A dormant Claim is selected without mirroring the books into it. */
static uint8_t steward_due(uint8_t id)
{
    uint8_t fault=R.site[id].fault;
    if (id==R.active) {
        if (world_ore_remaining(WORLD_START_DRILL_X,WORLD_FIRST_LEVEL_Y)>STEWARD_WEST_TRIGGER) return 0;
        return steward_service(&mine_sim,fault)==OKAY;
    }
    uint8_t old=campaign_bank(PIT_BANK+id,0);
    const Claim *p=&PIT(id);
    uint8_t stock=p->terrain[WORLD_FIRST_LEVEL_Y+1u][WORLD_START_DRILL_X];
    uint8_t due=(stock<=STEWARD_WEST_TRIGGER || stock>=WORLD_CELL_FLOOR) && steward_service(&p->sim,fault)==OKAY;
    campaign_bank(old,0);
    return due;
}

void trial_stewards(void) MINE_BANKED
{
    if (!TRIAL_ON(T_STEWARD)) return;
    steward_recall();
    /* A warrant may lapse while the owner commands, but construction
     * runs between House shifts with both the field and its controls idle. */
    if (R.looking) return;
    for (uint8_t id=0;id<PITS;++id) {
        uint8_t p=R.trial_permit[id];
        if (!p || p>STAFF || !R.site[id].owned || !steward_post(id,p)) continue;
        if (!campaign_enough(STEWARD_PRICE+STEWARD_HOUSE_FLOOR) || !steward_due(id)) continue;
        uint8_t prior=R.active;
        load(id);
        uint8_t result=steward_survey();
        if (result==OKAY) result=gallery(id,1);
        if (result==OKAY) {
            if (prior!=id) campaign_archive();
            R.trial_permit[id]=PERMIT_DONE;
        } else if (result!=NOT_READY) R.trial_permit[id]=PERMIT_REVIEW;
        if (prior!=id) campaign_fetch(prior);
    }
}
