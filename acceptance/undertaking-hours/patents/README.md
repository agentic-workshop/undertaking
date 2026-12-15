# House of Hours patent book

The House has 24 disciplines across Engineering, Workings, Industry, Capital, Service and State. The first two foundations in a branch are independent through rank II. A foundation's ranks III, IV and V require the other foundation at I, II and III, respectively. Each of the two advanced disciplines requires its corresponding foundation at the same rank as the purchase. Prices increase by $9, $13, $17 and $21 after the opening price. Across the 120 purchases the campaign collects $5,520.

The fixture below makes all 120 rank purchases at exact cash. It checks the prerequisite and insufficient-cash refusals for the applicable purchases, the rank V cap, invalid IDs, and refusal while travelling. A purchase changes only its selected rank. The field action cannot buy an independent mine patent in this edition. The fixture combines legacy flags from two pits, projects the result into both archives and the active field, and checks the mask available when a new lease opens. It also checks College I/II migration to Metallurgy/Binding I and confirms that an existing higher engineering rank survives import.

```sh
cc -std=c99 -Wall -Wextra -Werror -pedantic -fpack-struct=1 \
  -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
  -Imine/src -Imine/campaign -Imine/house -Imine/build/campaign-trial \
  -o /private/tmp/hours-patent-test \
  acceptance/undertaking-hours/patents/patent_test.c \
  mine/campaign/hours/research.c mine/campaign/hours/science.c \
  mine/campaign/hours/engineering.c mine/src/sim_research.c
/private/tmp/hours-patent-test
```

Observed results on the host:

```text
PASS 120 purchases at exact cash, 5520 lifetime expense; all matched denials unchanged
PASS union from two legacy pits, old College studies, new lease and preserved higher rank
PASS six branch pages, 144 held states and 120 quote views are read-only
```

The host fixture uses stand-ins for the campaign payment, bank switch and event log. It runs the cartridge patent and field-cache sources. The [journal fixtures](../journal/) cover the on-disk import boundary, including the v4, v5 and v6 inputs. The [native patent replay](../science/README.md) signed eight purchases on the linked cartridge and reached Haulage V. The [engineering tests](../engineering/README.md) measure the field effects of the first four disciplines on running equipment.

The journal host suite passed with the final patent projection. It imported five v4–v6 journal fixtures and restored the full three-claim v7 journal and temporary bookmark. Classic and Trial preprocessing produced the same field research statements as the parent revision.
