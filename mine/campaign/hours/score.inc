/* The House of Hours, a continuation of Six Tolls for Saint Orra.
 * Each score has its own pace. Field bars still move with the live shaft. */

/* The household takes the six notes in two breaths. The bass climbs only
 * after both pulses have stated the bell, then brings them back to D. */
static const Bar house_hours[]={
    {{D5,0,0,F5,E5,0,A4,0},{0,A3,0,0,F4,0,0,E4},{LONG(D2)}},
    {{C5,0,D5,0,0,0,SOFT(A5)},{0,E4,0,F4,0,A4},{Bb2,0,0,0,F2}},
    {{G5,0,0,E5,0,D5,0,C5},{C4,0,G4,0,0,E4},{C3,0,0,0,G2},{0,0,0,0,SAND}},
    {{SOFT(E5),0,0,0,Cs5},{0,0,A3,0,E4,0,A4},{A2}},
    {{D5,0,0,F5,E5,0,A4,0},{0,F4,0,0,D4,0,0,C4},{LONG(D2)}},
    {{C5,0,D5,0,0,F5,0,G5},{0,G4,0,0,Bb4,0,F4},{G2,0,0,0,D3}},
    {{A5,0,0,G5,F5,0,E5},{0,F4,0,C5,0,A4},{F2,0,0,0,C3},{0,0,0,0,SAND}},
    {{D5,0,F5,0,E5,0,0,0},{Bb3,0,F4,0,G4,0,0,SOFT(E4)},{Bb2,0,0,0,C3}},
    {{A4,0,0,C5,0,0,D5},{0,A3,0,0,D4,0,0,F4},{LONG(D2)}},
    {{F5,0,0,E5,0,0,G5},{0,0,E4,0,C4,0,SOFT(G4)},{C3}},
    {{E5,0,Cs5,0,0,SOFT(A4)},{E4,0,0,A3,0,0,SOFT(E4)},{A2}},
    {{D5,0,0,0,SOFT(A4)},{0,F4,0,0,0,SOFT(D4)},{D2},{0,0,0,0,0,0,SAND}}
};

/* Saint Orra keeps its 3+3+2 footfall as it grows. The three arrangements
 * share their bar count, so a newly opened ward can join on the next step. */
static const Bar workshops[]={
    {{F4,A4,0,D5,0,C5,A4},{0,0,C4,0,0,F4,0,C4},{F2,0,0,C3,0,0,A2},{0,0,SAND,0,0,CHAIN}},
    {{G4,0,E4,0,G4,0,C5,E5},{0,C4,0,G3,0,C4,0,G4},{C3,0,0,G2,0,0,E2},{0,0,CHAIN,0,0,SAND}},
    {{F5,0,D5,A4,0,G4,F4},{0,0,Bb3,0,F4,0,D4,0},{Bb2,0,0,F2,0,0,G2},{0,0,CHAIN,0,0,SAND}},
    {{E4,0,0,Cs4,0,A4,0,Cs5},{0,A3,0,0,E4,0,Cs4},{A2,0,0,E2},{0,0,SAND,0,0,0,CHAIN}},
    {{D5,F5,0,E5,0,A4,C5},{0,A3,0,0,F4,0,0,A4},{D2,0,0,A2,0,0,D3},{THUD,0,SAND,0,0,CHAIN}},
    {{D5,0,G5,E5,0,D5,0,C5},{0,E4,0,0,G4,0,E4},{C3,0,0,G2,0,0,C3},{0,0,CHAIN,0,0,SAND}},
    {{D5,0,0,B4,0,G4,E4},{0,0,D4,0,B3,0,D4},{G2,0,0,D3,0,0,A2},{0,0,SAND,0,0,CHAIN}},
    {{F4,0,D4},{0,0,F4,0,0,A3,0,SOFT(E4)},{D2,0,0,0,A2},{THUD,0,0,0,SAND}}
};

