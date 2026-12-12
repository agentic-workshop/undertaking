/* Exercise the cartridge controller itself. The host catalogue contributes
 * only the ID vector for each leaf, never an alternative controller. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "trail.h"
#include "ui.h"

#define SIZE(a) (sizeof(a)/sizeof((a)[0]))
typedef struct {
    uint8_t id,leaf,leaves,choices,targets[TRAIL_ROWS];
} CodexAuditLeaf;

#ifdef CODEX_AUDIT
#include "codex_audit.h"
#endif

/* Contents, Freight, Ore route, Stalled loads, Lift, empty index range. */
static const CodexAuditLeaf fixture[]={
    {0,0,2,3,{1,2,5}}, {0,1,2,2,{4,1}},
    {1,0,1,1,{2}},
    {2,0,2,2,{4,3}}, {2,1,2,3,{4,3,1}},
    {3,0,1,2,{4,2}},
    {4,0,1,1,{2}},
    {5,0,1,0,{0}}
};

static uint8_t poll(CodexTrail *t,const CodexAuditLeaf *p,uint8_t count,uint8_t pad)
{
    return codex_trail_key(t,pad,p->leaves,p->choices,p->targets,count);
}

static void begin(CodexTrail *t)
{
    memset(t,0xa5,sizeof *t);
    codex_trail_open(t);
    assert(poll(t,fixture,6,0)==TRAIL_NONE);
    assert(!t->id && !t->cursor && !t->leaf && !t->depth);
}

/* A brief press and release may dispatch on either edge, never both. */
static uint8_t tap(CodexTrail *t,const CodexAuditLeaf *p,uint8_t count,uint8_t key)
{
    uint8_t action=poll(t,p,count,key);
    if (action) {
        assert(codex_trail_key(t,0,0,0,NULL,count)==TRAIL_NONE);
        return action;
    }
    return poll(t,p,count,0);
}

static void route(void)
{
    static const struct {
        uint8_t key,action,id,leaf,cursor,depth;
    } step[]={
        {UI_LEFT,TRAIL_REDRAW,0,1,0,0},
        {UI_UP,TRAIL_CURSOR,0,1,1,0},
        {UI_A,TRAIL_REDRAW,1,0,0,1},
        {UI_UP,TRAIL_NONE,1,0,0,1},
        {UI_RIGHT,TRAIL_NONE,1,0,0,1},
        {UI_A,TRAIL_REDRAW,2,0,0,2},
        {UI_RIGHT,TRAIL_REDRAW,2,1,0,2},
        {UI_DOWN,TRAIL_CURSOR,2,1,1,2},
        {UI_A,TRAIL_REDRAW,3,0,0,3},
        {UI_A,TRAIL_REDRAW,4,0,0,4},
        {UI_SELECT,TRAIL_REDRAW,0,0,0,5},
        {UI_SELECT,TRAIL_NONE,0,0,0,5},
        {UI_B,TRAIL_REDRAW,4,0,0,4},
        {UI_B,TRAIL_REDRAW,3,0,0,3},
        {UI_B,TRAIL_REDRAW,2,1,1,2},
        {UI_B,TRAIL_REDRAW,1,0,0,1},
        {UI_B,TRAIL_REDRAW,0,1,1,0},
        {UI_B,TRAIL_BACK,0,1,1,0}
    };
    CodexTrail t;
    begin(&t);
    printf("\"route_fields\":[\"key\",\"result\",\"id\",\"leaf\",\"cursor\",\"depth\"],\"route\":[");
    for (size_t n=0;n<SIZE(step);++n) {
        size_t i=0;
        while (i<SIZE(fixture) && (fixture[i].id!=t.id || fixture[i].leaf!=t.leaf)) ++i;
        assert(i<SIZE(fixture));
        uint8_t result=tap(&t,fixture+i,6,step[n].key);
        assert(result==step[n].action && t.id==step[n].id && t.leaf==step[n].leaf);
        assert(t.cursor==step[n].cursor && t.depth==step[n].depth);
        printf("%s[%u,%u,%u,%u,%u,%u]",n?",":"",step[n].key,result,t.id,t.leaf,t.cursor,t.depth);
    }
    printf("],\n");
}

