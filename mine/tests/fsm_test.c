#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "fsm.h"

#ifdef MINE_FSM_TRACE
static int print_trace;

void mine_fsm_trace(uint8_t machine, uint8_t current, uint8_t event,
                    uint8_t result, const char *transition) {
    assert((transition != NULL) == mine_fsm_can(machine, current, event));
    if (print_trace) {
        printf("%u\t%u\t%u\t%u\t%s\n", (unsigned)machine, (unsigned)current,
               (unsigned)event, (unsigned)result, transition ? transition : "-");
    }
}
#endif

static void test_construction(void) {
    const uint8_t pending = mine_fsm_initial(MINE_FSM_CONSTRUCTION);
    const uint8_t committed = mine_fsm_next(MINE_FSM_CONSTRUCTION, pending,
                                            MINE_CONSTRUCTION_COMMIT);
    const uint8_t refused = mine_fsm_next(MINE_FSM_CONSTRUCTION, pending,
                                          MINE_CONSTRUCTION_REFUSE);

    assert(pending == MINE_CONSTRUCTION_PENDING);
    assert(committed == MINE_CONSTRUCTION_ACCEPTED);
    assert(refused == MINE_CONSTRUCTION_REJECTED);
    assert(!mine_fsm_can(MINE_FSM_CONSTRUCTION, refused, MINE_CONSTRUCTION_COMMIT));
    assert(!mine_fsm_can(MINE_FSM_CONSTRUCTION, committed, MINE_CONSTRUCTION_REFUSE));
}

static void test_research_guards(void) {
    uint8_t tech = mine_fsm_initial(MINE_FSM_RESEARCH);

    assert(tech == MINE_TECH_NONE);
    assert(mine_fsm_next(MINE_FSM_RESEARCH, tech, MINE_RESEARCH_ARMOUR) == tech);
    assert(mine_fsm_next(MINE_FSM_RESEARCH, tech, MINE_RESEARCH_GUNNERY) == tech);
    tech = mine_fsm_next(MINE_FSM_RESEARCH, tech, MINE_RESEARCH_EXTRACTION);
    assert(tech == MINE_TECH_EXTRACTION);
    assert(mine_fsm_next(MINE_FSM_RESEARCH, tech, MINE_RESEARCH_EXTRACTION) == tech);
    assert(mine_fsm_next(MINE_FSM_RESEARCH, tech, MINE_RESEARCH_GUNNERY) ==
           MINE_TECH_EXTRACTION_GUNNERY);
}

static void test_session(void) {
    uint8_t session = mine_fsm_initial(MINE_FSM_MODE);

    assert(session == MINE_MODE_BOOT);
    assert(mine_fsm_next(MINE_FSM_MODE, session, MINE_MODE_PAUSE) == session);
    const uint8_t title = mine_fsm_next(MINE_FSM_MODE, session, MINE_MODE_SHOW_TITLE);
    assert(title == MINE_MODE_TITLE);
    assert(mine_fsm_next(MINE_FSM_MODE, title, MINE_MODE_PAUSE) == title);
    const uint8_t reader = mine_fsm_next(MINE_FSM_MODE, title, MINE_MODE_OPEN_CODEX);
    assert(reader == MINE_MODE_TITLE_CODEX);
    assert(mine_fsm_next(MINE_FSM_MODE, reader, MINE_MODE_START) == reader);
    assert(mine_fsm_next(MINE_FSM_MODE, reader, MINE_MODE_BACK_CODEX) == title);
    assert(mine_fsm_next(MINE_FSM_MODE, title, MINE_MODE_START) == MINE_MODE_ACTIVE);
    session = mine_fsm_next(MINE_FSM_MODE, session, MINE_MODE_START);
    assert(session == MINE_MODE_ACTIVE);
    session = mine_fsm_next(MINE_FSM_MODE, session, MINE_MODE_PAUSE);
    assert(session == MINE_MODE_PAUSED);
    assert(mine_fsm_next(MINE_FSM_MODE, session, MINE_MODE_RESTART) == session);
    assert(mine_fsm_next(MINE_FSM_MODE, session, MINE_MODE_RESUME) == MINE_MODE_ACTIVE);
    session = mine_fsm_next(MINE_FSM_MODE, session, MINE_MODE_OPEN_CODEX);
    assert(session == MINE_MODE_CODEX);
    assert(mine_fsm_next(MINE_FSM_MODE, session, MINE_MODE_EDIT_SEED) == session);
    assert(mine_fsm_next(MINE_FSM_MODE, session, MINE_MODE_BACK_CODEX) == MINE_MODE_PAUSED);
    assert(mine_fsm_next(MINE_FSM_MODE, session, MINE_MODE_RESUME) == MINE_MODE_ACTIVE);
}

static void test_transition_domain(void) {
    static const uint8_t machines[] = {
#define MINE_MACHINE(id, value, title, owner, initial) id,
#include "fsm.def"
#undef MINE_MACHINE
        MINE_FSM_INVALID
    };
    static const uint8_t events[] = {
#define MINE_EVENT(machine, id, value) id,
#include "fsm.def"
#undef MINE_EVENT
    };
    const uint8_t first_out_of_range_state = 16u;
    uint8_t last_event = 0;
    uint8_t index, state, event, machine;

    for (size_t i = 0; i < sizeof(events) / sizeof(events[0]); ++i) {
        if (events[i] > last_event) last_event = events[i];
    }
    assert(last_event < MINE_FSM_INVALID);
    for (index = 0; index < sizeof(machines) / sizeof(machines[0]); ++index) {
        machine = machines[index];
        for (state = 0; state <= first_out_of_range_state; ++state) {
            for (event = 0; event <= last_event; ++event) {
                (void)mine_fsm_next(machine, state, event);
            }
            assert(mine_fsm_next(machine, state, MINE_FSM_INVALID) == state);
        }
        assert(mine_fsm_next(machine, MINE_FSM_INVALID, 0) == MINE_FSM_INVALID);
    }
    assert(mine_fsm_initial(MINE_FSM_INVALID) == MINE_FSM_INVALID);
}

int main(int argc, char **argv) {
#ifdef MINE_FSM_TRACE
    print_trace = argc == 2 && strcmp(argv[1], "--trace") == 0;
#else
    (void)argc;
    (void)argv;
#endif
    /* Expand initial states from the same declarations the cartridge compiles. */
#define MINE_MACHINE(id, value, title, owner, initial) assert(mine_fsm_initial(id) == initial);
#include "fsm.def"
#undef MINE_MACHINE
    test_construction();
    test_research_guards();
    test_session();
    test_transition_domain();
    fputs("FSM host fixture passed\n", stderr);
    return 0;
}
