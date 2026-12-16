#include "type.h"
#include "menu/layout.h"
#include "advances.inc"
#include "menu/cash.h"
#include "hours/condition.h"

/* Terms on a generated order or work sheet can include amounts, names
 * and live states. Match full words only and take the longest phrase.
 * The static Codex uses the same spelling table at build time. */
static uint8_t lower(uint8_t c)
{
    return c>='A' && c<='Z' ? c+32u : c;
}
static uint8_t word_character(uint8_t c)
{
    c=lower(c);
    return (c>='a' && c<='z') || (c>='0' && c<='9');
}
typedef struct {
    uint8_t page,desired,top,y,at,pixel,n,x[12],length[12];
} Columns;

static void new_line(Columns *c)
{
    if (c->at) ++c->y;
    c->at=c->pixel=0;
}

/* The ten cached rows and the eight rows of tile scratch have no
 * dependency on the current type. Store the logical paragraph there
 * while reflowing it back into the Album. */
static char *original(uint8_t row_id)
{
    return row_id<10u ? U.printed[row_id] :
        (char *)house_video.line+40u*(row_id-10u);
}

static uint8_t advance_of(uint8_t c)
{
    if (c>=128u) return 8u;
    return c>=32u && c<32u+sizeof advance ? advance[c-32u] : 5u;
}

static uint8_t place_word(Columns *c,const char *s,uint8_t n,uint8_t target)
{
    uint8_t px=0,info=target!=NONE;
    for (uint8_t k=0;k<n;++k) px+=advance_of(s[k]);
    if (c->at && (c->pixel+px+8u*info+3u>146u || c->at+n+info+1u>=40u)) new_line(c);
    if (c->y>=17u || (info && c->n==12u)) {
        c->y=c->top;
        c->n=c->at=c->pixel=0;
        if (++c->page>c->desired) return 0;
    }
    if (n>=39u || px+8u*info>146u) { U.invalid=c->y+1u; return 0; }
    char *out=U.line[c->y];
    if (c->at) {
        if (c->page==c->desired) out[c->at]=' ';
        ++c->at;
        c->pixel+=advance[0];
    }
    if (info) {
        uint8_t i=c->n++;
        if (c->page==c->desired) {
            c->x[i]=c->pixel+5u;
            c->length[i]=px+7u;
            U.row[i]=c->y;
            U.opcode[i]=PG_MANUAL;
            U.param[i]=target;
            U.choices=i+1u;
            out[c->at]=(char)0x87;
        }
        ++c->at;
        c->pixel+=8u;
    }
    if (c->page==c->desired) {
        memcpy(out+c->at,s,n);
        out[c->at+n]=0;
        U.style[c->y]=8;
    }
    c->pixel+=px;
    c->at+=n;
    return 1;
}

/* When a button names the subject of the next line, copy its name
 * into the reading. "Vacant" on its own is meaningless. This copy is
 * always plain text and cannot dispatch that button. */
static uint8_t subject(uint8_t y)
{
    switch (U.page) {
    case PG_TITLES: return y>=4u && y<=12u;
    case PG_SECURITY: return !U.tab && y>=4u && y<=13u;
    case PG_WATCH: return y>=4u && y<=13u;
    case PG_POST: return y>=4u && y<=9u;
    case PG_OFFICERS: return y>=3u && y<=9u;
    case PG_SCIENCE: return y>=4u && y<=13u;
    case PG_TENDERS: return y>=8u && y<=14u;
    case PG_LETTERS: return y<15u;
    case PG_CASES: return y>=3u && y<15u;
    case PG_CANDIDATES: return y>=4u && y<=10u;
    case PG_FACTIONS: return y>=3u && y<=10u;
    case PG_PORT: return U.ref>=WARDS ? y>=4u && y<=10u : !U.leaf && (y==6u || y==9u);
    case PG_VOTES:
        if (!U.tab) return y>=4u && y<=13u && (y-4u)%3u==0;
        return y<15u;
    case PG_APPEAL: return U.ref==NONE ? y>=3u && y<=12u : y==10u || y==11u || y==13u;
    default: return 0;
    }
}

