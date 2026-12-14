#ifndef UNDERTAKING_TRIAL_H
#define UNDERTAKING_TRIAL_H

/* Opt-in campaign only. A rule is selected at signing, or once on
 * bringing in an older deed. All five tests share the same model. */
enum TrialRules {
    T_MARKET=1, T_CHAPEL=2, T_ESTATE=4, T_SEAMS=8, T_STEWARD=16, T_ALL=31
};
#define TRIAL_ON(rule) (R.trial_rules & (rule))
enum TrialTerms { TERMS_BOOK, TERMS_NEW, TERMS_IMPORT, TERMS_REPLAY };

/* The high bit records that the owner has paid on the present visit.
 * The low bits count visits with at least one successful extension. */
enum { TRIAL_OFFERED=128, TRIAL_CHAPEL_MAX=3 };
#ifndef TRIAL_CHAPEL_CAP
#define TRIAL_CHAPEL_CAP 2
#endif
#ifndef TRIAL_UPKEEP_CAP
#define TRIAL_UPKEEP_CAP 2
#endif
enum TrialPermit {
    PERMIT_NONE=0, /* 1..STAFF bind a signed survey to that officer */
    PERMIT_DONE=7, PERMIT_REVIEW=8
};

uint16_t trial_sale_total(uint8_t ware,uint8_t shelf,uint8_t count) MINE_BANKED;
uint8_t trial_ward_price(void) MINE_BANKED;
uint8_t trial_next_ward_price(void) MINE_BANKED;
uint8_t trial_upkeep(uint8_t blocks,uint8_t rent,uint8_t batches) MINE_BANKED;
void trial_stewards(void) MINE_BANKED;
uint8_t trial_local_service(void) MINE_BANKED;
uint8_t trial_imported(void) MINE_BANKED;
void trial_set_pace(void) MINE_BANKED;

#endif
