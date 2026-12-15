#ifndef MINE_HOURS
#define JOURNAL_VERSION TRIAL_VERSION
#define V5_BYTES offsetof(Realm,trial_rules)
typedef char TrialPrefix[V5_BYTES==1008u && LEGACY_BYTES==912u && sizeof(Realm)==1013u ? 1 : -1];

static uint8_t imported;

uint8_t trial_imported(void) MINE_BANKED { return imported; }
#else
uint8_t trial_imported(void) MINE_BANKED { return 0; }
#endif

static uint8_t trial_sane(void)
{
    uint8_t visits=R.trial_chapel & ~TRIAL_OFFERED;
    if (R.trial_rules>T_ALL || visits>TRIAL_CHAPEL_MAX) return 0;
    if ((R.trial_chapel & TRIAL_OFFERED) && (!visits || R.where!=CHAPEL)) return 0;
    if (R.trial_chapel && !TRIAL_ON(T_CHAPEL)) return 0;
    for (uint8_t i=0;i<PITS;++i) {
        uint8_t permit=R.trial_permit[i];
        if (permit>PERMIT_REVIEW || (permit && (!TRIAL_ON(T_STEWARD) || !R.site[i].owned))) return 0;
    }
    return 1;
}