static void pad_cases(void)
{
    CodexTrail t;
    static const uint8_t entry[]={UI_A,UI_B,UI_START,UI_SELECT,UI_A|UI_B,UI_DOWN};
    for (size_t k=0;k<SIZE(entry);++k) {
        codex_trail_open(&t);
        for (unsigned i=0;i<32;++i) assert(!poll(&t,fixture,6,entry[k]));
        assert(!poll(&t,fixture,6,0));
        assert(!t.id && !t.leaf && !t.cursor && !t.depth);
    }
    begin(&t);
    for (unsigned first=0;first<2;++first)
    for (unsigned last=0;last<2;++last)
    for (unsigned gap=0;gap<=2;++gap) {
        for (unsigned i=0;i<gap;++i) assert(!poll(&t,fixture,6,first?UI_A:UI_B));
        for (unsigned i=0;i<8;++i) assert(!poll(&t,fixture,6,UI_A|UI_B));
        for (unsigned i=0;i<8;++i) assert(!poll(&t,fixture,6,last?UI_A:UI_B));
        assert(!poll(&t,fixture,6,0));
        assert(!t.id && !t.depth && !t.leaf && !t.cursor);
    }
    for (unsigned n=0;n<64;++n) {
        uint8_t result=poll(&t,fixture,6,UI_A);
        assert(result==(n==2 ? TRAIL_REDRAW : TRAIL_NONE));
    }
    assert(t.id==1 && t.depth==1);
    /* A released while a new page was uploading, B already held. */
    for (unsigned n=0;n<64;++n)
        assert(poll(&t,fixture+2,6,UI_B)==(n==2 ? TRAIL_REDRAW : TRAIL_NONE));
    assert(!poll(&t,fixture,6,0) && !t.id && !t.depth);
    assert(tap(&t,fixture,6,UI_A)==TRAIL_REDRAW);
    assert(poll(&t,fixture+2,6,UI_SELECT|UI_A)==TRAIL_REDRAW);
    for (unsigned i=0;i<32;++i) assert(!poll(&t,fixture,6,UI_A));
    assert(!poll(&t,fixture,6,0) && !t.id && t.depth==2);
    begin(&t);
    assert(!tap(&t,fixture,6,UI_UP|UI_DOWN));
    assert(!tap(&t,fixture,6,UI_LEFT|UI_DOWN));
    printf("\"direction_repeat_polls\":[");
    for (unsigned n=0;n<48;++n) {
        uint8_t result=poll(&t,fixture,6,UI_DOWN);
        assert(result==((!n || (n>=16 && (n-16)%6==0)) ? TRAIL_CURSOR : TRAIL_NONE));
        if (result) printf("%s%u",n?",":"",n);
    }
    assert(poll(&t,fixture,6,UI_UP)==TRAIL_CURSOR);
    assert(!poll(&t,fixture,6,0));
    printf("],\"held_entries\":%zu,\"chords\":12,\n",SIZE(entry));
}