static void clear_detail(void)
{
    U.choices=0;
    memset(U.style,0,sizeof U.style);
    for (uint8_t y=0;y<17u;++y) U.line[y][0]=0;
}

/* One row per account. The reserve belongs to the last pit report.
 * The stock in the warehouse and the cash in the till are current. */
static void mine_status(void)
{
    const Holding *pit=&R.site[R.where];
    uint16_t expense=pit_expense(),cash=mine_sim.cash;
    uint8_t station=NONE;
    clear_detail();
    row(0,"Mine till "); money(0,cash);
    row(1,"Unpaid bills "); money(1,mine_sim.debt);
    row(2,"Field payroll "); money(2,hours_field_pay);
    row(3,"Expense line "); money(3,expense);
    if (cash<expense) { row(4,"Short by "); money(4,expense-cash); }
    else if (cash==expense) row(4,"Just enough to pay the bills.");
    else { row(4,"Cash above the line "); money(4,cash-expense); }
    row(6,"House cash "); money(6,R.cash);
    row(7,"Warehouse "); add(7,wares[pit->product]);
    add(7," "); num(7,R.inventory[pit->product]);
    row(8,"Ore reserve "); num(8,pit->known.stock);
    add(8," at shift "); num(8,pit->known.tick);
    row(9,"This rock is still underground.");
    row(10,"Status   "); add(10,rig_caption(hours_rig_check(R.where,&station)));
    row(11,"Steward   "); add(11,person(pit->officer));
    row(12,"Field order costs");
    row(13,"Equipment offline?");
}

static void balances(void)
{
    /* The expense mark and both transfer amounts come from the very
     * same live figures that the following review checks. */
    clear_detail();
    row(0,"House cash "); money(0,R.cash);
    row(1,"Mine till "); money(1,mine_sim.cash);
    row(2,"Unpaid bills "); money(2,mine_sim.debt);
    row(3,"Field payroll "); money(3,hours_field_pay);
    row(4,"Expense line "); money(4,pit_expense());
    if (mine_sim.debt) {
        row(6,"Pay the unpaid bills before you");
        row(7,"send money to the House.");
    } else {
        uint16_t spare=(uint16_t)pit_surplus(mine_sim.cash,hours_field_pay);
        row(6,"Send spare cash moves "); money(6,spare);
        row(7,"to the House and leaves "); money(7,mine_sim.cash-spare); add(7," here.");
        row(8,"Send all leaves $0 here.");
        row(9,"Unpaid crews can stop work.");
    }
    row(11,"House to mine sends $24 here.");
    row(12,"The House pays that $24.");
    row(14,"Automatic transfers");
}

static uint8_t label_length(const char *s)
{
    uint8_t n=0;
    while (s[n] && n<24u) {
        char c=s[n];
        if (c==' ' && (!s[n+1u] || s[n+1u]==' ' || s[n+1u]=='$' ||
            s[n+1u]=='+' || s[n+1u]=='-' || (s[n+1u]>='0' && s[n+1u]<='9'))) break;
        ++n;
    }
    if (n==24u && s[n]) {
        n=0;
        while (s[n] && s[n]!=' ') ++n;
    }
    return n;
}

