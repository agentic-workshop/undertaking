"""Source inventory for the Undertaking (MINE_TRIAL + MINE_HOURS) controller."""
import re
from collections import defaultdict
from hashlib import sha256

FAMILIES = {
    "lifecycle": "NONE RESUME INTRO END SCORE RESTART ORIGIN RESTORE FILE",
    "hubs": "DESK CABINET BOOK GOAL GUIDE TUTOR PICK_PIT",
    "maps": "WORLD TOWN RECIPES TRACE",
    "addresses": "REGION OVERVIEW BLOCK PRECINCT ADDRESSES PRIVILEGE APPROACH",
    "travel": "RIDE WILD RANGE PATHS",
    "property": "LAND TITLES MINE WORKS REPORT CREWS SUPPLY PLANS ORDERS UPKEEP RISK SHEET SECURITY NOTE",
    "staff": "OFFICERS OFFICER CANDIDATES CANDIDATE OFFICE POST WATCH TRAINING",
    "civic": "WARD COUNCIL VOTES FACTIONS FACTION APPEAL PATRON",
    "trade": "BAG MILL MARKET HOURS_MARKET GOOD TENDERS WAYBILL FREIGHT PORT",
    "money": "FINANCE BANK CLUB LOANS NOTEBOOK DEMAND",
    "rail": "STATION LINK LINES ROLL SERVICE",
    "research": "LAB SCIENCE TECHNIQUE SOCKET",
    "reader": "CODEX MANUAL PRIMER LESSON",
    "story": "CHAPEL MOUNT OATH CLASH WOKE CASES CASE TREASURY WELL RELIC",
    "dispatch": "SHIFT LETTERS HOURS_DISPATCH NEWS",
    "orders": "CONFIRM BAD",
}
SPECIAL = {
    "TITLE": ("lifecycle", "mine/house/house.h", "Cold title and edition entry."),
    "OPENING": ("opening", "mine/campaign/menu/prologue.c", "Opening story, choices and borrowed Album."),
    "OPENING_STREET": ("opening", "mine/campaign/menu/overture.c", "Opening street survey and temporary Album."),
    "FIELD": ("field", "mine/campaign/hours/field.c", "Live mine and reticle. Stop at entry to the field controller."),
    "FIELD_COMMAND": ("field", "mine/campaign/hours/field.c", "The context-sensitive mine command panel."),
    "FIELD_INFO": ("field", "mine/src/ui.h", "Field inspection, with distinct reticle and lens."),
    "FIELD_BUILD": ("field", "mine/src/ui.h", "Construction palette, quantity and confirmation."),
    "FIELD_PAUSE": ("field", "mine/src/ui.h", "Field pause, settings, return and exit."),
    "OPENING_LEDGER": ("opening", "mine/campaign/menu/prologue.c", "Opening clerk, loan offers and supplier decision."),
}
BOUNDARIES = {
    "NONE": ("sentinel", "Album inactive or yielded to a different controller."),
    "PRIMER": ("redirect", "Opening PG_PRIMER rewrites opcode and reference to MANUAL via menu_primer()."),
    "CODEX": ("reader", "Codex reader is a separate domain with a dedicated inventory and reader audit."),
    "MANUAL": ("reader", "Index and definitions, with nested bookmark restoration."),
    "LESSON": ("reader", "Automatic and explicit lessons. Historical graph ran with automatic tips off."),
    "RESUME": ("setup", "Journal resumption is part of the checkpoint setup route."),
    "INTRO": ("opening", "First mine or House arrival. Requires eligible opening progress."),
    "ORIGIN": ("commit", "New deed and seed. Stops before a fresh campaign is signed."),
    "END": ("terminal", "Ending ledger and post-ending navigation require a finished campaign."),
    "SCORE": ("terminal", "Scorecard after the ending."),
    "CLASH": ("terminal", "Rite requires an ending-specific journal."),
    "WOKE": ("campaign", "Crisis announcement follows eligible time and game actions."),
    "NEWS": ("commit", "Receipt requires the action or campaign event whose state it records."),
    "FILE": ("commit", "Save receipt requires writing a game journal."),
    "BAD": ("commit", "Requires an order to be refused under the current guard."),
    "OATH": ("campaign", "Offer requires the relevant place, goods and progression."),
    "FREIGHT": ("conditional", "Signed invoice, consignment or related transaction can open this document."),
    "LAND": ("conditional", "The local holding route depends on ownership and physical location."),
    "WILD": ("conditional", "Country inspection or a travel arrival requires an eligible regional cell."),
    "RANGE": ("conditional", "Range survey or a travel arrival requires a remote regional cell."),
    "CHAPEL": ("conditional", "Full chapel actions require a chapel arrival or eligible local inspection."),
    "MOUNT": ("conditional", "Summit hearings and rite require Mount Orra arrival and progression."),
}
MAPS = {"WORLD", "TOWN", "RECIPES", "TRACE"}
QUOTES = {"CONFIRM", "RIDE", "LINK", "GOOD"}
READERS = {"MANUAL", "CODEX", "LESSON", "PRIMER"}
TERMINALS = {"END", "CLASH", "SCORE"}
ALIASES = {"TERMS": "REGION", "CLAUSE": "OVERVIEW", "HOURS_RECEIPT": "WELL",
           "CALL": "STATION", "HELP": "PICK_PIT", "HOURS_REVIEW": "LESSON"}