static void boundaries(void)
{
    CodexTrail t;
    begin(&t);
    CodexAuditLeaf list={0,0,12,TRAIL_ROWS,{0}};
    list.targets[11]=254;
    assert(tap(&t,&list,255,UI_LEFT)==TRAIL_REDRAW && t.leaf==11);
    assert(tap(&t,&list,255,UI_UP)==TRAIL_CURSOR && t.cursor==11);
    assert(tap(&t,&list,255,UI_A)==TRAIL_REDRAW && t.id==254);
    assert(tap(&t,&list,255,UI_B)==TRAIL_REDRAW && t.leaf==11 && t.cursor==11);
    assert(tap(&t,&list,255,UI_RIGHT)==TRAIL_REDRAW && !t.leaf && !t.cursor);
    assert(!tap(&t,&list,255,UI_A) && !t.depth); /* exact self-link */
    for (unsigned bad=6;bad<=255;++bad) {
        list.targets[0]=bad;
        assert(!tap(&t,&list,6,UI_A) && !t.depth && !t.id);
    }
    assert(!codex_trail_key(&t,UI_A,1,12,NULL,6));
    assert(!codex_trail_key(&t,0,1,12,NULL,6));
    assert(!codex_trail_key(&t,UI_A,0,0,NULL,0));
    assert(!codex_trail_key(&t,0,0,0,NULL,0));
    list.choices=13;
    assert(!tap(&t,&list,6,UI_A) && !t.depth);
    list.choices=0;
    assert(!tap(&t,&list,6,UI_A) && !tap(&t,&list,6,UI_UP));
    assert(tap(&t,&list,6,UI_RIGHT)==TRAIL_REDRAW);
    assert(tap(&t,&list,6,UI_START)==TRAIL_EXIT);
    begin(&t);
    assert(tap(&t,fixture,6,UI_A)==TRAIL_REDRAW);
    t.path[0].id=255;
    assert(tap(&t,fixture,6,UI_B)==TRAIL_REDRAW && !t.id && !t.depth);
    assert(!poll(&t,fixture,6,0));
    assert(tap(&t,fixture,6,UI_B)==TRAIL_BACK);
    printf("\"invalid_ids\":250,\"long_list\":{\"leaves\":12,\"rows\":12},\n");
}

static void deep(void)
{
    CodexTrail t;
    CodexStop expected[TRAIL_LIMIT];
    unsigned depth=0;
    CodexAuditLeaf page={0,0,3,3,{1,1,1}};
    begin(&t);
    /* Use a shifting array as an independent oracle for the product's
     * circular history. Repeatedly back up and branch after wrapping. */
    for (unsigned i=0;i<65536;++i) {
        if (!(i%3)) assert(tap(&t,&page,4,UI_LEFT)==TRAIL_REDRAW);
        if (!(i%5)) assert(tap(&t,&page,4,UI_UP)==TRAIL_CURSOR);
        if (depth==TRAIL_LIMIT) {
            memmove(expected+1,expected+2,(TRAIL_LIMIT-2)*sizeof *expected);
            --depth;
        }
        expected[depth++]=(CodexStop){t.id,t.leaf,t.cursor};
        uint8_t dest=t.id%3u+1u;
        page.targets[t.cursor]=dest;
        assert(tap(&t,&page,4,UI_A)==TRAIL_REDRAW && t.id==dest && t.depth==depth);
        assert(!t.leaf && !t.cursor);
        if (i%37u==36u) for (unsigned j=0;j<4;++j) {
            const CodexStop *want=expected+--depth;
            assert(tap(&t,&page,4,UI_B)==TRAIL_REDRAW && t.depth==depth);
            assert(t.id==want->id && t.leaf==want->leaf && t.cursor==want->cursor);
        }
    }
    assert(depth==TRAIL_LIMIT);
    CodexTrail fork=t;
    assert(tap(&fork,&page,4,UI_START)==TRAIL_EXIT);
    assert(tap(&fork,&page,4,UI_SELECT)==TRAIL_REDRAW && !fork.id);
    assert(tap(&fork,&page,4,UI_B)==TRAIL_REDRAW && fork.id==t.id);
    printf("\"cycle_links\":65536,\"last_reverse\":[");
    while (depth) {
        const CodexStop *want=expected+--depth;
        assert(tap(&t,&page,4,UI_B)==TRAIL_REDRAW && t.depth==depth);
        assert(t.id==want->id && t.leaf==want->leaf && t.cursor==want->cursor);
        printf("[%u,%u,%u]%s",t.id,t.leaf,t.cursor,depth?",":"");
    }
    assert(!t.id && t.leaf==2 && t.cursor==2);
    assert(tap(&t,&page,4,UI_B)==TRAIL_BACK);
    printf("],\n");
}

