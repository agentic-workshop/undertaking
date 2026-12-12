/* Additional mode for balance_test.c. Real opening and orders only.
 * Save/restore uses the normal journal. No setup by writing model fields. */
static void check_renewal(void)
{
    open_house(0x51a7u,GROWTH_NOTE);
    order(ACT_WITHDRAW,HOME_PIT);
    order(ACT_TRAVEL,R.posts[CITY]);
    order(ACT_CREDIT,1);
    const Holding *home=&R.site[HOME_PIT];
    unsigned rate=34u+R.dynasty[0],other=34u+R.dynasty[1];
    assert(R.turn==1 && !R.loan_terms && campaign_lending_quote(0)==rate);
    order(ACT_LEND,0);
    order(ACT_WAIT,3);
    order(ACT_WAIT,1);
    assert(R.leverage==1 && (R.loan_terms&1u));
    order(ACT_WAIT,2);
    /* At T7 the pit is actually down. Its T4 signed report is still good.
     * The next message at T8 is a T6 shipment. The bad news arrives T10. */
    assert(R.turn==7 && home->fault && !home->known.fault && home->known.units);
    assert(home->known.tick==4 && campaign_lending_quote(0)==rate);
    order(ACT_LEND,0);
    order(ACT_WAIT,2);
    assert(!home->known.fault && campaign_lending_quote(0)==rate);
    order(ACT_WAIT,1);
    assert(home->known.tick==8 && home->known.fault && campaign_lending_quote(0)==22u);
    assert(R.maturity[0]==1 && R.claim[0]==rate);
    unsigned receipts=R.receipts;
    assert(campaign_save()==OKAY);
    order(ACT_WAIT,1);
    assert(R.receipts==receipts+rate && R.leverage==2);
    assert(campaign_restore()==OKAY && R.turn==10 && R.claim[0]==rate && R.maturity[0]==1);
    assert(campaign_lending_quote(0)==22u && campaign_lending_quote(1)==other);
    order(ACT_WAIT,1);
    assert(R.receipts==receipts+rate && R.leverage==2);
    /* A separate family's first request still earns its full rate. */
    receipts=R.receipts;
    order(ACT_LEND,0);
    order(ACT_LEND,1);
    assert(R.claim[0]==22u && R.claim[1]==other);
    order(ACT_WAIT,3);
    order(ACT_WAIT,1);
    assert(R.receipts==receipts+22u+other && R.leverage==4);
    assert(campaign_lending_quote(0)==22u && campaign_lending_quote(1)==22u);
    /* A steward can only be in one place at a time. Moving a name
     * through the books cannot back four notes in a single shift. */
    while (R.cash<150u) order(ACT_WORK,0);
    order(ACT_BUY,DISTRICT);
    order(ACT_BUY,DISTRICT+1u);
    order(ACT_HIRE,0);
    for (unsigned i=0;i<2;++i) {
        order(ACT_ASSIGN,((DISTRICT+i)<<3)+1u);
        assert(R.site[DISTRICT+i].known.officer==1);
        assert(campaign_lending_quote(i)==22u);
    }
    order(ACT_ASSIGN,(DISTRICT<<3)+1u);
    order(ACT_BUY_GOOD,CINDER);
    order(ACT_BUY_GOOD,SALT);
    order(ACT_AUTOMATE,0);
    assert(campaign_lending_quote(0)==22u);
    order(ACT_WAIT,1);
    assert(R.site[DISTRICT].known.units && campaign_lending_quote(0)==rate);
    assert(campaign_lending_quote(1)==22u);
    order(ACT_LEND,0);
    order(ACT_LEND,1);
    order(ACT_AUTOMATE,0);
    order(ACT_WAIT,1);
    assert(!R.site[DISTRICT].known.units && campaign_lending_quote(0)==22u);
    assert(R.claim[0]==rate && R.claim[1]==22u);
    printf("{\n  \"delayed_mail\":{\"seed\":\"51A7\",\"actual_stop\":7,\"last_good_statement_at_signing\":4,"
           "\"news_arrived\":10,\"statement_received\":8,\"saved_promised_payment\":%u,"
           "\"renewal_without_output\":22,\"other_first_payment\":%u,"
           "\"staff_only\":22,\"glassworks_produced\":%u,\"unrelated_ward\":22},\n",
           rate,other,rate);
}

typedef struct {
    unsigned win,shortfall,turns,cash,notes,low;
    unsigned total_jobs,max_jobs;
    long profit;
} LendingStats;

/* Six cycles with the Bank and four rival clients. Spend leverage to
 * win three wards, then pledge two favours and a Seal at the summit.
 * A shortfall ends this particular policy, not the player's game. */
