/* Keep the council's ordinary orders, result rows and assertions intact. */
#ifndef CENSUS_COUNCIL_SOURCE
#define CENSUS_COUNCIL_SOURCE "../council.c"
#endif
#define main council_matrix_main
#include CENSUS_COUNCIL_SOURCE
#undef main

#ifdef CENSUS_FOLLOWUP
static void state(void)
{
    fprintf(stderr,"%u,%u,%u,%u,%u,%u,%u,%u\n",R.agitation,campaign_count(N_VOTES),
            campaign_surety(),R.where,R.site[DISTRICT].fault,R.site[DISTRICT+1].fault,
            R.site[DISTRICT+2].fault,R.site[DISTRICT+3].fault);
}
#endif

int main(int argc, char **argv)
{
#ifdef CENSUS_FOLLOWUP
    if (argc==8 && !strcmp(argv[1],"--recover")) {
        argv[1]="--trace";
        council_matrix_main(argc,argv);
        assert(!R.ending && R.turn==LIMIT_SHIFT && campaign_count(N_WARDS)==WARDS);
        state();
        unsigned resume_land=run.land_stop==R.turn && !run.full;
        LIMIT_SHIFT=1024u;
        census_recovery=1u;
        run.stop="play";
        if (resume_land) land();
        finish();
        output("rescue");
        state();
        return 0;
    }
    if (argc==8 && !strcmp(argv[1],"--trace")) {
        council_matrix_main(argc,argv);
        state();
        return 0;
    }
#else
    if (argc==8 && !strcmp(argv[1],"--trace")) return council_matrix_main(argc,argv);
#endif
    assert(argc==3 || (argc==4 && !strcmp(argv[3],"--estate-only")));
    unsigned first=(unsigned)strtoul(argv[1],NULL,10);
    unsigned end=(unsigned)strtoul(argv[2],NULL,10);
    unsigned estate_only=argc==4;
    assert(first<end && end<=65536u);

    header();
    for (unsigned seed=first; seed<end; ++seed) {
        if (!estate_only) {
#if TRIAL_CHAPEL_CAP==2 && TRIAL_UPKEEP_CAP==2
            play(seed,NULL,"all",WARDEN,0,0,LIQUIDATE,0);
            play(seed,NULL,"all",ESTATE,0,0,LIQUIDATE,0);
            play(seed,NULL,"all",WARDEN,T_ALL,0,HOLD_RAW,0);
            play(seed,NULL,"all",ESTATE,T_ALL,CASH_GIFT,LIQUIDATE,0);
#endif
            play(seed,NULL,"all",WARDEN,T_ALL,0,LIQUIDATE,0);
        }
        play(seed,NULL,"all",ESTATE,T_ALL,0,LIQUIDATE,0);
        play(seed,NULL,"all",GUARDED,T_ALL,0,LIQUIDATE,0);
    }
    return 0;
}
