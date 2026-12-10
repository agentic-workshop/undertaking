#ifndef MINE_FSM_H
#define MINE_FSM_H

#include <stdint.h>

/* Machine, state and event identifiers are local to their declared domain. */
enum {
#define MINE_MACHINE(id, value, title, owner, initial) id = value,
#define MINE_STATE(machine, id, value, title, policy) id = value,
#define MINE_EVENT(machine, id, value) id = value,
#include "fsm.def"
#undef MINE_EVENT
#undef MINE_STATE
#undef MINE_MACHINE
    MINE_FSM_INVALID = 255
};

/* Callers evaluate each gameplay guard before emitting its event. The table
 * gates the event at the current state. An undefined edge preserves state. */
uint8_t mine_fsm_initial(uint8_t machine);
uint8_t mine_fsm_can(uint8_t machine, uint8_t current, uint8_t event);
uint8_t mine_fsm_next(uint8_t machine, uint8_t current, uint8_t event);

#ifdef MINE_FSM_TRACE
/* Host replay supplies this sink. A rejected event has a null transition ID. */
void mine_fsm_trace(uint8_t machine, uint8_t current, uint8_t event,
                    uint8_t result, const char *transition);
#endif

#endif
