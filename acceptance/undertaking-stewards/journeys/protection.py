"""A payer, a permanent choice and a reversible cash transfer at Nine Bells."""

from driver import LESSONS, Scenario, account, choices, hours, selection
from playtest import E, TABLE

MINE = E["HOME_PIT"]
SECURE = E["OP_REVIEW"] + E["ACT_SECURE"]
PATROL = E["OP_REVIEW"] + E["ACT_GUARD"]
SEND = E["OP_REVIEW"] + E["ACT_WITHDRAW"]


def fund_patrol(j):
    g = j.game

    def finances():
        return (account(g), g.lease(MINE, "patrol"), hours(g, "security", MINE))

    def forecast():
        j.page("RISK", MINE)
        j.check("Forecast offers hire directly", 1, sum(row["label"] == "Hire patrol $12"
                                                         for row in choices(g)))
        j.check("No forward trip to Service", None, g.find("PG_UPKEEP"))
        j.check("No forward trip to the holding statement", None, g.find("PG_REPORT"))

    with j.step("open-mine-forecast", "Check which risks affect Nine Bells"):
        g.key("a", "RESUME")
        g.pick("OP_LOAD")
        j.page("MINE", MINE)
        opening = finances()
        j.check("The House has $27 and has signed neither protection", (27, 0, 0),
                (opening[0]["cash"], *opening[1:]))
        j.choose("PG_UPKEEP", MINE, "HOURS_REVIEW", label="Service & patrols", target_subject=18)
        g.back("UPKEEP")
        printed = g.s["_album"] + TABLE["Album"]["printed"][0]
        labels = bytes(g.m[2, printed:printed + 400])
        j.check("Service points to patrols and permanent works", True,
                b"Right for patrols & works\0" in labels)
        j.choose("PG_RISK", MINE, "RISK", label="Forecast and patrols", target_subject=MINE)
        forecast()
        j.text("Quiet 55 in 64", "Politics Unheard of", "Crime Rare")
        j.same("Looking at danger is free", opening, finances())

    with j.step("price-wage-court", "Would a $16 Wage court help with the current risk?"):
        j.choose("PG_SECURITY", MINE, "SECURITY", label="Permanent works and gear", target_subject=MINE)
        g.highlight(SECURE, 2)
        court = selection(g)
        j.choose(SECURE, 2, "CONFIRM", label="Wage court $16")
        j.text("Politics 0 > 0", "Crime 4 > 4", "If you sign, you cannot build", "the Pay chest vault here.")
        j.same("The court has not been built", opening, finances())

    with j.step("compare-pay-chest", "Cancel the court and check how the $18 vault changes Crime"):
        g.back("SECURITY")
        j.same("Back restores the Wage court row", court, selection(g))
        j.choose(SECURE, 3, "CONFIRM", label="Pay chest vault $18")
        j.text("House pays $18", "Crime 4 > 0", "If you sign, you cannot build", "the Wage court here.")
        j.same("Comparing both offers is free", opening, finances())

    with j.step("build-only-the-vault", "Build the vault and check that the court is no longer for sale"):
        j.choose("OP_ACCEPT", 0, "NEWS", label="Sign")
        j.text("Permanently built.", "Paid by the House $18")
        j.witness("vault-built", "The House has paid $18. Nine Bells can no longer build a Wage court.")
        j.money_time(opening[0], quarters=1, expense=18, receipt=0)
        g.back("SECURITY")
        j.check("Only the Crime improvement is installed", 8, hours(g, "security", MINE))
        j.check("No Wage court purchase after choosing its alternative", None, g.find(SECURE, 2))
        j.check("No second charge for the same vault", None, g.find(SECURE, 3))
        j.text("Wage court Unavailable", "Already built Pay chest vault")

    with j.step("check-patrol-shortfall", "Find out why the House cannot hire a patrol yet"):
        g.back("RISK")
        forecast()
        g.highlight(PATROL, MINE)
        focus, short = selection(g), finances()
        j.choose(PATROL, MINE, "CONFIRM", label="Hire patrol $12")
        j.text("House $9", "Patrol for two checks $12", "Insufficient House cash.")
        j.check("The player is $3 short", 3, 12 - short[0]["cash"])
        j.check("No signature is possible", None, g.find("OP_ACCEPT"))
        j.same("The rejected quote makes no change", short, finances())

    with j.step("protect-next-payroll", "Check how much can leave the mine without risking its next payroll"):
        g.back("RISK")
        j.same("Cancel restores the patrol row", focus, selection(g))
        g.back("UPKEEP")
        g.back("MINE")
        j.choose("PG_WORKS", MINE, "WORKS", label="Mine works Pit till $28", target_subject=MINE)
        j.choose(SEND, MINE, "CONFIRM", label="Send spare cash $14")
        j.text("Mine now $28", "To House $14", "Mine after $14", "Next payroll $8")
        j.same("Inspecting a transfer leaves both accounts alone", short, finances())

    with j.step("move-the-spare-cash", "Move $14 into the House and leave $14 in the mine"):
        j.choose("OP_ACCEPT", 0, "WORKS", label="Sign")
        j.text("House $23 Mine $14", "Send spare cash $0")
        funded = finances()
        j.check("Cash arrived in the House once", 23, funded[0]["cash"])
        j.check("The transfer took one quarter", 1,
                funded[0]["elapsed_quarters"] - short[0]["elapsed_quarters"])
        j.check("Transferring cash did not hire the patrol", (0, 8), funded[1:])

    with j.step("recheck-funded-patrol", "Verify the patrol’s $12 price and its effect on Wilds"):
        j.choose("PG_UPKEEP", MINE, "UPKEEP", label="Service & patrols", target_subject=MINE)
        j.choose("PG_RISK", MINE, "RISK", label="Forecast and patrols", target_subject=MINE)
        forecast()
        j.choose(PATROL, MINE, "CONFIRM", label="Hire patrol $12")
        j.text("House $23", "Wilds 4 to 0", "Quiet 59 to 64 in 64", "Covers quiet checks too.")
        j.same("The funded quote is still unsigned", funded, finances())

    with j.step("verify-two-checks", "Hire the patrol and confirm that two checks remain"):
        j.choose("OP_ACCEPT", 0, "NEWS", label="Sign")
        j.text("House before $23", "House paid $12", "House now $11", "Patrols left 2")
        j.witness("patrol-hired", "The House paid $12. The patrol covers two checks, including quiet ones.")
        j.money_time(funded[0], quarters=1, expense=12, receipt=0)
        g.back("RISK")
        j.page("RISK", MINE)
        j.text("Patrol checks left 2", "Quiet 64 in 64")
        j.check("The vault and patrol are both active", (2, 8), finances()[1:])
        j.check("No repeat charge while the patrol is on duty", None, g.find(PATROL, MINE))
        j.check("Three signed actions cost three quarters", 3, account(g)["elapsed_quarters"] -
                opening[0]["elapsed_quarters"])


VAULT = Scenario("Protect the pay chest and fund a patrol without missing payroll",
                 "Owner of Nine Bells", "A Spare Hand, $27 in the House and $28 in the mine",
                 LESSONS / "checkpoints/a-spare-hand.sav", fund_patrol)
