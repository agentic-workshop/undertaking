#ifndef HOURS_STATE_H
#define HOURS_STATE_H

/* Save v7. The six extra officer records precede the archived log.
 * Profile attributes which never change are derived from the deed. */
enum { HOURS_CANDIDATES=48, HOURS_CASES=24, HOURS_FACTIONS=8,
       HOURS_SCHOOLS=6, HOURS_LEVELS=5, HOURS_POSTS=4 };
enum HoursScience {
    HX_HAULAGE, HX_EXTRACTION, HX_ARMOUR, HX_GUNNERY,
    HX_SURVEY, HX_DRAINAGE, HX_BOILERS, HX_VENTILATION,
    HX_LOGISTICS, HX_METALLURGY, HX_CHEMISTRY, HX_BINDING,
    HX_ACCOUNTING, HX_BANKING, HX_BROKERAGE, HX_FRANCHISE,
    HX_RECRUITING, HX_MENTORING, HX_DISCIPLINE, HX_DIPLOMACY,
    HX_WATCH, HX_PATRONAGE, HX_ARCHIVES, HX_WARDING,
    HX_TOTAL
};
enum HoursOpposition { HZ_DARK, HZ_WILDS, HZ_POLITICS, HZ_CRIME, HZ_COUNT };
enum HoursSheet { SHEET_PERSON=0, SHEET_SITE=16, SHEET_WARD=32, SHEET_HOUSE=36, SHEET_OWNER=37, SHEET_CREW=40 };
enum HoursOffice { HO_WORKS, HO_PURSE, HO_VOICE, HO_LANTERN };
enum HoursFaction { HF_GLASS, HF_PHYSIC, HF_ENGINE, HF_SEAL, HF_UNION, HF_BANK, HF_CLUB, HF_CHAPEL };
enum HoursPlan { HP_NONE, HP_THRIFT, HP_YIELD, HP_SAFETY, HP_FUEL, HP_COUNT };

typedef struct {
    uint8_t identity, xp, rank, talent;
    uint8_t loyalty, corruption, training;
} HoursLeader;
typedef struct {
    uint8_t mode, officer, budget, spent, target_x, target_y, result, work;
} HoursPlanData;
typedef struct {
    uint8_t assigned[3], hands, bunker, price, rule, wages, usage;
} HoursCrew;
typedef struct {
    HoursLeader leader[12];
    uint8_t office[HOURS_POSTS], hired[6];
    uint8_t standing[HOURS_FACTIONS], audience[HOURS_FACTIONS];
    uint8_t cases[HOURS_CASES], case_flags[4], relic[3];
    HoursPlanData plan[3];
    HoursCrew crew[3];
    uint8_t security[9], threat[9];
    uint8_t science[HX_TOTAL];
    uint8_t quarter, pressure[7], ratified, article;
    uint8_t regional[8], duties, acclaim, last_code, last_arg;
    uint8_t kit[12], gear[9], spare[8];
} Hours;
typedef char HoursFits[sizeof(Hours)<=289u ? 1 : -1];

#endif