static void banker(LendingStats *s,unsigned seed,unsigned active,unsigned path)
{
    open_house(seed,GROWTH_NOTE);
    order(ACT_WITHDRAW,HOME_PIT);
    if (active) {
        order(ACT_LOCAL_BUILD,HOME_PIT);
        order(ACT_HIRE,0);
        order(ACT_ASSIGN,1);
        order(ACT_WAIT,1);
        order(ACT_GUARD,HOME_PIT);
    }
    order(ACT_TRAVEL,R.posts[CITY]);
    order(ACT_CREDIT,1);
    for (unsigned round=0;round<6u;++round) {
        unsigned issued=0;
        for (unsigned w=0;w<WARDS && R.cash>=26;++w) {
            unsigned quote=campaign_lending_quote(w);
            assert(quote==34u+R.dynasty[w] || (round && quote==22u));
            order(ACT_LEND,w);
            assert(R.claim[w]==quote && R.maturity[w]==4);
            s->profit+=(int)quote-26;
            s->low+=quote<26;
            ++s->notes;
            ++issued;
        }
        unsigned prior=R.leverage;
        order(ACT_WAIT,3);
        order(ACT_WAIT,1);
        assert(R.leverage==prior+issued);
    }
    assert(!R.debt && R.loan_terms==15u && R.leverage>=5);
    s->cash+=R.cash;
    /* No more loans, staff, waits or work until the budget test. */
    assert(R.cash>=campaign_price(RED_PIT)+20u);
    order(ACT_STUDY,0);
    order(ACT_TRAVEL,R.posts[RED_PIT]);
    order(ACT_BUY,RED_PIT);
    order(ACT_TRAVEL,R.posts[CITY]);
    assert(R.supply[SEAL]);
    unsigned budget=R.price[SEAL]+campaign_surety()+(path==USURPED ? R.price[TONIC] : 0u);
    for (unsigned w=0;w<3;++w) budget+=campaign_price(w+DISTRICT);
    /* Record an unaffordable plan before trying a different strategy.
     * Wages, operating income and new prices arrive on each shift. */
    unsigned jobs=0;
    while (R.cash<budget && jobs<32u) {
        order(ACT_WORK,0);
        ++jobs;
        budget=R.price[SEAL]+campaign_surety()+(path==USURPED ? R.price[TONIC] : 0u);
        for (unsigned w=0;w<3;++w) budget+=campaign_price(w+DISTRICT);
    }
    if (jobs) ++s->shortfall;
    s->total_jobs+=jobs;
    if (jobs>s->max_jobs) s->max_jobs=jobs;
    assert(R.cash>=budget);
    order(ACT_BUY_GOOD,SEAL);
    for (unsigned w=0;w<3;++w) {
        order(ACT_BUY,w+DISTRICT);
        order(ACT_MERCY,w);
    }
    order(ACT_STAND,0);
    if (path==USURPED) {
        order(ACT_BUY_GOOD,TONIC);
        order(ACT_TRAVEL,R.posts[CHAPEL]);
        order(ACT_PACT,(R.sleeper+1u)%3u);
    }
    order(ACT_TRAVEL,R.posts[PEAK]);
    order(ACT_RITE,path);
    order(ACT_ADVANCE,1);
    order(ACT_ADVANCE,1);
    order(ACT_ADVANCE,0);
    assert(R.ending==path && R.victory);
    ++s->win;
    s->turns+=R.turn;
}

static int lending(void)
{
    check_renewal();
    printf("  \"cycles\":6,\"seed_count\":%u,\"careers\":[\n",SEEDS);
    for (unsigned active=0;active<=1;++active) for (unsigned path=1;path<=3;++path) {
        LendingStats s={0};
        for (unsigned seed=0;seed<SEEDS;++seed) banker(&s,seed,active,path);
        assert(s.win==SEEDS && s.shortfall==(active ? 0u : SEEDS));
        printf("    {\"east_shaw_patrol\":%s,\"path\":%u,\"won_unaided\":%u,\"recovered_by_work\":%u,"
               "\"notes\":%u,\"patronage\":%u,\"mean_note_profit\":%.2f,"
               "\"mean_cash_after_six_cycles\":%.2f,\"mean_turns\":%.2f,\"mean_jobs\":%.2f,\"max_jobs\":%u}%s\n",
               active ? "true" : "false",path,s.win-s.shortfall,s.shortfall,s.notes,s.low,
               s.profit/(double)SEEDS,s.cash/(double)SEEDS,s.turns/(double)SEEDS,
               s.total_jobs/(double)SEEDS,s.max_jobs,active && path==3 ? "" : ",");
        fflush(stdout);
    }
    puts("  ]\n}");
    return 0;
}
