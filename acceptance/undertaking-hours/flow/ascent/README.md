# ONO-202 · Mount Orra ascent planner

The House of Hours planner opens from the Council, the summit, the House and the Ash Chapel oath. Warden, Usurper and Ascendant tabs each have provisions, itinerary and resolve leaves. Before awakening the provisions list gives the possible supplies. After awakening it uses the current tolls and shows why the Queen’s Ascendant path reserves two Ichor. The Usurper itinerary shows two Tonics for a new oath and its trial, or one Tonic after the oath. [ONO-229 profession study](../../campaigns/README.md)

The estimate uses the ordinary travel quote from the current hex. It goes through the Council if election is pending, then through Ash Chapel if the Usurper still needs an oath. It counts one quarter each for election and oath, any bell they cross, and the two full trial shifts. Victory still needs time for the last answer. The review states when it assumes election on arrival and prices the route with current transport and no errands. The resolve leaf links each rite’s case and relic, along with the Still Clock, current leverage, Binding and Warding.

```sh
sh acceptance/undertaking-hours/flow/layout.sh acceptance/undertaking-hours/flow/ascent/check.c
```

The focused fixture uses the production controller, campaign and LCD row compositor. It compares every dormant route and leaf across all three Sleeper identities, checks post-awakening provisions and checks that B returns to the same selection after each detail. It also performs the Council–Chapel–Peak route from Dove Relay with all four starting quarters and tests the exact deadline boundary at Mount Orra.

The focused run measured 66 cards and 996 rows. The widest row measured 150 pixels and no ware marks were omitted. It checked 27 explicit help returns, two tab moves and 18 vertical moves with zero failures. The full compositor fixture measured 26,142 cards and 253,653 rows with zero layout failures, including the new planner.

For the legacy check, GBDK assembled `conclusion.c` from commit `3902f10` and from the current checkout into scratch with `-DMINE_BANKED_ROM -DMINE_HOUSE -DMINE_CAMPAIGN -Wf-bo26`. This was repeated with `-DMINE_TRIAL` for v6. The header paths were `mine/src`, `mine/campaign`, `mine/house` and the corresponding campaign build directory. Each before-and-after object pair compared byte-for-byte.

| Legacy object | SHA-256 |
| --- | --- |
| Undertaking v5 | `8396f96d6fc8ef8d147ee56547e4139e328de1f03de7004ec4c895d535caaf42` |
| Undertaking Trials v6 | `8e6d83781f393e6963bb532bd5e0f30fb51c9b8b3f44c53b7dae03028a04538b` |

The Hours sections compiled in scratch with `-DMINE_HOURS -DMINE_TRIAL` added to the same flags. The planner assembled to `0x1479` bytes in an isolated test bank, with SDCC warning 110 during optimization of the quarter calculation. Conclusion assembled to `0x2D30` bytes in bank 26. These tests cover host behavior, native object compilation and the changed legacy unit. Cartridge-wide and handheld observations are separate evidence.
