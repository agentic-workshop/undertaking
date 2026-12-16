# View ledger

The lineage column names the newest surviving implementation among the anchors for that row. It links to the corresponding source files. A shared renderer can be newer than the page content. The [audit guide](README.md) defines each layout and lineage label. Exact snapshot ranges and every supporting anchor are in [the inventory](inventory.json).

## Album IDs, in numeric order

| ID and player view | State | Layout | Lineage and source | Audit point |
| --- | --- | --- | --- | --- |
| `PG_NONE` · Empty album / exit sentinel | sentinel | none | Power Menu · [navigation.c](../../../mine/campaign/navigation.c), [reader.c](../../../mine/campaign/codex/reader/reader.c) | Shared zero signals album exit and reader exit. |
| `PG_RESUME` · Resume saved House | conditional | paper | Power Menu · [navigation.c](../../../mine/campaign/navigation.c) | Save on title changes the first route; B goes to Origin. |
| `PG_INTRO` · Deed handover | conditional | paper | Power Menu · [desk.c](../../../mine/campaign/desk.c), [tutor_pages.c](../../../mine/campaign/tutor_pages.c) | Full illustrated handover and automatic lesson can stack in first entry. |
| `PG_DESK` · Core | active | list | Review · [cabinet.c](../../../mine/campaign/hours/cabinet.c), [frame.c](../../../mine/campaign/menu/frame.c) | Go and the other tabs mix destinations and direct Mine commands; Guide overlaps Journal. |
| `PG_WORLD` · Region / railway plan | active | region | Power Menu · [land.c](../../../mine/campaign/land.c), [navigation.c](../../../mine/campaign/navigation.c) | A enters/reviews; A+B swaps lens; B drops the current petition anchor before ordinary Back. |
| `PG_RIDE` · Journey / Terms | conditional | journey | Review · [paper.c](../../../mine/campaign/menu/paper.c), [navigation.c](../../../mine/campaign/navigation.c) | Journey art survives when its route facts and actions fit; consents and Back use a different form. |
| `PG_TOWN` · Saint Orra street map / plan | active | city | Power Menu · [blocks.c](../../../mine/campaign/blocks.c), [navigation.c](../../../mine/campaign/navigation.c) | Map A depends on whether the House has arrived; A+B changes the map lens and leaves tab navigation to the D-pad. |
| `PG_WILD` · Wild site / visit | conditional | quarter | Git `9dfbb03` (2026-12-12) · [country.c](../../../mine/campaign/country.c) | In-person survey and trust routes use a remote-site card with a different sense of Here. |
| `PG_LAND` · Unowned mine / outpost | conditional | quarter | Git `1ae353b` (2026-12-15) · [land.c](../../../mine/campaign/land.c) | The world map and current location can lead to a deed or an already-working mine. |
| `PG_MINE` · Mine landing / mine management | active | list | Power Menu · [land.c](../../../mine/campaign/land.c), [field.c](../../../mine/campaign/hours/field.c) | Take command returns to field panels, while Mine works and the mine sheet use albums. |
| `PG_WORKS` · Mine works / cash transfers | active | list | Power Menu · [land.c](../../../mine/campaign/land.c) | House-to-mine and mine-to-House actions share a list with agreements and posts. |
| `PG_UPKEEP` · Service / Protection | conditional | list | Power Menu · [land.c](../../../mine/campaign/land.c) | Local repairs, patrols and permanent security live in adjacent but separate page families. |
| `PG_REPORT` · Holding statement | active | list | Clock · [statements.inc](../../../mine/campaign/hours/statements.inc) | Filed facts and links can resemble authorizing live work. |
| `PG_TITLES` · Holdings | active | list | Power Menu · [directory.c](../../../mine/campaign/directory.c) | Region/City tabs sit above address links. City also opens a live map from Core. |
| `PG_WATCH` · Working posts | conditional | list | Power Menu · [roster.c](../../../mine/campaign/hours/roster.c) | Working posts and Mine Crew are different ways to inspect assignments. |
| `PG_CALL` · Old call page | inactive | none | Power Menu · [navigation.c](../../../mine/campaign/navigation.c) | Dispatcher case remains, but the directory has no PG_CALL builder or active destination. |
| `PG_OFFICERS` · Company roster | active | list | Git `1ae353b` (2026-12-15) · [roster.c](../../../mine/campaign/hours/roster.c) | Company roster is distinct from intake and actual post assignment. |
| `PG_OFFICER` · Staff card / service details | conditional | portrait | Review · [frame.c](../../../mine/campaign/menu/frame.c) | Portrait changes size if the card has art; compare retained, available and dead profiles. |
| `PG_POST` · Staff posting | conditional | list | Power Menu · [roster.c](../../../mine/campaign/hours/roster.c) | A qualified staff member and a filled post are separate states; keep hire/assign language distinct. |
| `PG_BAG` · Warehouse / Raw / Products | active | list | Git `1ae353b` (2026-12-15) · [desk.c](../../../mine/campaign/desk.c), [scroll.c](../../../mine/campaign/hours/scroll.c) | Inventory rows are definitions; trade uses separate quantity controls. |
| `PG_SHIFT` · Shifts / Orders / Reports / Freight | active | list | Power Menu · [desk.c](../../../mine/campaign/desk.c) | Generic campaign order book, distinct from a real-time active mine shift. |
| `PG_BOOK` · Balance sheet | active | list | Git `1ae353b` (2026-12-15) · [desk.c](../../../mine/campaign/desk.c), [scroll.c](../../../mine/campaign/hours/scroll.c) | House account data and mine tills are presented as different scopes. |
| `PG_LETTERS` · Mail / dispatches | conditional | quarter | Review · [frame.c](../../../mine/campaign/menu/frame.c) | Opening clears unread indicators; report and travel links remain actionable. |
| `PG_GOAL` · Campaign objective | active | quarter | Review · [frame.c](../../../mine/campaign/menu/frame.c) | Art and objective link hierarchy differ from the map and victory papers. |
| `PG_GUIDE` · Journal / Guide / Options | active | list | Review · [settings.c](../../../mine/campaign/menu/settings.c) | Start opens this sibling of Core; parallel entry to Codex and Tutorials, with save/load in it. |
| `PG_HELP` · Legacy Controls & time | inactive | none | Power Menu · [desk.c](../../../mine/campaign/desk.c) | Help remains assigned and tab-described; Hours Journal uses menu_guide and links to Definitions instead. |
| `PG_FILE` · Save/bookmark receipt | conditional | paper | Clock · [navigation.c](../../../mine/campaign/navigation.c) | Confirmation of writing or bookmarking still uses a full paper screen. |
| `PG_NOTE` · Opening agreement | conditional | quarter | Review · [frame.c](../../../mine/campaign/menu/frame.c) | Agreement is a first-order document reached again through Pit/House accounts. |
| `PG_WARD` · Ward / property | conditional | list | Power Menu · [borough.c](../../../mine/campaign/borough.c) | Visiting a ward, surveying a lot, and reading a ward sheet open distinct pages. |
| `PG_MILL` · Workshop / Refine / Orders | conditional | workshop | Review · [frame.c](../../../mine/campaign/menu/frame.c) | Uses real fittings/production art and compact actions beneath it; inspect legibility of the narrower form. |
| `PG_COUNCIL` · City Council / Election / Offices | active | list | Power Menu · [borough.c](../../../mine/campaign/borough.c) | This gateway and the elected office/rules screens have related labels but different actions. |
| `PG_VOTES` · Ward votes / Support / Guard / Advances | active | list | Power Menu · [borough.c](../../../mine/campaign/borough.c) | Compare vote, defence and advance tabs, especially the recovery selection after a ward visit. |
| `PG_LAB` · College | active | list | Git `1ae353b` (2026-12-15) · [borough.c](../../../mine/campaign/borough.c) | College is a destination article/list; six research schools sit on another page. |
| `PG_RECIPES` · Workshop recipe pipes | active | recipe | Power Menu · [navigation.c](../../../mine/campaign/navigation.c) | Direction follows the dependency graph; A opens a definition. Preserve the graph and document controls. |
| `PG_MARKET` · Exchange / listed goods | active | list | Power Menu · [borough.c](../../../mine/campaign/borough.c) | Ordinary scrollable list hands off to a legacy ticket when a lot is opened. |
| `PG_GOOD` · Good / signed quantity ticket | conditional | ticket | Power Menu · [exchange.c](../../../mine/campaign/exchange.c), [navigation.c](../../../mine/campaign/navigation.c) | At mark 0 it is a compositor list. Ticket directions change amounts; signature requires fresh A. |
| `PG_FINANCE` · Letters of credit | active | list | Git `1ae353b` (2026-12-15) · [finance.inc](../../../mine/campaign/hours/finance.inc) | Credit institution links and existing liabilities share a page. |
| `PG_BANK` · Lady Vale / Exchange Bank | conditional | half | Review · [frame.c](../../../mine/campaign/menu/frame.c) | Audience artwork plus loan decisions must fit without moving the signature. |
| `PG_CLUB` · Mr Bell / Cinder Club | conditional | half | Review · [frame.c](../../../mine/campaign/menu/frame.c) | Audience composition is shared with Bank; offer details differ. |
| `PG_LOANS` · Loans and advances | active | list | Clock · [finance.inc](../../../mine/campaign/hours/finance.inc) | Debts vs advances distinguishes money owed from money lent; family ledger is reached separately. |
| `PG_NOTEBOOK` · Family loan ledger | conditional | list | Git `1ae353b` (2026-12-15) · [finance.inc](../../../mine/campaign/hours/finance.inc) | Unfiled and outstanding loans switch action/reading contents. |
| `PG_PATRON` · The Marquis | conditional | quarter | Review · [frame.c](../../../mine/campaign/menu/frame.c) | The Marquis exposes different terms from Bank and Club in the same audience family. |
| `PG_CHAPEL` · Ash Chapel | conditional | half | Review · [frame.c](../../../mine/campaign/menu/frame.c) | Refuge, warding and oath options depend on crisis and oath status. |
| `PG_MOUNT` · Mount Orra / Survey House | conditional | summit | Review · [frame.c](../../../mine/campaign/menu/frame.c) | Survey House and summit decisions share an ID; art is conditional on the builder. |
| `PG_OATH` · Pact / patron oath | conditional | quarter | Review · [frame.c](../../../mine/campaign/menu/frame.c) | Oath entry and confirmation are different forms with material consequences. |
| `PG_CLASH` · Summit rite / confrontation | conditional | paper | Clock · [conclusion.c](../../../mine/campaign/conclusion.c) | Focused choice changes its consequence preview; live navigation is gated by route. |
| `PG_END` · Ending / reckoning | conditional | paper | Power Menu · [navigation.c](../../../mine/campaign/navigation.c) | Ending restricts hub and Back behaviour; ending variants retain illustrations. |
| `PG_SCORE` · Closing accounting page | conditional | list | Git `1ae353b` (2026-12-15) · [conclusion.c](../../../mine/campaign/conclusion.c) | Victory path can move from illustrated reckoning into a separate score page. |
| `PG_RESTART` · Start another deed confirmation | conditional | paper | Power Menu · [navigation.c](../../../mine/campaign/navigation.c) | Destructive opening must reject stale or combined A and preserve explicit cancellation. |
| `PG_CONFIRM` · Review / Terms | conditional | form | Review · [navigation.inc](../../../mine/campaign/hours/navigation.inc), [paper.c](../../../mine/campaign/menu/paper.c) | Many builders feed one form. Distinguish explanatory Terms from the one signing row. |
| `PG_BAD` · Order returned / refusal | conditional | paper | Git `1ae353b` (2026-12-15) · [finance.inc](../../../mine/campaign/hours/finance.inc), [navigation.c](../../../mine/campaign/navigation.c) | Refusal bypasses the list compositor and can still offer subordinate links. |
| `PG_NEWS` · Order receipts / policy / visits / closing | conditional | paper | Power Menu · [navigation.c](../../../mine/campaign/navigation.c) | Receipt uses multiple builders and action-specific state; terminal closing and ordinary Back differ. |
| `PG_DEMAND` · Trade commission terms | conditional | paper | Git `1ae353b` (2026-12-15) · [finance.inc](../../../mine/campaign/hours/finance.inc) | Operation list looks like paperwork, then signs through the shared Review form. |
| `PG_PATHS` · Paths to victory | active | list | Git `1ae353b` (2026-12-15) · [conclusion.c](../../../mine/campaign/conclusion.c), [scroll.c](../../../mine/campaign/hours/scroll.c) | Three ambitions use tabs while the applied rite becomes its own encounter. |
| `PG_WOKE` · Crisis notice | conditional | paper | Power Menu · [navigation.c](../../../mine/campaign/navigation.c) | Event can interrupt ordinary navigation; one route to resume current place. |
| `PG_ORIGIN` · Choose a deed / seed / tutorial | active | paper | Git `3902f10` (2026-12-14) · [desk.c](../../../mine/campaign/desk.c), [navigation.c](../../../mine/campaign/navigation.c) | D-pad edits the selected seed digit; A uses surveyed-deed confirmation. |
| `PG_RESTORE` · Load / overwrite prompt | conditional | paper | Power Menu · [navigation.c](../../../mine/campaign/navigation.c) | Restore and replacement share a page number with different references and A guards. |
| `PG_PRIMER` · Old Primer destination opcode | redirect | reading | Review · [navigation.c](../../../mine/campaign/navigation.c) | Legacy links normalize to Definitions; the old page renderer stays unreachable in normal Hours navigation. |
| `PG_SOCKET` · Machinery fitting diagrams | conditional | socket | Review · [display.c](../../../mine/campaign/display.c) | Selection needs named diagram locations in the plate and in the fitting review. |
| `PG_CODEX` · Illustrated Codex | active | reader | Power Menu · [reader.c](../../../mine/campaign/codex/reader/reader.c), [glossary.c](../../../mine/campaign/hours/glossary.c) | Title opens a permission-limited reader; House opens the same index with a return stack. |
| `PG_BLOCK` · Civic property / block | conditional | list | Git `3902f10` (2026-12-14) · [blocks.c](../../../mine/campaign/blocks.c) | Quote and signed lease/improvement share civic data but enter a generic document. |
| `PG_PRECINCT` · Ward precinct / civic address | conditional | list | Git `3902f10` (2026-12-14) · [blocks.c](../../../mine/campaign/blocks.c) | Map lookup, terms and ward recovery are separate actions. |
| `PG_ADDRESSES` · Saint Orra directory | active | list | Git `3902f10` (2026-12-14) · [blocks.c](../../../mine/campaign/blocks.c) | Primary city directory rows locate the cursor; location cards offer other routes. |
| `PG_LINK` · Rail connection petition / routes / costs | conditional | form | Review · [paper.c](../../../mine/campaign/menu/paper.c) | Petition and Costs are documents; Routes can enter a modal route map with its own Back. |
| `PG_LINES` · Railway timetable / stations | active | list | Git `027c2a4` (2026-12-13) · [lines.c](../../../mine/campaign/lines.c) | Reference tabs hand off to marked locations and petition pages. |
| `PG_TUTOR` · Tutorial index | active | list | Power Menu · [tutorial.c](../../../mine/campaign/tutorial.c) | Tutorial review opens a lesson; toggling tips is a separate options action. |
| `PG_RANGE` · Outlying stations | conditional | list | Git `1622fe9` (2026-12-13) · [range.c](../../../mine/campaign/range.c) | Local charters and road information depend on the current region hex. |
| `PG_ROLL` · Service charters | conditional | list | Git `1ae353b` (2026-12-15) · [range.c](../../../mine/campaign/range.c), [scroll.c](../../../mine/campaign/hours/scroll.c) | Freight, Baths, Timber and Glass tabs link to location-specific contracts. |
| `PG_SERVICE` · Country service / charter | conditional | quarter | Review · [frame.c](../../../mine/campaign/menu/frame.c) | Visiting the service and signing a service contract go through separate pages. |
| `PG_PRIVILEGE` · Civic privileges | conditional | list | Git `1622fe9` (2026-12-13) · [blocks.c](../../../mine/campaign/blocks.c) | Directory versus a chosen owner benefit shares the same page number. |
| `PG_TENDERS` · Freight tenders | conditional | list | Power Menu · [waybill.c](../../../mine/campaign/waybill.c) | Current/Next identify two market schedules. |
| `PG_WAYBILL` · Consignment offer / terms | conditional | list | Power Menu · [waybill.c](../../../mine/campaign/waybill.c) | Accept and sponsor hand off to Review, with an independent Freight receipt. |
| `PG_FREIGHT` · Freight receipt | conditional | paper | Power Menu · [waybill.c](../../../mine/campaign/waybill.c), [navigation.c](../../../mine/campaign/navigation.c) | Another raw paperwork branch, with no common tab/list chrome. |
| `PG_TRACE` · Route trace map | conditional | region | Clock · [atlas.c](../../../mine/campaign/atlas.c) | D-pad/A progress through route stops; B restores focus, layer and anchor from the invoking context. |
| `PG_APPROACH` · Approach / city approach choices | conditional | quarter | Review · [frame.c](../../../mine/campaign/menu/frame.c) | Remote city arrival route differs from arriving at an in-person lot. |
| `PG_TERMS` · Surveyors’ trial terms | inactive | none | Git `3902f10` (2026-12-14) · [terms.inc](../../../mine/campaign/trial/terms.inc), [navigation.c](../../../mine/campaign/navigation.c) | Non-Hours trial only. Hours uses the same build flag for campaign mechanics without this UI. |
| `PG_CLAUSE` · Surveyors clause ID → PG_OVERVIEW | reused | quarter | Review · [settings.c](../../../mine/campaign/menu/settings.c), [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) | The Surveyors clause number now opens a Saint Orra overview in Hours. |
| `PG_CABINET` · House / Accounts / Politics | active | list | Power Menu · [cabinet.c](../../../mine/campaign/hours/cabinet.c) | Core Go opens this secondary three-tab hub. |
| `PG_CANDIDATES` · Hiring hall / Mine / Rail / Ward / Portraits | active | hiring | Review · [frame.c](../../../mine/campaign/menu/frame.c) | Portraits use whole ten-row plates, other tabs open as full action lists. |
| `PG_CANDIDATE` · Candidate interview | conditional | half | Review · [frame.c](../../../mine/campaign/menu/frame.c) | Interview uses compact responses if the density of the illustration demands them. |
| `PG_OFFICE` · House rules / named office posting | conditional | list | Power Menu · [roster.c](../../../mine/campaign/hours/roster.c) | No reference opens code articles, reference opens roster office; related title hides differing controls. |
| `PG_FACTIONS` · Reputation register | active | list | Git `1ae353b` (2026-12-15) · [factions.c](../../../mine/campaign/hours/factions.c) | Families vs Institutions lists take you to individual terms. |
| `PG_FACTION` · Faction terms / record | conditional | list | Clock · [factions.c](../../../mine/campaign/hours/factions.c) | Terms are commitments; record is a reading card. |
| `PG_HOURS_MARKET` · Market forecast / rates | active | list | Power Menu · [market.c](../../../mine/campaign/hours/market.c) | Independent information view beside the operational Exchange list. |
| `PG_PLANS` · Mine plans / survey | conditional | list | Power Menu · [plans.c](../../../mine/campaign/hours/plans.c) | Work order selection and remote survey quote can use the same title as executed work. |
| `PG_CREWS` · Crew / Stations | conditional | quarter | Review · [frame.c](../../../mine/campaign/menu/frame.c) | Field drill link enters at a particular post, while mine book opens a crew overview. |
| `PG_CASES` · Casebook | active | list | Power Menu · [casebook.c](../../../mine/campaign/hours/casebook.c) | Three testimony families and Petitions are distinct from the heirloom asset list. |
| `PG_CASE` · Individual case, dossier and deposition | conditional | quarter | Power Menu · [casebook.c](../../../mine/campaign/hours/casebook.c) | Record, verdict stage and real action should have discernible footing across leaves. |
| `PG_TREASURY` · Heirlooms | active | list | Git `1ae353b` (2026-12-15) · [treasury.c](../../../mine/campaign/hours/treasury.c), [casebook.c](../../../mine/campaign/hours/casebook.c) | Shares Casebook tab names while listing property and relic holdings. |
| `PG_MANUAL` · Definitions and inline articles | active | reader | Power Menu · [glossary.c](../../../mine/campaign/hours/glossary.c), [orders.c](../../../mine/campaign/menu/orders.c) | Index is a list with sections, an opened term is a reader. Live creatures route through here. |
| `PG_SHEET` · House / owner / property / crew sheets | active | list | Git `1ae353b` (2026-12-15) · [sheets.c](../../../mine/campaign/hours/sheets.c) | One ID spans ref-dependent tabs and actions. Audit State/Work/Risk/Orders and article links per scope. |
| `PG_RISK` · Forecast / Defences | conditional | list | Power Menu · [watch.c](../../../mine/campaign/hours/watch.c) | Risk percentages and actual countermeasure orders must stay identifiable. |
| `PG_TRAINING` · Service record / training | conditional | list | Git `1ae353b` (2026-12-15) · [training.c](../../../mine/campaign/hours/training.c) | Credentials, rank effects and a purchase can appear together. |
| `PG_SECURITY` · Permanent works / Gear | conditional | list | Clock · [security.c](../../../mine/campaign/hours/security.c) | Second route near Service and Protection. Risk evidence is on a different view. |
| `PG_SCIENCE` · Six research schools | active | list | Git `1ae353b` (2026-12-15) · [science.c](../../../mine/campaign/hours/science.c) | Tabs traverse six disciplines; level, effect and quote are separate. |
| `PG_TECHNIQUE` · Individual technique | conditional | list | Git `1ae353b` (2026-12-15) · [science.c](../../../mine/campaign/hours/science.c) | Research schools lead to study/effect detail under a separate controller from field construction. |
| `PG_HOURS_REVIEW` · Former Hours Review ID → PG_LESSON | reused | reader | Power Menu · [tutor_pages.c](../../../mine/campaign/tutor_pages.c), [glossary.c](../../../mine/campaign/hours/glossary.c) | Quill lesson occupies the ID. Actual reviews use PG_CONFIRM. |
| `PG_HOURS_RECEIPT` · Former Receipt ID, declared PG_CREATURE alias | reserved | none | Power Menu · [layout.h](../../../mine/campaign/menu/layout.h), [field.c](../../../mine/campaign/hours/field.c) | No native PG_CREATURE dispatch or builder. Live creatures use PG_MANUAL and regular order receipts use PG_NEWS. |
| `PG_SUPPLY` · Coal bunker / Standing bid | conditional | list | Clock · [fuel.c](../../../mine/campaign/hours/fuel.c) | Coal price, supplier and actual purchase need clear affordances distinct from warehouse data. |
| `PG_ORDERS` · Filed work orders | conditional | quarter | Review · [frame.c](../../../mine/campaign/menu/frame.c) | Filed order record and drafting a new plan are different routes. |
| `PG_HOURS_DISPATCH` · Tactical orders / Drills | conditional | list | Git `1ae353b` (2026-12-15) · [tactics.c](../../../mine/campaign/hours/tactics.c) | This steward book differs from the live mine’s Select palette and guard/research actions. |
| `PG_RELIC` · Relic detail | conditional | quarter | Review · [frame.c](../../../mine/campaign/menu/frame.c) | Treasury item cards pair lore with consequences. |
| `PG_PORT` · Freight office / routes | conditional | list | Power Menu · [regional.c](../../../mine/campaign/hours/regional.c) | Regional rates and routes live apart from Tenders and accepted waybills. |
| `PG_APPEAL` · Court of Appeal / case hearing | conditional | list | Power Menu · [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) | Gaols/Heights or Witness/Ruling depend on reference; summit automatically opens Heights. |
| `PG_TOTAL` · Page-count sentinel | sentinel | none | Git `3902f10` (2026-12-14) · [album.h](../../../mine/campaign/album.h) | Keep page codes, commands and orders disjoint. |
| `PG_SETTINGS` · Power Menu’s layout selector | retired | none | Review · [settings.c](../../../mine/campaign/menu/settings.c) | 49d1a0f7 used PG_TERMS for Quarter/Half/Full. The review ROM removes the route, painter and metadata preference. |
| `PG_OVERVIEW` · Saint Orra overview alias | alias | quarter | Review · [settings.c](../../../mine/campaign/menu/settings.c) | Same numeric value as PG_CLAUSE. Displayed as Overview by trace tools. |
| `PG_LESSON` · Quill tutorial lesson alias | alias | reader | Power Menu · [layout.h](../../../mine/campaign/menu/layout.h), [tutor_pages.c](../../../mine/campaign/tutor_pages.c) | Same numeric value as PG_HOURS_REVIEW. Invoked from tutorials and the field opening. |
| `PG_CREATURE` · Unused creature alias | reserved | none | Power Menu · [layout.h](../../../mine/campaign/menu/layout.h), [field.c](../../../mine/campaign/hours/field.c) | Same numeric value as PG_HOURS_RECEIPT. A named living creature opens a Definitions reference. |

