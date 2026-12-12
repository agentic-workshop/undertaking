/* Host layout fixtures only. card() runs the actual page builder and
 * measures every line against the same glyph advances as the cartridge. */
#include "type.h"

typedef struct {
    char text[80][160];
    unsigned count;
} Passages;

static void remember(Passages *set,uint8_t first,uint8_t last)
{
    char text[160]="";
    for (uint8_t y=first;y<=last;++y) {
        assert(U.line[y][0]);
        if (y!=first) strcat(text," ");
        strcat(text,U.line[y]);
    }
    for (unsigned i=0;i<set->count;++i)
        if (!strcmp(text,set->text[i])) return;
    assert(set->count<sizeof set->text/sizeof *set->text);
    strcpy(set->text[set->count++],text);
}

static void trials(Passages *voices)
{
    for (R.route=SEALED;R.route<=ASCENDED;++R.route) {
        if (R.route==USURPED && !R.pact) continue;
        for (R.round=0;R.round<3;++R.round) {
            uint8_t good=campaign_toll(R.route,R.round),p=campaign_danger();
            char want[40];
            card(PG_CLASH,0);
            assert(U.art==I_BELL+R.sleeper && U.choices==4);
            assert(!strcmp(U.line[10],powers[R.sleeper]));
            remember(voices,12,12);
            for (uint8_t i=0;i<3;++i)
                assert(U.row[i]==13+i && U.opcode[i]==OP_ACTION+ACT_ADVANCE && U.param[i]==i);
            assert(U.row[3]==16 && U.opcode[3]==OP_ACTION+ACT_FLEE && !U.param[3]);
            snprintf(want,sizeof want,"Give 1 %s   Held 99    -%u",wares[good],p>=2u?p-2u:0u);
            assert(!strcmp(U.line[13],want));
            snprintf(want,sizeof want,"Use 1 leverage   Held 99    -%u",p-1u);
            assert(!strcmp(U.line[14],want));
            snprintf(want,sizeof want,"Defy    -%u",p+2u);
            assert(!strcmp(U.line[15],want));
            assert(!strcmp(U.line[16],"Withdraw    1 shift"));
        }
    }
    R.route=R.round=0;
}

static void epilogues(Passages *books)
{
    /* A boolean in the text selector needs only two representatives.
     * Exercise every creditor, every name, and all three ways to fall. */
    for (uint8_t thief=0;thief<2;++thief)
    for (uint8_t loan=0;loan<=3;++loan)
    for (uint8_t order=0;order<2;++order)
    for (uint8_t lost=0;lost<2u+sizeof people/sizeof *people;++lost) {
        R.strikes=thief;
        R.creditor=loan;
        R.debt=loan?250:0;
        R.site[TITLES-1].autonomous=order;
        Officer *o=&R.officer[STAFF-1];
        o->hired=1;
        o->dead=lost>=2?DEAD:lost?UNREPORTED:ALIVE;
        o->name=lost>=2?lost-2u:0;
        for (uint8_t outcome=SEALED;outcome<=DEVOURED+2;++outcome) {
            if (outcome==USURPED && !R.pact) continue;
            R.ending=outcome<DEVOURED?outcome:DEVOURED;
            R.victory=outcome!=DEVOURED+2;
            R.clock=outcome>DEVOURED?0:33;
            card(PG_END,0);
            assert(U.art==I_SEALED+R.ending-1 && U.choices==2);
            assert(U.opcode[0]==PG_SCORE && U.opcode[1]==PG_RESTART);
            remember(books,11,14);
            int named=(R.ending==SEALED || R.ending==ASCENDED) &&
                      !R.pact && !thief && !loan && o->dead==DEAD;
            assert((strstr(U.line[12],person(STAFF))!=NULL)==named);
        }
    }
}

static void conclusion_test(void)
{
    Passages voices={0},books={0};
    for (uint8_t s=0;s<SPIRITS;++s) for (uint8_t ally=0;ally<SPIRITS;++ally) {
        campaign_start(0x51a7);
        R.sleeper=s;
        R.pact=ally!=s;
        R.patron=R.pact?ally:NONE;
        R.leverage=99;
        R.crisis=R.victory=1;
        R.strength=9;
        R.clock=33;
        memset(R.inventory,99,sizeof R.inventory);
        card(PG_OATH,0);
        card(PG_PATHS,0);
        if (R.pact) assert(strstr(U.line[8],powers[R.patron]));
        trials(&voices);
        R.agitation=255;
        trials(&voices);
        epilogues(&books);
    }
    /* Two paths per Sleeper and six ordered rivalries, three trials each.
     * Two of the 40 epilogues also vary by name. */
    assert(voices.count==36);
    assert(books.count==38+2*(sizeof people/sizeof *people));
    printf("PASS %u trial lines, %u distinct epilogue cards including the officer names\n",
           voices.count,books.count);
}
