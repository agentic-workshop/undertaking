#ifndef HOURS_SECURITY_H
#define HOURS_SECURITY_H

enum HoursGear { HG_PLAIN, HG_CRANE, HG_LAMPS, HG_LOCKS, HG_COUNT };

#define HOURS_FIT_ARG(site,choice) (((site)<<4)|(choice))
#define HOURS_FIT_SITE(arg) ((arg)>>4)
#define HOURS_FIT_CHOICE(arg) ((arg)&15u)

uint8_t hours_security_guard(uint8_t site,uint8_t hazard,uint8_t works) MINE_BANKED;
uint8_t hours_security_sane(void) MINE_BANKED;
uint8_t hours_gear_sane(void) MINE_BANKED;
int8_t hours_gear_exposure(uint8_t gear,uint8_t hazard) MINE_BANKED;
uint8_t hours_gear_output(uint8_t site) MINE_BANKED;
uint8_t hours_gear_rent(uint8_t site) MINE_BANKED;

uint8_t hours_secure_review(uint8_t code,uint8_t arg) MINE_BANKED;
void hours_secure_receipt(uint8_t code,uint8_t arg) MINE_BANKED;
void hours_fit_forecast(uint8_t site,uint8_t works,uint8_t gear) MINE_BANKED;
void hours_gear_page(uint8_t site) MINE_BANKED;
void hours_gear_review(uint8_t arg) MINE_BANKED;
void hours_gear_receipt(uint8_t arg) MINE_BANKED;

#endif