REGIONAL_PLACES = "MINE WORKS UPKEEP REPORT LAND RISK SECURITY CREWS PLANS SUPPLY ORDERS".split()
REFERENCE_DOMAINS = {
    **dict.fromkeys(REGIONAL_PLACES, "holding"),
    **dict.fromkeys("OFFICER WATCH TRAINING HOURS_DISPATCH".split(), "officer"),
    "POST": "appointment", "SHEET": "sheet subject",
    "CANDIDATE": "candidate", "OFFICE": "office", "WARD": "ward",
    "GOOD": "commodity", "RECIPES": "commodity", "CASE": "case",
    "TECHNIQUE": "patent", "REGION": "region cell", "OVERVIEW": "city cell",
    "BLOCK": "city cell", "PRECINCT": "ward", "LINK": "rail pair",
    "LINES": "station", "TRACE": "rail pair",
}
ADJACENT_MACHINES = {"MINE_FSM_MODE", "MINE_FSM_INTERACTION", "MINE_FSM_PANEL"}


def normalize(page):
    page = page.removeprefix("PG_")
    return ALIASES.get(page, page)


def native_enum(header, name, prefix):
    body = re.search(rf"enum {name}\s*{{(.*?)}};", header.read_text(), re.S)[1]
    # Both feature flags are set for Undertaking. This enum only has positive
    # #ifdef blocks. Fail if a future directive would change that assumption.
    directives = re.findall(r"^#(.*)$", body, re.M)
    permitted = {"ifdef MINE_TRIAL", "ifdef MINE_HOURS", "endif"}
    if set(directives) - permitted or "=" in body:
        raise ValueError(f"Update the Undertaking {name} enum reader.")
    return re.findall(rf"\b{prefix}[A-Z0-9_]+\b", body)


def action_codes(source_root):
    actions = native_enum(source_root / "mine/campaign/campaign.h", "Actions", "ACT_")
    return {action: code for code, action in enumerate(actions)}


def menu_choice_icons(source_root):
    source = (source_root / "mine/campaign/menu/icons.h").read_text()
    icons = {}
    for cases, icon in re.findall(r"((?:case\s+\w+:\s*)+)return\s+(MI_\w+)\s*;", source):
        for command in re.findall(r"case\s+(\w+):", cases):
            icons[normalize(command)] = icon
    for command, name in (("REVIEW", "OP_REVIEW"), ("ACTION", "OP_ACTION")):
        icons[command] = re.search(rf"if \(op>={name}\) return (MI_\w+);", source)[1]
    icons["default"] = re.search(r"default:\s*return (MI_\w+);", source)[1]
    return icons


