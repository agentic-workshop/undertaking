"""Expected contextual topics, reviewed against the meaning of each sheet row."""

# Keep the semantic expectation independent of the opcode on the rendered row.
SHEET_ROWS = (
    ("Deed ", "OWNER"), ("Completed shifts ", "TIME"), ("Quarter ", "CYCLE"),
    ("Outcome ", "SCORE"), ("Holdings ", "TITLES"), ("Ore sold ", "SOLD"),
    ("Goods made ", "PRODUCTION"), ("Cases resolved ", "CASES"), ("Heirlooms ", "RELIC"),
    ("Heat ", "HEAT"), ("Leverage ", "LEVERAGE"), ("Crisis shifts left ", "CRISIS"),
    ("Resolve ", "CRISIS"), ("Tremors ", "TREMORS"), ("House cash ", "CASH"),
    ("Officers ", "POST"), ("Filed council votes ", "VOTES"), ("Reports of trouble ", "MAIL"),
    ("Treasury cash ", "CASH"), ("City debt ", "DEBT"), ("Lifetime receipts ", "SALES"),
    ("Lifetime outlay ", "EXPENSES"), ("Lease price ", "LEASE"), ("Condition ", "REPAIR"),
    ("Report age ", "MAIL"), ("Severity ", "HAZARD"), ("Holding grade ", "GRADE"),
    ("Steward authority ", "AUTHORITY"), ("Ore bonus ", "GEAR_BASE+1"), ("Rent bonus ", "GEAR_BASE+1"),
    ("Mine till ", "TILL"), ("Ore under drills ", "ORE"), ("Total income ", "SALES"),
    ("Total costs ", "EXPENSES"), ("Units this shift ", "OUTPUT"), ("Gross this shift ", "SALES"),
    ("Reported units ", "OUTPUT"), ("Reported income ", "SALES"), ("Reported sales ", "SALES"),
    ("Reported costs ", "EXPENSES"), ("Costs this shift ", "EXPENSES"), ("Net gain ", "PROFITS"), ("Net loss ", "PROFITS"),
    ("Last cause ", "HAZARD"), ("Patrols left ", "PATROL"), ("Service bill ", "BILL"),
    ("Two patrols ", "PATROL"), ("Read a statement", "STATEMENT"),
    ("How danger is assessed", "HAZARD"), ("Support ", "SUPPORT"), ("Eligible vote ", "SUPPORT"),
    ("Ore below ", "ORE"), ("Coal below ", "COAL"),
    ("Veteran ", "QUIRK"), ("Regency ", "AUTHORITY"),
    ("Our frontages ", "WARD"), ("Civic service ", "WORK"), ("Guild standing ", "STANDING"),
    ("Hands engaged ", "HANDS"), ("Hands posted ", "STAFFED"), ("Hands idle ", "HANDS"),
    ("Away payroll ", "WAGES"), ("Field payroll ", "WAGES"), ("Bunker coal ", "BUNKER"), ("Hiring fee ", "HANDS"),
    ("Authority at post ", "AUTHORITY"), ("Rank ", "RANK"), ("Level ", "LEVEL"),
    ("Experience ", "LEVEL"), ("Mine ", "AUTHORITY"), ("Rail ", "AUTHORITY"), ("Ward ", "AUTHORITY"),
    ("Loyalty ", "LOYALTY"), ("Corruption ", "CORRUPTION"), ("Lessons taken ", "TRAINING"),
    ("Conduct adds ", "AUTHORITY"), ("Promotion needs XP ", "RANK"), ("Promotion fee ", "RANK"),
)

HAZARDS = ("Darkness", "Wilds", "Politics", "Crime")
GEAR = ("Plain fitting", "Loading crane", "Hooded lamps", "Lock boxes")
GOODS = ("Cinder", "Salt", "Ichor", "Glass", "Tonic", "Coil", "Seal")
TRADES = ("Mine", "Rail", "Ward")
SKILLS = ("Lamp Round", "Scout Line", "Ward Hearing", "Night Watch", "Drill Roster",
          "Petition Docket", "Open Books", "Shared Table", "Hired Guard", "Cargo Tally",
          "Wage Book", "Second Survey")
OFFICES = ("Master of Works", "Keeper of the Purse", "House Envoy", "Keeper of Lanterns", "No House office")
QUIRKS = ("Practical", "Trackwise", "Tactful", "Methodical", "Stubborn", "Restless")
SPECIALTIES = ("Mine craft", "Rail craft", "Ward practice", "Civic service")


def named(meaning, values, enum):
    return f"{enum}+{values.index(meaning)}" if meaning in values else None


def sheet_expected(label, lines):
    meaning = label[4:]
    if meaning.startswith("Product "):
        return named(meaning[8:], GOODS, "GOOD_BASE")
    if meaning.startswith("House stock "):
        product = next((line[12:] for line in lines if line.startswith("[i] Product ")), None)
        return named(product, GOODS, "GOOD_BASE")
    if meaning.startswith("Trade "):
        return named(meaning[6:], TRADES, "CLASS_BASE")
    if meaning in SKILLS:
        return f"SKILL_BASE+{1 + SKILLS.index(meaning)}"
    if meaning in GEAR:
        return named(meaning, GEAR, "GEAR_BASE")
    if meaning in OFFICES:
        return "OFFICE"
    if meaning.split(" ", 1)[0] in QUIRKS:
        return "QUIRK"
    if meaning in SPECIALTIES:
        return "TALENT"
    for index, hazard in enumerate(HAZARDS):
        if meaning.startswith(hazard + " "):
            return "PROTECTION" if meaning.startswith(hazard + " guard ") else f"DARK+{index}"
    return next((topic for prefix, topic in SHEET_ROWS if meaning.startswith(prefix)), None)
