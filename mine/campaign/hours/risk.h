#ifndef HOURS_RISK_H
#define HOURS_RISK_H

#include "campaign.h"

enum { HOURS_CHANCES=64, HOURS_QUIET=255 };
enum { RISK_NONE, RISK_RARE, RISK_OCCASIONAL, RISK_FREQUENT, RISK_CONSTANT };

typedef struct {
    uint8_t steward, patrol, works, gear, grade, relay, lantern, filed, article;
} HoursCover;

void hours_cover(uint8_t site,uint8_t filed,HoursCover *cover) MINE_BANKED;
void hours_forecast(uint8_t site,const HoursCover *cover,uint8_t chances[HZ_COUNT]) MINE_BANKED;
void hours_article_forecast(uint8_t site,uint8_t article,uint8_t chances[HZ_COUNT]) MINE_BANKED;
uint8_t hours_pressure(uint8_t site,uint8_t hazard) MINE_BANKED;
uint8_t hours_risk_with(uint8_t site,uint8_t hazard,uint8_t works,uint8_t gear) MINE_BANKED;
uint8_t hours_risk_band(uint8_t chances) MINE_BANKED;
void hours_risk_text(uint8_t chances,char *out) MINE_BANKED;
uint8_t hours_hazard(uint8_t site,uint8_t known) MINE_BANKED;
void hours_hazard_name(uint8_t site,uint8_t known,char *out) MINE_BANKED;
uint8_t hours_risk_fault(uint8_t site) MINE_BANKED;
void hours_clear_risk(uint8_t site) MINE_BANKED;
void hours_mail_risk(uint8_t site) MINE_BANKED;
void hours_deliver_risk(uint8_t site) MINE_BANKED;
void hours_risk_dispatch(uint8_t site,uint8_t event,uint8_t fee) MINE_BANKED;
void hours_risk_post_review(uint8_t site,uint8_t steward) MINE_BANKED;
void hours_guard_review(uint8_t site) MINE_BANKED;
void hours_upgrade_review(uint8_t site) MINE_BANKED;

#endif