uint8_t menu_inline(void) MINE_BANKED
{
    Columns c={0};
    char title[40];
    uint8_t ref[17];
    uint8_t tabbed=(MN.details&15u)==15u && U.tabs>1u;
    uint8_t form=tabbed && (U.page==PG_CONFIRM || U.page==PG_RIDE || U.page==PG_LINK);
    char bar[40];
    if (tabbed) strcpy(bar,MC.bar);
    uint8_t skip=MC.header;
    strcpy(title,MC.title);
    if (U.page==PG_WORKS) { balances(); skip=NONE; }
    if (U.page==PG_MINE && R.where<PITS) { mine_status(); skip=NONE; }
    memset(ref,NONE,sizeof ref);
    for (uint8_t i=0;i<U.choices;++i) {
        if (U.opcode[i]==PG_MANUAL) ref[U.row[i]]=U.param[i];
        else if (U.opcode[i]==PG_PRIMER) ref[U.row[i]]=menu_primer(U.param[i]);
    }
    for (uint8_t y=0;y<17u;++y) {
        char *s=original(y);
        /* The compact Crew count is already itemised on this reading. */
        if (y==skip || (U.page==PG_CREWS && !U.tab && y==2u) || U.style[y]==7u ||
            (U.style[y]==4u && ref[y]==NONE && !subject(y))) *s=0;
        else strcpy(s,U.line[y]);
        U.line[y][0]=U.style[y]=0;
    }
    c.desired=MN.details>>4;
    c.y=c.top=tabbed && !form ? 5u : 3u;
    U.start=U.art=U.choices=0;
    uint8_t last=0;
    for (uint8_t y=0;y<17u;++y) {
        const char *s=original(y);
        if (!*s) continue;
        if (last && y>last+1u && c.y<16u) ++c.y;
        last=y;
        uint8_t record=ref[y];
        if (!strncmp(s,"[i]",3u)) s+=3;
        if (U.page==PG_POST && !strncmp(s,"Appoint ",8u)) s+=8;
        while (*s) {
            while (*s==' ') ++s;
            if (!*s) break;
            uint8_t id=record,length=0;
            if (record!=NONE) length=label_length(s);
            else if ((uint8_t)*s>=128u && (uint8_t)*s<135u) {
                id=HI_GOOD_BASE+(uint8_t)*s-128u;
                length=1;
                while (word_character(s[length])) ++length;
            } else if (U.page==PG_LINK && !strncmp(s,"Rail ",5u)) {
                id=HI_RAIL_LINES; length=4u;
            } else if (U.page==PG_LINK && !strncmp(s,"Stations ",9u)) {
                id=HI_RAIL_LINES; length=8u;
            } else length=menu_keyword(s,&id);
            record=NONE;
            if (!length) while (s[length] && s[length]!=' ') ++length;
            else while (s[length] && s[length]!=' ' && !word_character(s[length])) ++length;
            if (!place_word(&c,s,length,id)) goto finish;
            s+=length;
        }
        new_line(&c);
    }
finish:
    memset(&MC,0,sizeof MC);
    MC.top=c.top;
    MC.tabs_y=NONE;
    MC.entries=c.page>c.desired;
    memcpy(MC.x,c.x,sizeof c.x);
    memcpy(MC.width,c.length,sizeof c.length);
    if (U.cursor>=U.choices) U.cursor=U.cursor==255u && U.choices ? U.choices-1u : 0;
    MN.paint=MENU_READING;
    uint8_t h=form ? 2u : 0u;
    gold(h,form ? "Order terms" : U.page==PG_WELL ? "The keeper" : U.page==PG_MINE ? "Mine status" :
            U.page==PG_WORKS ? "Transfers" : "Details");
    if (c.desired || MC.entries) {
        add(h,"  "); num(h,c.desired+1u);
        add(h,MC.entries ? "  More below" : "  More above");
    } else if ((MN.details&15u)==15u && U.leaves>1u) {
        add(h,"   "); num(h,U.leaf+1u); add(h," / "); num(h,U.leaves);
    }
    if (!form) headline(1,title);
    U.bar=MC.entries || c.desired;
    U.first_row=c.top*8u;
    U.scroll=c.desired ? 80u : U.first_row;
    U.marker=MC.entries ? U.scroll+40u : 136u;
    if (!U.bar && U.leaves>1u && (MN.details&15u)==15u) {
        U.bar=1;
        uint8_t track=136u-U.first_row;
        U.scroll=U.first_row+(uint16_t)track*U.leaf/U.leaves;
        U.marker=U.first_row+(uint16_t)track*(U.leaf+1u)/U.leaves;
    }
    if (U.bar && U.choices) footer("U/D Links+pages  A Read  B Back");
    else if (R.ready && !R.ending && !R.route && !MN.intended)
        footer(U.choices ? "A Read B Back U/D \207 Select Core" :
            U.bar ? "U/D Read   B Back   Select Core" : "B Back   Select Core");
    else footer(U.choices ? "A Read    B Back   U/D Links" : U.bar ? "U/D Read    B Back" : "B Back");
    if (tabbed) {
        strcpy(MC.bar,bar);
        menu_read_tabs();
    }
    return 1;
}
