#include "trail.h"
#include "ui.h"

enum { PAIR=UI_A|UI_B, LOCKED=255, GRACE=2, FIRST=16, AGAIN=6 };
typedef char CodexTrailFits[sizeof(CodexTrail)<=56 ? 1 : -1];

static void reset(CodexTrail *t)
{
    t->id=TRAIL_CONTENTS;
    t->leaf=0;
    t->cursor=0;
    t->depth=0;
    t->top=0;
    t->wait=0;
    t->held=LOCKED;
}

void codex_trail_open(CodexTrail *t) MINE_BANKED
{
    reset(t);
}

/* The entry press and a zoom chord stay inert through a partial release.
 * A lone face button fires on release or after two further samples. Once
 * fired it cannot repeat, even if the next leaf takes several frames. */
static uint8_t sample(CodexTrail *t,uint8_t pad)
{
    uint8_t last=t->held,face=pad&PAIR;
    if (last==LOCKED || face==PAIR) {
        t->held=pad ? LOCKED : 0;
        t->wait=0;
        return 0;
    }
    if (pad&(UI_START|UI_SELECT)) {
        uint8_t key=pad&UI_START ? UI_START : UI_SELECT;
        t->held=face ? LOCKED : key;
        t->wait=0;
        return last==key ? 0 : key;
    }
    if (face) {
        if (face!=last) {
            t->held=face;
            t->wait=GRACE;
        } else if (t->wait && !--t->wait) return face;
        return 0;
    }
    if ((last&PAIR) && t->wait) {
        t->held=0;
        t->wait=0;
        return last;
    }
    /* A diagonal must not turn a leaf and move its cursor in one poll. */
    if (!pad || (pad&(pad-1u))) {
        t->held=0;
        t->wait=0;
        return 0;
    }
    if (last!=pad) {
        t->held=pad;
        t->wait=FIRST;
        return pad;
    }
    if (--t->wait) return 0;
    t->wait=AGAIN;
    return pad;
}

/* Slot zero is the original Contents position. Slots 1..15 form a
 * circular suffix. Even a full trail takes one three-byte write. */
static uint8_t follow(CodexTrail *t,uint8_t id)
{
    if (id==t->id && !t->leaf && !t->cursor) return TRAIL_NONE;
    if (!t->depth) t->top=0;
    else if (++t->top==TRAIL_LIMIT) t->top=1;
    if (t->depth<TRAIL_LIMIT) ++t->depth;
    CodexStop *p=t->path+t->top;
    p->id=t->id;
    p->leaf=t->leaf;
    p->cursor=t->cursor;
    t->id=id;
    t->leaf=0;
    t->cursor=0;
    return TRAIL_REDRAW;
}

static uint8_t retrace(CodexTrail *t,uint8_t count)
{
    if (!t->depth) return TRAIL_BACK;
    const CodexStop *p=t->path+t->top;
    if (p->id>=count || p->cursor>=TRAIL_ROWS) {
        reset(t);
        return TRAIL_REDRAW;
    }
    t->id=p->id;
    t->leaf=p->leaf;
    t->cursor=p->cursor;
    if (--t->depth<=1) t->top=0;
    else if (!--t->top) t->top=TRAIL_LIMIT-1u;
    return TRAIL_REDRAW;
}

uint8_t codex_trail_key(CodexTrail *t,uint8_t pad,uint8_t leaves,
    uint8_t choices,const uint8_t *targets,uint8_t count) MINE_BANKED
{
    uint8_t key=sample(t,pad);
    if (key==UI_START) return TRAIL_EXIT;
    if (t->depth>TRAIL_LIMIT || t->top>=TRAIL_LIMIT || ((t->depth>1)!=(t->top!=0)) ||
        (t->id && t->id>=count)) {
        reset(t);
        return TRAIL_REDRAW;
    }
    if (key==UI_B) return retrace(t,count);
    if (key==UI_SELECT) return follow(t,TRAIL_CONTENTS);
    if (!count || !leaves) return TRAIL_NONE;
    if (t->leaf>=leaves) {
        t->leaf=0;
        t->cursor=0;
        return TRAIL_REDRAW;
    }
#ifdef MINE_HOURS
    if (choices>TRAIL_ROWS || (choices && !targets)) return TRAIL_NONE;
    if (key==UI_UP || key==UI_DOWN) {
        if (key==UI_UP && t->cursor) {
            --t->cursor;
            return TRAIL_CURSOR;
        }
        if (key==UI_DOWN && t->cursor+1u<choices) {
            ++t->cursor;
            return TRAIL_CURSOR;
        }
        if (key==UI_UP && t->leaf) {
            --t->leaf;
            t->cursor=TRAIL_ROWS-1u; /* Clamp to the last choice after loading. */
            return TRAIL_REDRAW;
        }
        if (key==UI_DOWN && t->leaf+1u<leaves) {
            ++t->leaf;
            t->cursor=0;
            return TRAIL_REDRAW;
        }
        return TRAIL_NONE;
    }
#else
    if (key==UI_LEFT || key==UI_RIGHT) {
        if (leaves==1) return TRAIL_NONE;
        if (key==UI_LEFT) t->leaf=t->leaf ? t->leaf-1u : leaves-1u;
        else t->leaf=t->leaf+1u<leaves ? t->leaf+1u : 0;
        t->cursor=0;
        return TRAIL_REDRAW;
    }
#endif
    if (!choices || choices>TRAIL_ROWS || !targets) return TRAIL_NONE;
    if (t->cursor>=choices) {
        t->cursor=0;
        return TRAIL_CURSOR;
    }
    if (key==UI_A) {
        uint8_t id=targets[t->cursor];
        return id<count ? follow(t,id) : TRAIL_NONE;
    }
#ifdef MINE_HOURS
    return TRAIL_NONE;
#else
    if (choices<=1) return TRAIL_NONE;
    if (key==UI_UP) t->cursor=t->cursor ? t->cursor-1u : choices-1u;
    else if (key==UI_DOWN) t->cursor=t->cursor+1u<choices ? t->cursor+1u : 0;
    else return TRAIL_NONE;
    return TRAIL_CURSOR;
#endif
}
