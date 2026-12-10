#include <stdio.h>
#include <stdlib.h>

#include "fsm.h"

void mine_fsm_trace(uint8_t machine, uint8_t current, uint8_t event,
                    uint8_t result, const char *transition) {
    static FILE *stream;

    if (!stream) {
        const char *path = getenv("MINE_FSM_TRACE_PATH");
        if (!path || !(stream = fopen(path, "w"))) {
            fputs("Cannot open FSM trace file\n", stderr);
            exit(EXIT_FAILURE);
        }
    }
    if (fprintf(stream, "%u\t%u\t%u\t%u\t%s\n", (unsigned)machine, (unsigned)current,
                (unsigned)event, (unsigned)result, transition ? transition : "-") < 0) {
        fputs("Cannot write FSM trace record\n", stderr);
        exit(EXIT_FAILURE);
    }
}