static const Bar metropolis[]={
    {{F4,A4,0,D5,0,C5,A4},{0,0,F4,0,0,A4,0,D5},{F2,0,0,C3,0,0,A2},{THUD,0,SAND,0,0,CHAIN}},
    {{G4,E4,0,G4,0,C5,E5},{0,C4,G4,0,E4,0,0,G4},{C3,0,0,G2,0,0,E2},{0,0,CHAIN,0,RIM,0,SAND}},
    {{Fs5,0,D5,G5,0,D5,B4},{0,D4,0,0,B4,0,G4,0},{G2,0,0,D3,0,0,B2},{THUD,0,SAND,0,0,CHAIN}},
    {{A4,0,0,Cs5,0,E5,A5},{0,E4,A4,0,0,Cs5,0,A4},{A2,0,0,E2,0,0,G2},{0,0,CHAIN,0,0,SAND}},
    {{D5,F5,0,E5,0,A4,C5},{0,A3,D4,0,0,F4,0,E4},{D2,0,0,A2,0,0,D3},{THUD,0,SAND,0,0,CHAIN}},
    {{D5,0,F5,E5,0,G5,F5},{0,E4,0,0,G4,0,E4,0},{C3,0,0,G2,0,0,C3},{0,0,CHAIN,0,RIM,0,SAND}},
    {{D5,G5,0,B4,0,A4,Cs5},{0,0,D4,0,0,B3,0,E4},{G2,0,0,D3,0,0,A2},{THUD,0,SAND,0,0,CHAIN}},
    {{D5,0,0,A4,0,0,SOFT(D5)},{0,Fs4,0,0,A4,0,D4},{LONG(D2)},{0,0,SAND,0,0,0,RIM}}
};

/* Same winding drum and harmony as the surface score. The answering
 * pulse moves up in the gallery and the wave holds the shaft floor. */
static const Bar gallery[]={
    {{0,0,SOFT(A4),0,0,0,SOFT(D5)},{D3,0,0,F4},{LONG(D2)},{THUD,0,0,CHAIN,0,0,RIM}},
    {{0,0,0,0,SOFT(E5)},{0,0,A3,0,0,C4},{LONG(C3)},{0,0,CHAIN,0,0,0,SAND}},
    {{F4,0,0,SOFT(D4)},{0,0,G3,0,0,D4},{LONG(G2),0,0,0,A2},{THUD,0,0,CHAIN,0,0,RIM}},
    {{0},{0,0,0,0,SOFT(A4)},{LONG(D2)},{0,0,SAND}},
    {{0,0,SOFT(A4),0,0,C5,0,SOFT(D5)},{D3,0,0,F4},{LONG(D2)},{THUD,0,0,CHAIN,0,0,RIM}},
    {{0,0,0,A4,SOFT(F4)},{0,0,F3,0,0,0,C4},{LONG(Bb2)},{0,0,CHAIN,0,0,0,SAND}},
    {{E4,0,0,0,SOFT(A4)},{0,0,G3,0,0,Cs4},{LONG(G2),0,0,0,A2},{THUD,0,0,CHAIN,0,0,SAND}},
    {{D4},{0},{LONG(D2)}}
};

/* A deposition is built out of an unanswered E. Bass entries are sparse
 * enough to leave room for your page turns and the receipts. */
