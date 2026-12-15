#ifndef HOURS_CONDITION_H
#define HOURS_CONDITION_H
#include "type.h"
#include "workers.h"

/* Only look under a rig while present. The strings belong in the same
 * ROM bank as the sheet that prints them. */
LOCAL const char *rig_caption(uint8_t condition)
{
    static const char *const names[]={
        "No drill","Seam dry","Rig wrecked","Route cut","No hand",
        "Coal only","Boiler cold","Bunker full"
    };
    return condition<HP_NO_RIG ? faults[condition] : names[condition-HP_NO_RIG];
}
#endif