## Title, opening and mine

| ID and player view | State | Layout | Lineage and source | Audit point |
| --- | --- | --- | --- | --- |
| `TITLE` · Undertaking cover / build label | active | cover | Review · [title.mjs](../../../mine/campaign/art/title.mjs), [build-number.mjs](../../../mine/campaign/hours/build-number.mjs) | D-pad changes the two cover choices and A/Start opens the selection. Cover has a separate art renderer and pads. |
| `OPENING_LESSON` · Quill’s first shift / pre-House tutorial plates | conditional | reader | Power Menu · [reader.c](../../../mine/campaign/codex/reader/reader.c), [tutor_pages.c](../../../mine/campaign/tutor_pages.c) | Same reading system in a separate loop; Start controls dismissal, and pre-repair Core is gated. |
| `OPENING_LIFT` · Opening lift / street handoff | active | field | Power Menu · [ui.c](../../../mine/src/ui.c), [reader.c](../../../mine/campaign/codex/reader/reader.c) | Early street/shaft and repair run precede company menus and field excursions. |
| `MINE_INTERACTION_FIELD` · Live reticle at 1× and 3× | active | field | Power Menu · [ui.c](../../../mine/src/ui.c) | D-pad moves target; A opens site actions; A+B changes lens. B from working field opens Mine books while album B has a hold contract. |
| `MINE_1X_HUD` · Overview: elapsed quarter, cash, expenses and alarms | active | field | Power Menu · [shift_dial.c](../../../mine/campaign/hours/shift_dial.c), [hud.c](../../../mine/src/hud.c) | Pair with 3×, especially cash bracket and edge meter position when panning. |
| `MINE_3X_HUD` · Detail: elapsed quarter, cash, expenses and alarms | active | field | Power Menu · [shift_dial.c](../../../mine/campaign/hours/shift_dial.c), [hud.c](../../../mine/src/hud.c) | Meter art and presentation are lens-specific while economics and pause time are shared. |
| `MINE_INTERACTION_CONTEXT` · Reticle site action palette at both scales | active | field | Power Menu · [ui.c](../../../mine/src/ui.c) | Tile-sensitive row list wraps, shows denial colour and opens Build/Info/repair. It uses a bottom overlay beside the reticle. |
| `MINE_INTERACTION_BUILD` · Build list at both scales | conditional | field | Power Menu · [ui.c](../../../mine/src/ui.c) | Placement denial stays in the palette. Build has a separate confirmation despite the same action verb. |
| `MINE_INTERACTION_RESEARCH` · Standalone research palette | inactive | none | Power Menu · [ui.c](../../../mine/src/ui.c) | Hours excludes this handler and opens the House patent book instead. |
| `MINE_INTERACTION_INSPECT` · Info and live creature target picker at both scales | conditional | field | Power Menu · [ui.c](../../../mine/src/ui.c), [field.c](../../../mine/campaign/hours/field.c) | A can switch candidate, open a journal article, or visit a vacant station. Ground and a sole creature differ. |
| `MINE_INTERACTION_STATUS` · Live Mine status and first-load receipt | conditional | field | Power Menu · [ui.c](../../../mine/src/ui.c) | Left/Right change status pages and A may open a book, while list order rows use Up/Down. |
| `MINE_INTERACTION_CONFIRM_BUILD` · Build quote and approval | conditional | field | Power Menu · [ui.c](../../../mine/src/ui.c) | Price and local denial appear in the overlay; an affordability guard can insert the warning. |
| `MINE_INTERACTION_CONFIRM_RESEARCH` · Standalone research confirmation | inactive | none | Power Menu · [ui.c](../../../mine/src/ui.c) | Excluded in Hours along with the old research screen; actual research uses PG_CONFIRM. |
| `MINE_INTERACTION_CONFIRM_REPAIR` · Repair quote and approval | conditional | field | Power Menu · [ui.c](../../../mine/src/ui.c) | Repair footage and credit/permanent damage must preserve fresh single-A safeguards. |
| `MINE_INTERACTION_DISPATCH` · Mine Office / commands at both scales | active | field | Power Menu · [ui.c](../../../mine/src/ui.c), [cabinet.c](../../../mine/campaign/hours/cabinet.c) | Working Select opens Core. Core’s Mine commands opens the overlay; before the deed, Select opens the restricted four-option palette. |
| `MINE_INTERACTION_CONFIRM_SITE` · Sink / tunnel / retire site action confirmation | conditional | field | Power Menu · [ui.c](../../../mine/src/ui.c) | Tunnel, retirement and site prices stay under the reticle with varying row count. |
| `MINE_PAUSE` · Shift paused / resume, journal, Codex | active | field | Power Menu · [ui.c](../../../mine/src/ui.c) | B/Start resumes; Select opens Core in a working pit; opening pit has earlier restrictions. |
| `MINE_NEW_DEED` · Early field seed editor and restart confirmation | conditional | field | Power Menu · [ui.c](../../../mine/src/ui.c) | Early field path has its own seed syntax, apart from campaign Origin/Restart. |
| `MINE_WARNING` · Payroll / empty-till warning | conditional | field | Power Menu · [warning.c](../../../mine/campaign/menu/warning.c), [ui.c](../../../mine/src/ui.c) | Confirming this safety fork uses Cancel/Spend focus and retains the preceding quote. |
| `MINE_RECOVERY` · Detail fallback / build notice | conditional | field | Power Menu · [ui.c](../../../mine/src/ui.c) | Messages are transient overlay states; preserve target and reading time when returning to 1×. |
| `MINE_ACTORS` · Animated equipment, encounters and speech at both scales | conditional | field | Power Menu · [speech.c](../../../mine/campaign/menu/speech.c), [voices.c](../../../mine/campaign/menu/voices.c) | Action overlay and the field’s speech/equipment cannot claim the same pixels or resume event. |