def inventory(source_root):
    campaign = source_root / "mine/campaign"
    header = campaign / "album.h"
    raw_pages = [page.removeprefix("PG_") for page in native_enum(header, "Page", "PG_")]
    if raw_pages.pop() != "TOTAL":
        raise ValueError("Album enum requires its exclusive PG_TOTAL sentinel.")
    expected_aliases = {new: old for old, new in ALIASES.items()}
    layout = campaign / "menu/layout.h"
    aliases = dict(re.findall(r"^#define PG_(\w+) PG_(\w+)$", layout.read_text(), re.M))
    if aliases != expected_aliases:
        raise ValueError(f"Update the source alias inventory for {aliases!r}.")
    families = {name: family for family, pages in FAMILIES.items() for name in pages.split()}
    if set(map(normalize, raw_pages)) != set(families):
        raise ValueError("Classify the complete Album enum: "
                         + repr(set(map(normalize, raw_pages)) ^ set(families)))

    references = defaultdict(set)
    # Lexical index, including older #if branches. It is useful for following
    # builders and declared destinations, but cannot prove a guarded link.
    paths = (path for pattern in ("*.c", "*/*.c", "*/*/*.c", "*.inc", "*/*.inc", "*/*/*.inc")
             for path in campaign.glob(pattern))
    for path in sorted(paths):
        if path.stem.endswith("_test"):
            continue
        name = str(path.relative_to(source_root))
        for number, line in enumerate(path.read_text().splitlines(), 1):
            for page in re.findall(r"\bPG_([A-Z0-9_]+)\b", line):
                # Keep compact, auditable dispatch references instead of
                # indexing every incidental mention of a page.
                if re.search(r"\b(?:case|option\(|review\(|action\(|push\(|root\(|jump\()", line):
                    references[normalize(page)].add((name, number))

    rows = []
    for opcode, raw in enumerate(raw_pages):
        page = normalize(raw)
        disposition, reason = BOUNDARIES.get(page, ("menu", "Active Album page in Undertaking."))
        rows.append(dict(page=page, opcode=opcode, canonical=page, raw_page=raw,
                         aliases=[raw] if raw != page else [], family=families[page],
                         disposition=disposition, boundary=reason,
                         domain=REFERENCE_DOMAINS.get(page, "page-specific"),
                         source="mine/campaign/album.h",
                         alias_source="mine/campaign/menu/layout.h" if raw != page else None,
                         source_references=[dict(path=name, line=line)
                                            for name, line in sorted(references[page])]))
    for page, (family, source, reason) in SPECIAL.items():
        rows.append(dict(page=page, opcode=None, canonical=page, raw_page=None,
                         aliases=[], family=family, disposition="external",
                         boundary=reason, domain=family, source=source, alias_source=None,
                         source_references=[]))
    return rows


def controller_declarations(source_root):
    """Inventory adjacent domains without claiming native Album reachability."""
    opening = "mine/house/house.h"
    opening_text = (source_root / opening).read_text()
    house_page = re.search(r"enum HousePage\s*{(.*?)};", opening_text, re.S)[1]
    fsm = "mine/src/fsm.def"
    declaration = (source_root / fsm).read_text()
    rows = [dict(domain="opening", source=opening, state=page,
                 coverage="boundary", reason="Opening state owned by the House controller.")
            for page in re.findall(r"\bH_[A-Z_]+\b", house_page)]
    for line in declaration.splitlines():
        parts = re.match(r"MINE_STATE\((\w+),\s*(\w+),\s*(\d+),\s*\"([^\"]+)\"", line)
        if parts and parts[1] in ADJACENT_MACHINES:
            rows.append(dict(domain=parts[1], state=parts[2], value=int(parts[3]), label=parts[4],
                             coverage="boundary", source=fsm,
                             reason="Owned by the independent field or title state model."))
    return rows


def controller_transitions(source_root):
    """Return declared, unplayed edges from the adjoining field FSM."""
    source = "mine/src/fsm.def"
    transitions = []
    for number, line in enumerate((source_root / source).read_text().splitlines(), 1):
        parts = re.fullmatch(r'MINE_EDGE\((\w+),\s*(\w+),\s*(\w+),\s*(\w+),\s*(\w+),\s*"([^"]+)",\s*"([^"]+)"\)', line)
        if parts and parts[1] in ADJACENT_MACHINES:
            domain, name, before, event, after, guard, outcome = parts.groups()
            transitions.append(dict(domain=domain, id=name, source=before, event=event,
                                    target=after, guard=guard, outcome=outcome, witnessed=False,
                                    declaration=dict(path=source, line=number)))
    return transitions


def source_provenance(source_root, pages, declarations):
    names = {row["source"] for row in (*pages, *declarations)}
    names.update(("mine/campaign/campaign.h", "mine/campaign/menu/icons.h", "mine/campaign/menu/paint.c"))
    names.update(row["alias_source"] for row in pages if row["alias_source"])
    names.update(ref["path"] for row in pages for ref in row["source_references"])
    files = {}
    for name in sorted(names):
        path = source_root / name
        if not path.is_file():
            raise FileNotFoundError(f"Menu inventory source is unavailable: {path}")
        files[name] = sha256(path.read_bytes()).hexdigest()
    return dict(files=files)