static const Bar inquest[]={
    {{E5,0,0,0,F5,0,0,E5},{0,0,A3,0,0,D4},{LONG(A2)},{0,0,0,0,0,0,SAND}},
    {{C5,0,0,0,0,SOFT(B4)},{0,D4,0,0,0,E4},{F2}},
    {{D5,0,0,0,A4},{0,A3,0,0,F4},{LONG(D2)},{0,0,0,0,0,0,SAND}},
    {{0},{0,0,0,0,SOFT(C4)}},
    {{E5,0,0,F5,0,0,D5},{0,0,G3,0,0,Bb3},{LONG(G2)}},
    {{C5,0,0,E5,0,F5,0,SOFT(E5)},{F4,0,0,0,A4,0,C4},{Bb2,0,0,0,F2},{0,0,0,0,0,0,SAND}},
    {{A4,0,0,D5,0,0,SOFT(Cs5)},{0,0,E4,0,0,0,A3},{LONG(A2)}},
    {{0},{0,0,SOFT(E4)}},
    {{D5,0,F5,0,E5,0,0,A4},{0,F4,0,0,0,C4,0,E4},{LONG(D2)},{0,0,0,0,SAND}},
    {{C5,0,0,0,0,SOFT(D5)},{0,G4,0,0,E4},{C3}},
    {{E4,0,F4,0,0,0,SOFT(E4)},{0,D4,0,0,F4},{F2},{0,0,0,0,0,0,SAND}},
    {{0},{0,0,0,0,SOFT(A3)},{A2}}
};

/* The unrecorded dead take the six blows in half time. Fifths and a
 * sustained pedal make room for a toll to die before the next one. */
static const Bar bell_below[]={
    {{D4,0,0,0,F4,0,0,0},{A4,0,0,A3,0,0,C4},{LONG(D2)},{THUD}},
    {{E4,0,0,0,0,A3},{B4,0,0,B3,0,0,SOFT(E4)},{LONG(Eb2)}},
    {{C4,0,0,0,D4},{G4,0,0,0,A4,0,SOFT(A3)},{LONG(D2)},{0,0,0,0,THUD}},
    {{0},{0,0,0,0,SOFT(Eb4)},{0},{0,0,CHAIN}},
    {{D5,0,0,0,F5,0,0,0},{A4,0,0,0,C5,0,F4},{LONG(D2)},{THUD}},
    {{Eb5,0,0,0,0,SOFT(Ab4)},{Bb4,0,0,0,0,0,E4},{LONG(Eb2)}},
    {{C5,0,0,0,D5},{G4,0,0,0,A4,0,SOFT(F4)},{LONG(D2)},{0,0,0,0,THUD}},
    {{0},{0,0,0,0,SOFT(A3)}},
    {{A4,0,0,0,D5,0,0,0},{D4,0,0,0,A4},{LONG(Bb2)},{0,0,0,0,THUD}},
    {{Ab4,0,0,E4,0,0,F4},{Eb4,0,0,0,0,Bb3},{LONG(Ab2)},{0,0,CHAIN}},
    {{Eb4,0,0,0,SOFT(D4)},{0,0,A4,0,0,0,A3},{LONG(D2)},{THUD}},
    {{0}}
};

/* The road rhythm breaks into hoof beats. The answer goes out on one
 * side of the fence and returns an open fifth lower. */
static const Bar hollow_stag[]={
    {{A4,0,D5,0,B4,0,A4,G4},{D4,0,0,A3,0,0,G3},{D2,0,0,A2,0,0,D3},{THUD,0,CHAIN,0,0,THUD,CHAIN}},
    {{E4,0,0,G4,0,B4,D5},{G3,0,D4,0,0,E4},{G2,0,0,D3,0,0,B2},{THUD,0,CHAIN,0,0,THUD,CHAIN}},
    {{C5,0,G4,0,A4,0,G4,E4},{C4,0,0,G3,0,0,E4},{C3,0,0,G2,0,0,C3},{THUD,0,CHAIN,0,0,THUD,CHAIN}},
    {{D4,0,0,0,0,SOFT(A4)},{A3,0,0,0,D4},{LONG(D2)},{THUD,0,0,0,SAND}},
    {{A4,0,D5,0,F5,0,E5,D5},{D4,0,0,A4,0,0,A3},{D2,0,0,A2,0,0,D3},{THUD,0,CHAIN,0,0,THUD,CHAIN}},
    {{B4,0,0,D5,0,G5,F5},{G4,0,D4,0,0,B3},{G2,0,0,D3,0,0,B2},{THUD,0,CHAIN,0,0,THUD,CHAIN}},
    {{E5,0,D5,0,B4,0,A4,G4},{C4,0,0,G4,0,D4,0,E4},{C3,0,0,G2,0,0,A2},{THUD,0,CHAIN,0,0,THUD,CHAIN}},
    {{A4,0,0,D4},{A3,0,0,0,SOFT(D4)},{D2},{THUD}},
    {{D5,0,0,0,A4,0,D5,F5},{F4,0,0,A4,0,0,D4},{Bb2,0,0,F2},{THUD,0,CHAIN,0,0,0,SAND}},
    {{G5,0,F5,0,D5,0,B4,G4},{G4,0,D4,0,0,B3},{G2,0,0,D3,0,0,G2},{THUD,0,CHAIN,0,0,THUD,CHAIN}},
    {{A4,0,D5,0,E5,0,0,SOFT(Cs5)},{E4,0,0,Bb3,0,E4},{A2,0,0,E2},{THUD,0,CHAIN,0,0,THUD,CHAIN}},
    {{D5,0,0,0,SOFT(A4)},{D4,0,0,A3},{LONG(D2)},{THUD}}
};

