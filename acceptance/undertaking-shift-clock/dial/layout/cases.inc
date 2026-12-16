#include "hours/appeals.h"

/* The candidate04 traversal predates the Court of Appeal and the contextual
 * settings footer. Exercise the actual builders for those cases here. */
static void appeals(void)
{
    opening(0x51a7u);
    at(CITY);
    for (uint8_t state = 0; state < 5u; ++state) {
        memset(HRS.cases, state ? CASE_LAST_VERDICT : 0u, sizeof HRS.cases);
        if (state == 2u || state == 4u)
            memset(HRS.cases, CASE_CLOSED, sizeof HRS.cases);
        HRS.duties = state >= 3u ? 255u : 0u;
        HRS.acclaim = state == 4u ? 255u : 0u;
        card(PG_APPEAL, NONE);
        articles(PG_APPEAL, 0, HOURS_APPEALS);
        if (state == 1u || state == 2u) {
            for (uint8_t n = 0; n < 2u * HOURS_APPEALS; ++n)
                receipt(ACT_CURATE, n, 6u);
        }
    }
}

static void settings(void)
{
    opening(0x51a7u);
    for (uint8_t muted = 0; muted < 2u; ++muted) {
        R.muted = muted;
        for (uint8_t tips = 0; tips < 2u; ++tips) {
            R.tutor[0] = tips;
            card(PG_GUIDE, 0);
            articles(PG_TUTOR, 0, 8);
        }
    }
    R.turn = 65535u;
    assert(campaign_save() == OKAY);
    card(PG_GUIDE, 0);
    card(PG_RESTORE, 0);
    card(PG_FILE, 0);
    card(PG_RESTART, 0);
    card(PG_RESUME, 0);

    for (uint8_t active = 0; active < 2u; ++active) {
        R.ready = active;
        for (uint8_t review = 0; review < 2u; ++review)
            for (uint8_t id = 1u; id < TIP_COUNT; ++id) {
                memset(&U, 0, sizeof U);
                /* Include the automatic introductory, route-planning and
                 * current-station copy branches. The settings index covers
                 * the manual entry path independently. */
                U.page = PG_INTRO;
                U.ref = R.home;
                U.anchor = 0;
                tutorial_lesson(id, review);
                ++tutorial_cases;
                for (uint8_t y = 0; y < 18u; ++y)
                    if (measure(U.line[y]) > 142u)
                        audit_issue(BAD_TUTORIAL, y, measure(U.line[y]));
                if (U.invalid && U.invalid <= 18u)
                    audit_issue(BUILDER, U.invalid - 1u, strlen(U.line[U.invalid - 1u]));
            }
    }
}

static void extra_cards(void)
{
    appeals();
    settings();
}
