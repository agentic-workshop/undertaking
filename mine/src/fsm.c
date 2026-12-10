#include "fsm.h"

typedef struct {
    uint8_t machine;
    uint8_t from;
    uint8_t event;
    uint8_t to;
#ifdef MINE_FSM_TRACE
    const char *id;
#endif
} MineEdge;

#ifdef MINE_FSM_TRACE
#define EDGE_ID(id) , #id
#else
#define EDGE_ID(id)
#endif

static const MineEdge edges[] = {
#define MINE_EDGE(machine, id, source, event, target, guard, outcome) \
    {machine, source, event, target EDGE_ID(id)},
#define MINE_ANY_EDGE(machine, id, event, target, guard, outcome) \
    {machine, MINE_FSM_INVALID, event, target EDGE_ID(id)},
#include "fsm.def"
#undef MINE_ANY_EDGE
#undef MINE_EDGE
};
#undef EDGE_ID
typedef char MineEdgeCountFitsInByte[(sizeof(edges) / sizeof(edges[0]) <= 255u) ? 1 : -1];

static const uint16_t valid_states[] = {
#define MINE_MACHINE(id, value, title, owner, initial) (uint16_t)(0
#define MINE_STATE(machine, id, value, title, policy) | (1u << value)
#define MINE_MACHINE_END() ),
#include "fsm.def"
#undef MINE_MACHINE_END
#undef MINE_STATE
#undef MINE_MACHINE
};

static const uint8_t initial_states[] = {
#define MINE_MACHINE(id, value, title, owner, initial) initial,
#include "fsm.def"
#undef MINE_MACHINE
};

static const MineEdge *find_edge(uint8_t machine, uint8_t from, uint8_t event) {
    uint8_t first = 0;
    uint8_t end = sizeof(edges) / sizeof(edges[0]);
    const MineEdge *edge;

    if (machine >= sizeof(valid_states) / sizeof(valid_states[0]) || from >= 16u) {
        return 0;
    }
    if (!(valid_states[machine] & (1u << from))) return 0;

    /* Find the first row for this machine, then scan its small event table. */
    while (first < end) {
        const uint8_t middle = first + (end - first) / 2u;
        if (edges[middle].machine < machine) first = middle + 1u;
        else end = middle;
    }
    for (; first < sizeof(edges) / sizeof(edges[0]); ++first) {
        edge = &edges[first];
        if (edge->machine != machine) break;
        if (edge->event == event && (edge->from == from || edge->from == MINE_FSM_INVALID)) {
            return edge;
        }
    }
    return 0;
}

uint8_t mine_fsm_initial(uint8_t machine) {
    if (machine >= sizeof(initial_states) / sizeof(initial_states[0])) return MINE_FSM_INVALID;
    return initial_states[machine];
}

uint8_t mine_fsm_can(uint8_t machine, uint8_t current, uint8_t event) {
    return find_edge(machine, current, event) != 0;
}

uint8_t mine_fsm_next(uint8_t machine, uint8_t current, uint8_t event) {
    const MineEdge *edge = find_edge(machine, current, event);
    const uint8_t result = edge ? edge->to : current;

#ifdef MINE_FSM_TRACE
    mine_fsm_trace(machine, current, event, result, edge ? edge->id : 0);
#endif
    return result;
}
