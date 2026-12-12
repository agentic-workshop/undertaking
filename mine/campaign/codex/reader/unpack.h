#ifndef UNDERTAKING_CODEX_UNPACK_H
#define UNDERTAKING_CODEX_UNPACK_H
#include "album.h"
#include "codex/reader/reader.h"

/* Each data bank reads its own strings. No ROM pointer outlives this call.
 * A row tag is the style in bits 7..5 and LCD row in bits 4..0.
 * All widths, counts and terminators are checked by the packer. */
static void unpack(const uint8_t *p)
{
    U.art=*p++;
    U.start=*p++;
    reading.plate=*p++;
    reading.list=*p++;
    U.choices=*p++;
    for (uint8_t i=0;i<U.choices;++i) {
        U.row[i]=*p++;
        U.param[i]=*p++;
        U.opcode[i]=*p++;
    }
    while (*p!=255u) {
        uint8_t tag=*p++;
        uint8_t y=tag&31u;
        U.style[y]=tag>>5;
        char *s=U.line[y];
        while ((*s++=(char)*p++)) {}
    }
}
#endif