/* The voices catch and release each other's notes. This turns the
 * same six pitches into two wings, a fourth above the court's floor. */
static const Bar moth_queen[]={
    {{A5,0,0,E5,0,0,SOFT(F5)},{0,E4,A4,0,C5,0,0,E4},{LONG(A2)},{0,0,0,SAND,0,0,SAND}},
    {{G5,0,0,E5,0,C5,0,SOFT(A4)},{0,C5,E5,0,G4,0,0,E4},{C3,0,0,0,G2},{0,0,0,SAND,0,0,SAND}},
    {{F5,0,0,D5,0,0,SOFT(E5)},{0,D4,A4,0,F4,0,0,A4},{LONG(D2)},{0,0,0,SAND,0,0,SAND}},
    {{C5,0,0,0,SOFT(B4)},{0,0,E4,0,0,0,SOFT(G4)},{LONG(E2)}},
    {{D5,0,F5,0,E5,0,A4,0},{0,A4,0,C5,0,E5,0,C5},{LONG(A2)},{0,0,SAND,0,0,SAND}},
    {{C5,0,D5,0,0,0,SOFT(A5)},{0,E5,0,0,F4,0,A4},{F2,0,0,0,C3},{0,0,0,SAND,0,0,SAND}},
    {{G5,0,0,F5,0,0,F5},{0,D4,B4,0,0,SOFT(E5)},{LONG(G2)},{0,0,0,SAND,0,0,SAND}},
    {{E5,0,0,0,SOFT(A4)},{0,0,C5,0,E4},{LONG(A2)}},
    {{A5,0,0,E5,0,0,SOFT(D5)},{0,C5,0,G4,0,E4,0,F4},{LONG(F2)},{0,0,0,SAND,0,0,SAND}},
    {{G5,0,0,E5,0,C5,0,SOFT(B4)},{0,E5,D5,0,0,G4,0,E4},{C3,0,0,0,G2},{0,0,0,SAND,0,0,SAND}},
    {{F5,0,D5,0,E5,0,0,SOFT(Cs5)},{0,E4,C5,0,0,G4,0,E4},{LONG(A2)},{0,0,SAND,0,0,SAND}},
    {{D5,0,0,0,SOFT(A4)},{0,F4,0,0,A3},{LONG(D2)}}
};

#define BAR_COUNT(bars) (sizeof(bars)/sizeof(Bar))
typedef char HoursPhrasesFit[
    BAR_COUNT(house_hours)<16u && BAR_COUNT(inquest)<16u &&
    BAR_COUNT(bell_below)<16u && BAR_COUNT(hollow_stag)<16u &&
    BAR_COUNT(moth_queen)<16u && BAR_COUNT(gallery)==BAR_COUNT(pit) &&
    BAR_COUNT(workshops)==BAR_COUNT(streets) &&
    BAR_COUNT(metropolis)==BAR_COUNT(streets) ? 1 : -1];
