/* Exercise the actual Hours controller against the generated catalogue. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include "trail.h"
#include "ui.h"

typedef struct {
    uint8_t id, leaf, leaves, choices, targets[TRAIL_ROWS];
} CodexAuditLeaf;

#include "codex_audit.h"

#define SIZE(a) (sizeof(a)/sizeof((a)[0]))
static const CodexAuditLeaf *first[255];
static uint8_t records;

static const CodexAuditLeaf *leaf(const CodexTrail *t)
{
    assert(t->id<records && t->leaf<first[t->id]->leaves);
    return first[t->id]+t->leaf;
}

static uint8_t press(CodexTrail *t,uint8_t key)
{
    const CodexAuditLeaf *from=leaf(t);
    return codex_trail_key(t,key,from->leaves,from->choices,from->targets,records);
}

static uint8_t tap(CodexTrail *t,uint8_t key)
{
    uint8_t down=press(t,key);
    if (down==TRAIL_REDRAW) codex_trail_arrive(t,leaf(t)->choices);
    uint8_t up=press(t,0);
    if (up==TRAIL_REDRAW) codex_trail_arrive(t,leaf(t)->choices);
    assert(!down || !up);
    return down ? down : up;
}

static void same(const CodexTrail *t,CodexStop p)
{
    assert(t->id==p.id && t->leaf==p.leaf && t->cursor==p.cursor);
}

static CodexStop stop(const CodexTrail *t)
{
    return (CodexStop){t->id,t->leaf,t->cursor};
}

static CodexStop visit(CodexTrail *t,uint8_t dest)
{
    do {
        const CodexAuditLeaf *p=leaf(t);
        if (t->cursor<p->choices && p->targets[t->cursor]==dest) {
            CodexStop old=stop(t);
            assert(tap(t,UI_A)==TRAIL_REDRAW);
            same(t,(CodexStop){dest,0,0});
            return old;
        }
    } while (tap(t,UI_DOWN)!=TRAIL_NONE);
    abort();
}

static unsigned audit(void)
{
    unsigned links=0;
    for (uint8_t id=0;id<records;++id) {
        CodexTrail t;
        codex_trail_open(&t);
        t.id=id;
        assert(!press(&t,0));
        assert(!tap(&t,UI_UP) && !tap(&t,UI_LEFT) && !tap(&t,UI_RIGHT));
        do {
            const CodexAuditLeaf *p=leaf(&t);
            if (p->choices) {
                CodexStop old=stop(&t);
                uint8_t target=p->targets[t.cursor];
                uint8_t action=tap(&t,UI_A);
                if (target==id && !old.leaf && !old.cursor) assert(action==TRAIL_NONE);
                else {
                    assert(action==TRAIL_REDRAW);
                    same(&t,(CodexStop){target,0,0});
                    assert(tap(&t,UI_B)==TRAIL_REDRAW);
                    same(&t,old);
                }
                ++links;
            } else assert(!tap(&t,UI_A));
        } while (tap(&t,UI_DOWN)!=TRAIL_NONE);
        assert(t.leaf+1u==leaf(&t)->leaves);
        while (tap(&t,UI_UP)!=TRAIL_NONE) {}
        same(&t,(CodexStop){id,0,0});
    }
    return links;
}

int main(int argc,char *argv[])
{
    assert(argc==5);
    for (unsigned i=0;i<SIZE(codex_audit);++i) {
        const CodexAuditLeaf *p=&codex_audit[i];
        if (!p->leaf) {
            assert(p->id==records);
            first[records++]=p;
        }
    }
    CodexTrail t;
    codex_trail_open(&t);
    assert(!tap(&t,UI_A)); /* Press which opened the book stays inert. */
    CodexStop route[4];
    for (unsigned i=0;i<4;++i) {
        int id=atoi(argv[1+i]);
        assert(id>0 && id<records);
        route[i]=visit(&t,(uint8_t)id);
    }
    const CodexAuditLeaf *p=leaf(&t);
    assert(p->leaves>=2u && p->choices);
    for (uint8_t i=1;i<p->choices;++i) assert(tap(&t,UI_DOWN)==TRAIL_CURSOR);
    assert(tap(&t,UI_RIGHT)==TRAIL_NONE);
    assert(tap(&t,UI_DOWN)==TRAIL_REDRAW && t.leaf==1u && !t.cursor);
    assert(tap(&t,UI_UP)==TRAIL_REDRAW && !t.leaf && t.cursor==p->choices-1u);
    for (unsigned i=4;i>0;--i) {
        assert(tap(&t,UI_B)==TRAIL_REDRAW);
        same(&t,route[i-1u]);
    }
    assert(tap(&t,UI_B)==TRAIL_BACK);
    unsigned links=audit();
    printf("{\"records\":%u,\"leaves\":%zu,\"verified_links\":%u,"
           "\"broken_lift_round_trip\":true,\"vertical_boundaries\":true}\n",
           records,SIZE(codex_audit),links);
    return 0;
}
