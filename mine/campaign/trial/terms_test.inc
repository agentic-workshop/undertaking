/* Exercise the real pointer, entry, review and redraw paths. The host
 * UI stub deliberately does not stand in for a cartridge cold boot. */
static void terms_key(uint8_t key)
{
    page_key(key);
    measure_page(U.page,U.ref,U.leaf);
}

static void terms_test(void)
{
    static const char *const clause[]={
        "EXCHANGE BIDS","CHAPEL DUES","IDLE HOLDINGS","LONG SEAMS","EAST PERMITS"
    };
    for (uint8_t mask=0;mask<=T_ALL;++mask) {
        sim_init(0x51a7);
        house_reset();
        campaign_ready();
        campaign_open();
        R.trial_rules=mask;
        R.cash=65535;
        R.turn=65535;
        Realm before=R;
        memset(&U,0,sizeof U);
        U.draft=0x1eef;
        U.intro=1;
        card(PG_ORIGIN,3);
        terms_key(UI_A);
        assert(U.page==PG_TERMS && U.mark==T_ALL && !U.cursor && U.choices==7);
        terms_key(UI_UP);
        terms_key(UI_A);
        assert(!U.mark && U.cursor==6);
        terms_key(UI_A);
        terms_key(UI_DOWN);
        for (uint8_t i=0;i<5u;++i) {
            terms_key(UI_DOWN);
            assert(U.cursor==i+1u && U.param[i+1u]==(1u<<i));
            if (!(mask&(1u<<i))) terms_key(UI_A);
            uint8_t pending=U.mark;
            assert(!strncmp(U.line[8u+i],mask&(1u<<i) ? "On " : "Off",3));
            terms_key(UI_RIGHT);
            assert(U.page==PG_CLAUSE && !strcmp(U.line[5],clause[i]));
            assert(!strcmp(U.line[6],mask&(1u<<i) ? "On" : "Off"));
            terms_key(UI_START);
            terms_key(UI_SELECT);
            assert(U.page==PG_CLAUSE);
            terms_key(i&1u ? UI_A : UI_B);
            assert(U.page==PG_TERMS && U.cursor==i+1u && U.mark==pending);
        }
        assert(U.mark==mask);
        terms_key(UI_B);
        assert(U.page==PG_ORIGIN && U.ref==3 && U.draft==0x1eef && U.intro);
        assert(!memcmp(&before,&R,sizeof R));

        card(PG_GUIDE,0);
        terms_key(UI_RIGHT);
        U.cursor=primer_find(PG_TERMS,TERMS_BOOK);
        uint8_t link=U.cursor;
        terms_key(UI_A);
        assert(U.page==PG_TERMS && U.choices==6 && U.ref==TERMS_BOOK);
        for (uint8_t i=0;i<5u;++i) {
            terms_key(UI_DOWN);
            terms_key(UI_A);
            assert(U.page==PG_CLAUSE && !strcmp(U.line[5],clause[i]));
            assert(!strcmp(U.line[6],mask&(1u<<i) ? "On" : "Off"));
            terms_key(UI_LEFT);
        }
        terms_key(UI_B);
        assert(U.page==PG_GUIDE && U.leaf==1 && U.cursor==link);
        card(PG_PRIMER,PR_MARKET);
        card(PG_PRIMER,PR_STEWARD);
        card(PG_PRIMER,PR_BLOCKS);
        card(PG_RESTART,0);
        U.cursor=primer_find(OP_NEW,1);
        terms_key(UI_A);
        assert(U.ref==TERMS_REPLAY && U.mark==mask);
        terms_key(UI_B);
        assert(U.page==PG_RESTART && !memcmp(&before,&R,sizeof R));
        U.mark=mask;
        card(PG_TERMS,TERMS_IMPORT);
        terms_key(UI_START);
        terms_key(UI_SELECT);
        terms_key(UI_DOWN|UI_A);
        assert(U.page==PG_TERMS && U.mark==mask && !U.cursor);
        terms_key(UI_A|UI_B);
        assert(U.page==PG_TERMS && !U.mark && !memcmp(&before,&R,sizeof R));
        U.mark=mask;
        R.trial_rules=0;
        terms_key(UI_A);
        assert(U.page==PG_MINE && !memcmp(&before,&R,sizeof R));
    }
    Holding *h=&R.site[HOME_PIT];
    h->letter.fault=BELT;
    h->letter.strength=5;
    h->letter.officer=1;
    R.letters=255;
    card(PG_DESK,0);
    assert(!strstr(U.line[12],"risk"));
    h->known=h->letter;
    card(PG_DESK,0);
    assert(strstr(U.line[12],"risk"));
    card(PG_SHIFT,0);
    assert(strstr(U.line[14],"risk") && primer_find(PG_REPORT,0)!=NONE);
    for (uint8_t n=0;n<=PERMIT_REVIEW;++n) {
        R.trial_permit[0]=n;
        measure_page(PG_REPORT,0,1);
        assert(strstr(U.line[7],"permit") && strstr(U.line[9],"risk"));
    }
    h->known.fault=DRY;
    card(PG_SHIFT,0);
    assert(!U.line[14][0]);
    puts("PASS 32 charters, five clauses before signing and on review, import and dated alerts");
}