#undef BAR_COUNT

/* A frame wait uses five bits. The two high bits hold one plus the
 * revealed sleeper's number, or zero before awakening. */
enum { FRAME_WAIT=31u, AWAKE_SHIFT=6u, AWAKE_MASK=192u, ABOVE_GROUND=1, UNDERGROUND=2 };

static uint8_t city_score(uint8_t part)
{
    return part==STREET || part==WORKSHOPS || part==METROPOLIS;
}

static uint8_t city_arrangement(void)
{
    return R.city_stage>=2u ? METROPOLIS : R.city_stage ? WORKSHOPS : STREET;
}

static uint8_t power_score(uint8_t power)
{
    return power<SPIRITS ? BELL+power : DEEP;
}

static uint8_t shrine_score(void)
{
    if (R.pact) return power_score(R.patron);
    return R.crisis ? power_score(R.sleeper) : DEEP;
}

static uint8_t hours_book_part(void)
{
    switch (U.page) {
    case PG_WOKE: case PG_MOUNT: case PG_CLASH: case PG_PATHS:
        return R.crisis ? power_score(R.sleeper) : DEEP;
    case PG_CHAPEL: case PG_OATH:
        return shrine_score();
    case PG_CONFIRM: case PG_HOURS_REVIEW:
        if (U.code==ACT_PACT) return power_score(U.arg);
        return song ? song : POST;
    case PG_NEWS:
        if (U.ref==ACT_PACT && R.pact) return power_score(R.patron);
        /* The receipt stays in the musical context of the signed order. */
        return song ? song : POST;
    case PG_BAD: case PG_HOURS_RECEIPT: case PG_MANUAL:
        return song ? song : POST;
    case PG_CASE:
        /* These cycles are public. Only heard testimony gets a power's
         * full arrangement, regardless of which one the deed hides. */
        if (U.ref<SPIRITS*CASE_PER_CYCLE && HRS.cases[U.ref]>=CASE_FIRST_VERDICT-1u)
            return power_score(U.ref/CASE_PER_CYCLE);
        return INQUEST;
    case PG_CASES: case PG_TREASURY: case PG_RELIC:
        return INQUEST;
    }

    if (R.crisis && R.clock<=5u) return ALARM;
    if (R.debt && R.deadline<=2u) return DEBT;
    if (U.page==PG_NOTE || (U.page>=PG_FINANCE && U.page<=PG_PATRON)) return DEBT;
    if (U.page==PG_TOWN || U.page==PG_PRIVILEGE || (U.page>=PG_WARD && U.page<=PG_GOOD) ||
        (U.page>=PG_BLOCK && U.page<=PG_ADDRESSES) ||
        (R.where==CITY && (U.page==PG_HOURS_MARKET || U.page==PG_FACTIONS || U.page==PG_FACTION)))
        return city_arrangement();
    if (U.page==PG_MINE || U.page==PG_WORKS || U.page==PG_UPKEEP || U.page==PG_PLANS ||
        U.page==PG_CREWS || U.page==PG_SUPPLY || U.page==PG_ORDERS)
        return R.where<PITS && R.site[R.where].fault ? ALARM : PIT;
    if (U.page==PG_DESK || U.page==PG_CABINET || U.page==PG_CANDIDATES || U.page==PG_CANDIDATE ||
        U.page==PG_OFFICE || U.page==PG_SHEET || U.page==PG_TRAINING ||
        U.page==PG_SCIENCE || U.page==PG_TECHNIQUE || U.page==PG_HOURS_DISPATCH)
        return HOUSE;
    if ((U.page>=PG_REPORT && U.page<=PG_LETTERS) ||
        U.page==PG_GUIDE || U.page==PG_FILE || U.page==PG_RESUME) return POST;
    return R.crisis ? DEEP : ROAD;
}