/* Breadth-first search starts from a cold Contents press. Every state in
 * reached[] was attained using buttons on the actual ID vectors. */
static void audit(const char *name,const CodexAuditLeaf *all,size_t n)
{
    CodexTrail reached[255];
    size_t base[255],head=0,tail=1;
    uint8_t seen[255]={1},queue[255]={0};
    unsigned count=0,edges=0,empty=0;
    for (size_t i=0;i<n;) {
        unsigned leaves=all[i].leaves;
        assert(count<255 && leaves && i+leaves<=n);
        base[count]=i;
        for (unsigned j=0;j<leaves;++j) {
            const CodexAuditLeaf *p=all+i+j;
            assert(p->id==count && p->leaf==j && p->leaves==leaves);
            assert(p->choices<=TRAIL_ROWS);
        }
        ++count;
        i+=leaves;
    }
    assert(count);
    begin(reached);
    while (head<tail) {
        uint8_t id=queue[head++];
        CodexTrail t=reached[id];
        const CodexAuditLeaf *first=all+base[id];
        uint8_t turn=first->leaves==1 ? TRAIL_NONE : TRAIL_REDRAW;
        assert(t.id==id && !t.leaf && !t.cursor);
        assert(tap(&t,first,count,UI_LEFT)==turn && t.leaf==first->leaves-1u);
        assert(tap(&t,first+t.leaf,count,UI_RIGHT)==turn && !t.leaf);
        for (unsigned j=0;j<first->leaves;++j) {
            const CodexAuditLeaf *p=first+j;
            uint8_t move=p->choices<2 ? TRAIL_NONE : TRAIL_CURSOR;
            assert(t.leaf==j && !t.cursor);
            assert(tap(&t,p,count,UI_UP)==move && t.cursor==(p->choices ? p->choices-1u : 0));
            assert(tap(&t,p,count,UI_DOWN)==move && !t.cursor);
            if (!p->choices) {
                ++empty;
                assert(!tap(&t,p,count,UI_A));
            }
            for (unsigned row=0;row<p->choices;++row) {
                CodexTrail link=t;
                uint8_t target=p->targets[row];
                assert(t.cursor==row && target<count);
                uint8_t action=tap(&link,p,count,UI_A);
                assert(link.id==target && !link.leaf && !link.cursor);
                if (!seen[target]) {
                    seen[target]=1;
                    queue[tail++]=target;
                    reached[target]=link;
                }
                if (target==id && !j && !row) assert(action==TRAIL_NONE);
                else {
                    assert(action==TRAIL_REDRAW);
                    assert(tap(&link,all+base[target],count,UI_B)==TRAIL_REDRAW);
                    assert(link.id==id && link.leaf==j && link.cursor==row);
                }
                assert(tap(&t,p,count,UI_DOWN)==move);
                ++edges;
            }
            assert(!t.cursor && tap(&t,p,count,UI_RIGHT)==turn);
        }
        assert(!t.leaf && t.id==id);
    }
    assert(tail==count);
    printf("\"%s\":{\"ids\":%u,\"reached\":%zu,\"leaves\":%zu,\"links\":%u,\"empty\":%u}",
        name,count,tail,n,edges,empty);
}

int main(void)
{
    printf("{\"sizeof_trail\":%zu,\"sizeof_stop\":%zu,\"history_limit\":%u,\n",
        sizeof(CodexTrail),sizeof(CodexStop),TRAIL_LIMIT);
    route();
    pad_cases();
    boundaries();
    deep();
    audit("fixture",fixture,SIZE(fixture));
#ifdef CODEX_AUDIT
    printf(",\n");
    audit("catalogue",codex_audit,SIZE(codex_audit));
#endif
    puts("}");
    return 0;
}
