#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "campaign.h"

Realm realm;

int main(int argc,char **argv)
{
    assert(argc==2);
    for (uint8_t family=0;family<8u;++family) {
        memset(&R,0,sizeof R);
        R.dynasty[0]=family;
        uint8_t face=34u+family;
        assert(campaign_lending_quote(0)==face);
        R.loan_terms=1u;
        assert(campaign_lending_quote(0)==22u);
        R.site[DISTRICT].known.units=1u;
        assert(campaign_lending_quote(0)==face);
        R.site[DISTRICT].known.fault=RUIN;
        assert(campaign_lending_quote(0)==22u);
        R.site[HOME_PIT].known.units=1u;
        assert(campaign_lending_quote(0)==face);
        R.site[HOME_PIT].known.fault=BELT;
        assert(campaign_lending_quote(0)==22u);
    }
    printf("%s | all eight family first and backed rates, failed output and idle output unchanged\n",argv[1]);
    return 0;
}