## Navigation and input

| ID and player view | State | Layout | Lineage and source | Audit point |
| --- | --- | --- | --- | --- |
| `NAV_ENTRY` · Album entry / field return | active | control | Power Menu · [navigation.c](../../../mine/campaign/navigation.c), [field.c](../../../mine/campaign/hours/field.c) | Journal, map and mine return preserve live place and lens. Opening and terminal cases gate hubs. |
| `NAV_COMMON` · Select Core / Start Journal | active | control | Power Menu · [navigation.c](../../../mine/campaign/navigation.c), [ui.c](../../../mine/src/ui.c) | System-wide destinations enter from different handlers in field, reader, opening and album. |
| `NAV_BACK` · Short B, held B and hub bookmarks | active | control | Power Menu · [navigation.c](../../../mine/campaign/navigation.c), [trail.c](../../../mine/campaign/menu/trail.c) | Album delays B until release, with live return after 30 frames. Field B dispatches immediately. |
| `NAV_INPUT` · Contact queue, repeat and stale-A guards | active | control | Review · [input.c](../../../mine/campaign/menu/input.c), [navigation.c](../../../mine/campaign/navigation.c) | Album uses VBlank contacts, accepts only fresh A for signing; compare with field toggle and target input. |
| `NAV_OPS` · Pages, commands and economic orders | active | control | Review · [navigation.c](../../../mine/campaign/navigation.c) | Distinguish page jump, direct action, review and fresh signature, including reused command IDs. |
| `NAV_TRAVEL` · Map A, A+B and route/plot inputs | active | control | Review · [navigation.c](../../../mine/campaign/navigation.c) | Same chord means terrain/plan on maps, scale in the mine; B first unwinds a station anchor or trace. |
| `NAV_TABS` · Tabs and vertical leaves | active | control | Power Menu · [navigation.inc](../../../mine/campaign/hours/navigation.inc), [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) | Left/Right selects a subject. Up/Down advances order focus or leaves. Scope-dependent and inherited tabs share one painter. |
| `NAV_LIST` · Action focus, scrolling and inline facts | active | control | Review · [orders.c](../../../mine/campaign/menu/orders.c), [paint.c](../../../mine/campaign/menu/paint.c) | Button, [i] preview, reading term and separate Terms tab still differ in what A performs. |
| `NAV_READER` · Library, Definitions and tutorial links | active | control | Power Menu · [navigation.c](../../../mine/campaign/navigation.c), [glossary.c](../../../mine/campaign/hours/glossary.c) | A follows the selected linked term; informational arrows and reticle use a different visual grammar from lists. |
| `NAV_RAW` · Uncomposited papers, diagrams and maps | active | control | Review · [display.c](../../../mine/campaign/display.c) | Keep diagram anchors, paper focus and mapping data when unifying visual conventions. |
| `NAV_FORMS` · Reviews, irreversible orders and Exchange tickets | active | control | Review · [paper.c](../../../mine/campaign/menu/paper.c), [navigation.c](../../../mine/campaign/navigation.c) | Rendered state and signing rules span compositor, raw ticket and live warning. |
| `NAV_SAVE` · Save, replace, load and close receipt | active | control | Review · [navigation.c](../../../mine/campaign/navigation.c), [journal.c](../../../mine/campaign/journal.c) | Maintain the v7 journal and two rotating records; control context matters when restoring. |

