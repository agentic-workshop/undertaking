#ifndef HOURS_STANDING_H
#define HOURS_STANDING_H

/* Temporary statement for a single shift order. The caller owns the
 * WARDS bytes for the duration of campaign_act. No journal fields. */
extern uint8_t *hours_note_returns;
enum { HOURS_CASH_CAPPED=128u };

enum HoursCause {
    HF_CAUSE_NONE, HF_CAUSE_AUDIENCE, HF_CAUSE_AMENDS, HF_CAUSE_RIVAL,
    HF_CAUSE_LEASE, HF_CAUSE_WORKS, HF_CAUSE_GUARD, HF_CAUSE_FREIGHT,
    HF_CAUSE_NOTE, HF_CAUSE_THEFT, HF_CAUSE_AUDIT, HF_CAUSE_INTRIGUE,
    HF_CAUSE_TESTIMONY, HF_CAUSE_BARGAIN, HF_CAUSE_OFFERING, HF_CAUSE_PETITION
};

enum {
    HF_HOSTILE_BELOW=35, HF_ALLIED_AT=65,
    HF_WAIT_MASK=3, HF_ONCE_HOSTILE=4, HF_ONCE_ALLIED=8,
    HF_CAUSE_SHIFT=4, HF_CAUSE_MASK=240
};

typedef struct {
    uint8_t result, cash, good, wait, amends;
    uint8_t after, rival, rival_after, leverage;
} HoursFavour;

uint8_t hours_rival(uint8_t faction) MINE_BANKED;
uint8_t hours_relation_after(uint8_t faction,int8_t delta) MINE_BANKED;
void hours_snapshot_standing(void) MINE_BANKED;
uint8_t hours_alliance_before(uint8_t faction) MINE_BANKED;
int8_t hours_family_guard(uint8_t ward) MINE_BANKED;
void hours_repute_for(uint8_t faction,int8_t delta,uint8_t reason) MINE_BANKED;
void hours_favour_quote(uint8_t faction,HoursFavour *quote) MINE_BANKED;
void hours_audience_bell(void) MINE_BANKED;
uint8_t hours_ward_guard(uint8_t ward) MINE_BANKED;
uint8_t hours_canvass_quote(uint8_t base,uint8_t ward) MINE_BANKED;
uint8_t hours_bank_surety(uint8_t base) MINE_BANKED;
uint8_t hours_commission_quote(void) MINE_BANKED;
uint8_t hours_commission_stamp(void) MINE_BANKED;
uint8_t hours_favour_review(uint8_t code,uint8_t faction) MINE_BANKED;
void hours_favour_receipt(uint8_t faction) MINE_BANKED;

#endif