## Subject tabs

Left/Right changes a subject strip. An empty variant indicates an applicable reference with one subject, so the renderer omits the strip. The Codex and Quill lessons page vertically and have no subject tabs.

| Page ID | Tab labels | Definition |
| --- | --- | --- |
| `PG_APPEAL` | Gaols, Heights / Witness, Ruling | [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) |
| `PG_BAG` | Raw, Products | [scroll.c](../../../mine/campaign/hours/scroll.c) |
| `PG_BOOK` | House, Influence, Industry | [scroll.c](../../../mine/campaign/hours/scroll.c) |
| `PG_CABINET` | House, Accounts, Politics | [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) |
| `PG_CANDIDATES` | Mine, Rail, Ward, Portraits | [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) |
| `PG_CASES` | Bell, Stag, Moth, Petitions | [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) |
| `PG_CONFIRM` | Review, Terms | [paper.c](../../../mine/campaign/menu/paper.c) |
| `PG_COUNCIL` | Election, Offices | [scroll.c](../../../mine/campaign/hours/scroll.c) |
| `PG_CREWS` | Crew, Stations | [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) |
| `PG_DESK` | Go, Staff, Work, Trade, Guide | [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) |
| `PG_FACTION` | Terms, Record | [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) |
| `PG_FACTIONS` | Families, Institutions | [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) |
| `PG_GUIDE` | Guide, Options | [scroll.c](../../../mine/campaign/hours/scroll.c) |
| `PG_HELP` | Books, Mine, Away (inactive in Hours) | [scroll.c](../../../mine/campaign/hours/scroll.c) |
| `PG_HOURS_DISPATCH` | Orders, Drills | [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) |
| `PG_HOURS_MARKET` | Forecast, Rates | [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) |
| `PG_LINES` | Timetable, Stations | [scroll.c](../../../mine/campaign/hours/scroll.c) |
| `PG_LINK` | Petition, Routes, Costs | [scroll.c](../../../mine/campaign/hours/scroll.c) |
| `PG_LOANS` | Debts, Advances | [scroll.c](../../../mine/campaign/hours/scroll.c) |
| `PG_MANUAL` | A-E, F-L, M-R, S-Z / No strip | [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) |
| `PG_MILL` | Refine, Orders | [scroll.c](../../../mine/campaign/hours/scroll.c) |
| `PG_OFFICE` | Foundry, Wards, Moor, Watch / No strip | [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) |
| `PG_PATHS` | Warden, Usurper, Ascendant | [scroll.c](../../../mine/campaign/hours/scroll.c) |
| `PG_REPORT` | Accounts, Steward | [scroll.c](../../../mine/campaign/hours/scroll.c) |
| `PG_RIDE` | Journey, Terms | [paper.c](../../../mine/campaign/menu/paper.c) |
| `PG_RISK` | Forecast, Defences | [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) |
| `PG_ROLL` | Freight, Baths, Timber, Glass | [scroll.c](../../../mine/campaign/hours/scroll.c) |
| `PG_SCIENCE` | Eng, Wks, Ind, Cap, Svc, State | [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) |
| `PG_SECURITY` | Permanent works, Gear | [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) |
| `PG_SHEET` | State, Work, Risk, Orders / No strip | [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) |
| `PG_SHIFT` | Orders, Reports, Freight | [scroll.c](../../../mine/campaign/hours/scroll.c) |
| `PG_SUPPLY` | Bunker, Standing bid | [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) |
| `PG_TENDERS` | Current, Next | [scroll.c](../../../mine/campaign/hours/scroll.c) |
| `PG_TITLES` | Region, City | [scroll.c](../../../mine/campaign/hours/scroll.c) |
| `PG_TREASURY` | Bell, Stag, Moth, Petitions | [hours_pages.c](../../../mine/campaign/hours/hours_pages.c) |
| `PG_UPKEEP` | Service, Protection | [scroll.c](../../../mine/campaign/hours/scroll.c) |
| `PG_VOTES` | Support, Guard, Advances | [scroll.c](../../../mine/campaign/hours/scroll.c) |
| `PG_WAYBILL` | Offer, Terms | [scroll.c](../../../mine/campaign/hours/scroll.c) |
