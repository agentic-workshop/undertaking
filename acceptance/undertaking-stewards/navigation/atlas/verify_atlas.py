#!/usr/bin/env python3
"""Exercise the generated atlas in Chromium with network access disabled."""

import argparse
import base64
import gzip
import json
from collections import defaultdict
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

from playwright.sync_api import expect, sync_playwright


def page_for(browser, url, viewport):
    context = browser.new_context(viewport=viewport, offline=True, has_touch=viewport["width"] < 500)
    page = context.new_page()
    page.set_default_timeout(10000)
    errors = []
    network = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: network.append(request.url) if request.url.startswith(("http:", "https:")) else None)
    page.goto(url, wait_until="load")
    expect(page.locator("#focus-heading")).to_be_visible(timeout=20000)
    assert not errors, errors
    return page, errors, network


def no_horizontal_overflow(page):
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


def projection_review(page, projections, *, touch=False):
    content = page.locator("#compare-content")
    signed, candidate = content.locator("section.panel").all()
    expect(signed.locator(".projection-summary, .projection-verdict")).to_have_count(0)
    if not projections:
        expect(candidate.locator(".projection-summary, .projection-verdict")).to_have_count(0)
        return
    runs = defaultdict(list)
    for run in projections["runs"]:
        runs[run["warning"]].append(run)
    loops = sum(any(run["outcome"] == "forward-round-trip" for run in group) for group in runs.values())
    summary = candidate.locator(".projection-summary")
    expect(summary).to_contain_text(f"{len(runs)} projected warnings · {loops} forward loops reproduced · "
                                    f"{len(projections['runs'])} individual moves verified")
    expect(candidate.locator(".projection-verdict")).to_have_count(len(runs))
    for warning, group in runs.items():
        finding = candidate.locator(f'[data-finding-id="{warning}"]')
        expect(finding.get_by_text("Projected", exact=True)).to_be_visible()
        verdict = finding.locator(".projection-verdict")
        reproduced = any(run["outcome"] == "forward-round-trip" for run in group)
        expect(verdict).to_contain_text("Native replay reproduced a forward loop" if reproduced
                                       else "Native replay did not reproduce a forward loop")
        expect(verdict.get_by_text("Back restored the caller", exact=False)).to_be_visible()
        expect(verdict.locator("summary")).to_have_count(len(group))
    first = projections["runs"][0]
    verdict = candidate.locator(f'[data-finding-id="{first["warning"]}"] .projection-verdict')
    detail = verdict.locator("details").first
    if touch:
        detail.locator("summary").tap()
    else:
        detail.locator("summary").press("Enter")
    expect(detail.get_by_text("Checkpoint · " + first["checkpoint"], exact=True)).to_be_visible()
    expect(detail.locator("kbd")).to_have_text([step["button"] for step in first["inputs"]])
    no_horizontal_overflow(page)


def coverage_headlines(page, model):
    observed = [node for node in model["nodes"] if node.get("observed")]
    observed_pages = {node["page"] for node in observed}
    source_pages = sum(page["page"] in observed_pages for page in model["inventory"])
    boundary_pages = sum(page["coverage"] == "declared-boundary" and page["page"] not in observed_pages
                         for page in model["inventory"])
    witnessed_moves = sum(edge.get("witnessed") is True for edge in model["edges"])
    summary = page.locator("#coverage-summary")
    for label, count in (("Source pages reached", source_pages), ("Declared boundaries unreached", boundary_pages),
                         ("Controller states observed", len(observed)), ("Controller moves witnessed", witnessed_moves)):
        expect(summary.locator(".metric").filter(has_text=label).locator("strong")).to_have_text(f"{count:,}")


def desktop(browser, url, screenshots, payload):
    page, errors, network = page_for(browser, url, {"width": 1440, "height": 1000})
    expect(page.get_by_role("heading", name="Menu atlas", exact=True)).to_be_visible()
    no_horizontal_overflow(page)
    page.keyboard.press("Tab")
    expect(page.get_by_role("link", name="Skip to the atlas")).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.locator("#main")).to_be_focused()
    search = page.get_by_role("searchbox", name="Find a screen or subject")
    search.focus()
    search.press("r")
    search.press("i")
    search.press("s")
    search.press("k")
    assert page.locator(".screen-group").count() > 0
    search.press("Enter")
    expect(page.locator('[data-page="RISK"] summary')).to_be_focused()
    family = page.get_by_label("Domain", exact=True)
    family_options = family.locator("option").all()
    assert len(family_options) > 2
    family.select_option(index=1)
    domain = page.locator("#domain-caption")
    expect(domain).to_contain_text("internal moves")
    domain.press("Enter")
    expect(page.locator("#domain-summary")).to_have_attribute("open", "")
    family.select_option(value="")
    expect(domain).to_be_hidden()
    page.get_by_label("Evidence", exact=True).select_option("yes")
    expect(page.locator("#screen-list")).not_to_contain_text("Unobserved")
    search.fill("No such controller state 303030")
    expect(page.locator("#screen-list")).to_contain_text("No screens match")
    page.get_by_label("Evidence", exact=True).select_option("no")
    search.fill("")
    assert page.locator(".screen-group").count() > 0
    page.get_by_role("button", name="Clear screen filters").press("Enter")
    expect(search).to_be_focused()
    expect(family).to_have_value("")
    expect(page.get_by_label("Evidence", exact=True)).to_have_value("")

    page.get_by_role("radio", name="Signed · 001").check()
    search.fill("Guard 4, Union +1")
    expect(page.locator('[data-page="VOTES"] summary')).to_be_visible()
    search.fill("link")
    link_group = page.locator('[data-page="LINK"]')
    expect(link_group.locator("summary")).to_be_visible()
    if not link_group.evaluate("(group) => group.open"):
        link_group.locator("summary").press("Enter")
    link_next = link_group.get_by_role("button", name="Next states for Link")
    link_next.press("Enter")
    expect(link_group.locator(".catalogue-pager")).to_contain_text("73–144")
    page.get_by_role("radio", name="Candidate · 002").check()
    search.fill("Hire patrol $12")
    expect(page.locator('[data-page="RISK"] summary')).to_be_visible()
    search.fill("risk")
    risk_group = page.locator('[data-page="RISK"]')
    expect(risk_group).to_be_visible()
    first = risk_group.locator(".screen-choice").first
    if not risk_group.evaluate("(group) => group.open"):
        risk_group.locator("summary").press("Enter")
    first.press("Enter")
    expect(page.locator("#focus-heading")).to_be_focused()
    old_context = page.locator(".focus-card").inner_text()
    move_type = page.get_by_label("Move type", exact=True)
    move_type.select_option(index=1)
    move_type.select_option(value="")
    move = page.locator(".graph-move").first
    expect(move).to_be_visible()
    move.press("Enter")
    expect(page.locator("#move-heading")).to_be_focused()
    trace = page.locator(".inspector-section").first.get_by_text("Native input from checkpoint", exact=True)
    expect(trace).to_be_visible()
    trace.press("Enter")
    expect(page.locator(".inspector-section").first.get_by_text("Checkpoint ·", exact=False)).to_be_visible()
    previous = page.get_by_role("button", name="Previous screen in this atlas")
    previous.press("Enter")
    assert page.locator(".focus-card").inner_text() == old_context
    page.get_by_role("button", name="Next screen in this atlas").press("Enter")
    expect(page.locator("#move-heading")).to_be_visible()
    saved = page.locator("#move-heading").text_content()
    page.reload(wait_until="load")
    expect(page.locator("#move-heading")).to_have_text(saved, timeout=20000)
    if screenshots:
        page.screenshot(path=screenshots / "desktop.png", full_page=False)

    compare = page.get_by_role("button", name="Compare", exact=True)
    compare.press("Enter")
    expect(page.get_by_role("heading", name="Flow comparison")).to_be_focused()
    expect(page.get_by_role("heading", name="Signed · Build 001")).to_be_visible()
    expect(page.get_by_role("heading", name="Candidate · Build 002")).to_be_visible()
    comparison = page.locator("#compare-content")
    expect(comparison.get_by_text("Risk and upkeep", exact=True).first).to_be_visible()
    page.get_by_role("button", name="Ambiguous labels", exact=True).press("Enter")
    expect(comparison.get_by_text("ambiguous-choice-label", exact=True).first).to_be_visible()
    expect(comparison.locator(".conflicting-rows").first.get_by_text("Row ", exact=False).first).to_be_visible()
    expect(comparison.get_by_role("button", name="Inspect row").first).to_be_visible()
    if screenshots:
        page.screenshot(path=screenshots / "ambiguous-labels.png", full_page=False)
    page.get_by_role("button", name="Forward cycles", exact=True).press("Enter")
    expect(comparison.get_by_text("The checker combined recorded moves", exact=False).first).to_be_visible()
    expect(comparison.get_by_text("Moves used by the projection", exact=True).first).to_be_visible()
    projection_review(page, payload.get("projections"))
    page.get_by_role("button", name="Wrong destinations", exact=True).press("Enter")
    expect(comparison.get_by_text("invalid-destination", exact=True).first).to_be_visible()
    page.get_by_role("button", name="Controller Back", exact=True).press("Enter")
    expect(comparison.get_by_text("unsafe-return", exact=True).first).to_be_visible()
    page.get_by_role("button", name="Patrol hire", exact=True).press("Enter")
    expect(comparison.get_by_text("Patrol hire", exact=True).first).to_be_visible()
    candidate_witness = comparison.locator("section.panel").last.locator(".case-journey")
    expect(candidate_witness.get_by_role("heading", name="Controller witness")).to_be_visible()
    expect(candidate_witness.get_by_role("button", name="b Back ↓ Risk", exact=False)).to_be_visible()
    if screenshots:
        page.screenshot(path=screenshots / "patrol.png", full_page=False)
    page.get_by_role("button", name="Risk and upkeep", exact=True).press("Enter")
    recorded = comparison.get_by_text("Recorded moves · inspect input for each", exact=True).first
    expect(comparison.locator("section.panel").first.get_by_role("heading", name="Controller witness")).to_be_visible()
    if screenshots:
        page.screenshot(path=screenshots / "comparison.png", full_page=False)
    recorded.press("Enter")
    expect(comparison.get_by_role("button", name="In map", exact=True).first).to_be_visible()
    comparison.get_by_role("button", name="In map", exact=True).first.press("Enter")
    expect(page.locator("#move-heading")).to_be_focused()
    page.get_by_role("button", name="Coverage", exact=True).press("Enter")
    expect(page.get_by_role("heading", name="Evidence and coverage")).to_be_focused()
    expect(page.get_by_role("table", name="Source inventory by domain")).to_be_visible()
    expect(page.get_by_text("Model coverage and declared limitations", exact=True)).to_be_visible()
    page.get_by_role("radio", name="Candidate · 002").check()
    expect(page.get_by_role("radio", name="Candidate · 002")).to_be_checked()
    coverage_headlines(page, payload["candidate"])
    expect(page.locator("#coverage-content .projection-summary")).to_have_count(int("projections" in payload))
    page.get_by_role("radio", name="Signed · 001").check()
    coverage_headlines(page, payload["signed"])
    expect(page.locator("#coverage-content .projection-summary")).to_have_count(0)
    assert not errors, errors
    assert not network, network
    page.context.close()


def mobile(browser, url, screenshots, projections):
    page, errors, network = page_for(browser, url, {"width": 390, "height": 844})
    no_horizontal_overflow(page)
    touch_search = page.get_by_role("searchbox")
    touch_search.fill("this choice has no match")
    expect(page.locator("#catalogue-selection-note")).to_be_visible()
    page.get_by_role("button", name="Clear screen filters").tap()
    expect(touch_search).to_have_value("")
    touch_search.fill("risk")
    group = page.locator('[data-page="RISK"]')
    expect(group.locator("summary")).to_be_visible()
    if not group.evaluate("(item) => item.open"):
        group.locator("summary").tap()
    group.locator(".screen-choice").first.tap()
    expect(page.locator("#focus-heading")).to_be_visible()
    no_horizontal_overflow(page)
    if screenshots:
        page.evaluate("window.scrollTo(0, 0)")
        page.screenshot(path=screenshots / "phone.png", full_page=True)
    page.locator(".graph-move").first.tap()
    expect(page.locator("#move-heading")).to_be_focused()
    expect(page.get_by_role("button", name="Previous screen in this atlas")).to_be_enabled()
    page.get_by_role("button", name="Previous screen in this atlas").tap()
    expect(page.locator("#focus-heading")).to_be_visible()
    page.get_by_role("button", name="Compare", exact=True).tap()
    page.get_by_role("button", name="Patrol hire", exact=True).tap()
    no_horizontal_overflow(page)
    page.get_by_role("button", name="Forward cycles", exact=True).tap()
    projection_review(page, projections, touch=True)
    page.get_by_role("button", name="Coverage", exact=True).tap()
    no_horizontal_overflow(page)
    assert not errors, errors
    assert not network, network
    page.set_viewport_size({"width": 320, "height": 720})
    no_horizontal_overflow(page)
    page.get_by_role("button", name="Map", exact=True).tap()
    no_horizontal_overflow(page)
    page.context.close()


def read_embedded_payload(path):
    document = path.read_text(encoding="utf-8")
    marker = '<script id="atlas-data" type="application/octet-stream">'
    encoded = document.split(marker, 1)[1].split("</script>", 1)[0]
    return json.loads(gzip.decompress(base64.b64decode(encoded)))


def controller_back(browser, models, url):
    tested = []
    for role, model in models.items():
        move = next((edge for edge in model["edges"] if edge["kind"] == "back"
                     and edge.get("witnessed") and edge.get("target")), None)
        if not move:
            continue
        deep_link = url + "#" + urlencode({"build": role, "view": "map", "screen": move["source"]})
        page, errors, network = page_for(browser, deep_link, {"width": 1440, "height": 1000})
        page.get_by_label("Move type", exact=True).select_option("back")
        selector = '[data-edge-id="' + move["id"] + '"]'
        page.locator(selector).last.press("Enter")
        expect(page.locator("#move-heading")).to_have_text(move.get("label") or "Back")
        assert parse_qs(urlsplit(page.url).fragment)["screen"] == [move["target"]]
        page.get_by_role("button", name="Previous screen in this atlas").press("Enter")
        assert parse_qs(urlsplit(page.url).fragment)["screen"] == [move["source"]]
        assert not errors, errors
        assert not network, network
        page.context.close()
        tested.append(role)
    return tested


def move_categories(browser, models, url):
    signed = models["signed"]
    nodes = {node["id"]: node for node in signed["nodes"]}
    examples = (
        ("focus", "Move focus within a screen", "Move row highlight",
         lambda edge: not edge.get("label")
         and nodes[edge["source"]].get("map_focus") == nodes[edge["target"]].get("map_focus")
         and nodes[edge["source"]]["cursor"] != nodes[edge["target"]]["cursor"]),
        ("selection", "Select a map or diagram entry", "Open selected map entry",
         lambda edge: edge.get("source_kind") == "map-selection"),
        ("title-entry", "Title screen entry", "Title screen entry",
         lambda edge: edge.get("source_kind") == "title-entry" and not edge.get("label")),
    )
    for kind, option, label, match in examples:
        move = next(edge for edge in signed["edges"] if (kind == "title-entry" or edge["kind"] == kind) and match(edge))
        link = url + "#" + urlencode({"build": "signed", "view": "map", "screen": move["source"], "move": move["id"]})
        page, errors, network = page_for(browser, link, {"width": 1440, "height": 1000})
        picker = page.get_by_label("Move type", exact=True)
        picker.select_option(label=option)
        expect(picker).to_have_value(kind)
        expect(page.locator("#move-heading")).to_have_text(label)
        assert not errors, errors
        assert not network, network
        page.context.close()


def objective_sessions(model):
    groups = defaultdict(list)
    for record in model["inputs"]:
        journey = record.get("journey") or ""
        heading, separator, ordinal = journey.rpartition("/session-")
        if record.get("format") == "undertaking-goal-controller-observations/v1" and separator and ordinal.isdigit():
            groups[heading].append(record)
    return groups


def validate_family_table(page, model, objective_ids):
    inputs = {record["id"]: record for record in model["inputs"]}
    families = {record["page"]: record["family"] for record in model["inventory"] if record["disposition"] == "menu"}
    expected = {family: [set(), set(), set()] for family in families.values()}
    for node in model["nodes"]:
        if not node.get("observed") or node["page"] not in families or node.get("input") not in inputs:
            continue
        origin = node["input"]
        category = 0 if origin in objective_ids else 1 if inputs[origin].get("journey") else 2
        expected[families[node["page"]]][category].add(node["page"])
    table = page.get_by_role("table", name="Evidence for active menu families")
    assert table.locator("tbody tr").count() == len(expected)
    for family, columns in expected.items():
        row = table.get_by_role("row").filter(has=page.get_by_role("rowheader", name=family.title(), exact=True))
        assert row.get_by_role("cell").all_text_contents() == [str(len(column)) for column in columns]


def goal_review(browser, models, url, screenshots):
    candidate = models["candidate"]
    goals = objective_sessions(candidate)
    page, errors, network = page_for(browser, url, {"width": 1440, "height": 1000})
    page.get_by_role("button", name="Coverage", exact=True).press("Enter")
    panel = page.locator("#goal-panel")
    if not goals:
        expect(panel).to_be_hidden()
        page.context.close()
        return {"goals": 0, "sessions": 0}
    expect(panel).to_be_visible()
    select = page.get_by_label("Choose a player goal")
    assert {item.get_attribute("value") for item in select.locator("option").all()} == set(goals)
    session_count = sum(len(sessions) for sessions in goals.values())
    expect(page.locator("#goals-count")).to_have_text(f"{len(goals)} goals · {session_count} sessions")
    goal_id = "red-abbey-patrol" if "red-abbey-patrol" in goals else next(iter(goals))
    select.select_option(goal_id)
    if goal_id == "red-abbey-patrol":
        expect(select.locator("option:checked")).to_have_text("Make Red Abbey safer")
    assert parse_qs(urlsplit(page.url).fragment)["goal"] == [goal_id]
    ids = {record["id"] for record in goals[goal_id]}
    states = [node for node in candidate["nodes"] if node.get("observed") and node.get("input") in ids]
    pages = {node["page"] for node in states}
    edges = [edge for edge in candidate["edges"] if edge.get("witnessed") and edge.get("input") in ids]
    count_summary = " · ".join(
        f"{count:,} {label}{'' if count == 1 else 's'}" for count, label in (
            (len(pages), "screen"), (len(states), "observed state"),
            (len(ids), "session"), (len(edges), "witnessed move"),
        )
    )
    expect(panel.locator(".goal-counts")).to_have_text(count_summary)
    expect(panel.locator(".goal-session")).to_have_count(len(ids))
    screens = panel.locator(".goal-screens")
    screens.locator("summary").press("Enter")
    expect(screens.get_by_role("button")).to_have_count(len(pages))
    screens.get_by_role("button").first.press("Enter")
    expect(page.locator("#focus-heading")).to_be_focused()
    seen = parse_qs(urlsplit(page.url).fragment)["screen"][0]
    assert seen in {node["id"] for node in states}
    page.get_by_role("button", name="Review goal route").press("Enter")
    expect(select).to_have_value(goal_id)
    session = panel.locator(".goal-session").first
    session.locator("summary").first.press("Enter")
    steps = session.get_by_text("Recorded controller steps", exact=True)
    steps.press("Enter")
    session_id = min(goals[goal_id], key=lambda record: int(record["journey"].rsplit("-", 1)[1]))["id"]
    witnessed = [move for move in edges if move["input"] == session_id]
    expect(session.get_by_role("button", name="In map", exact=True)).to_have_count(len(witnessed))
    expect(session.get_by_text("Replay the full session", exact=True)).to_be_visible()
    if screenshots:
        page.screenshot(path=screenshots / "goals.png", full_page=False)
    session.get_by_role("button", name="In map", exact=True).first.press("Enter")
    expect(page.locator("#move-heading")).to_be_focused()
    hash_values = parse_qs(urlsplit(page.url).fragment)
    assert hash_values["move"] == [witnessed[0]["id"]]
    expect(page.get_by_role("button", name="Review goal route")).to_be_visible()
    page.get_by_role("button", name="Review goal route").press("Enter")
    objective_ids = {record["id"] for sessions in goals.values() for record in sessions}
    validate_family_table(page, candidate, objective_ids)
    page.get_by_role("radio", name="Signed · 001").check()
    if not objective_sessions(models["signed"]):
        expect(panel).to_be_hidden()
    assert not errors, errors
    assert not network, network
    page.context.close()
    return {"goals": len(goals), "sessions": session_count, "selected": goal_id,
            "selected_screens": len(pages), "selected_states": len(states), "selected_moves": len(edges)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("atlas", type=Path)
    parser.add_argument("--chromium", type=Path)
    parser.add_argument("--screenshots", type=Path)
    options = parser.parse_args()
    if options.screenshots:
        options.screenshots.mkdir(parents=True, exist_ok=True)
    url = options.atlas.resolve().as_uri()
    payload = read_embedded_payload(options.atlas)
    models = {role: payload[role] for role in ("signed", "candidate")}
    with sync_playwright() as driver:
        browser = driver.chromium.launch(executable_path=options.chromium)
        desktop(browser, url, options.screenshots, payload)
        mobile(browser, url, options.screenshots, payload.get("projections"))
        back_builds = controller_back(browser, models, url)
        move_categories(browser, models, url)
        goal_results = goal_review(browser, models, url, options.screenshots)
        print(json.dumps({
            "chromium": browser.version,
            "offline": True,
            "http_requests": 0,
            "javascript_errors": 0,
            "viewports": [[1440, 1000], [390, 844], [320, 720]],
            "controller_back_witness_tested": back_builds,
            "projection_replays": len(payload.get("projections", {}).get("runs", [])),
            "player_goal_evidence": goal_results,
            "models": {
                role: {
                    "source_pages": len(model["inventory"]),
                    "states": len(model["nodes"]),
                    "edges": len(model["edges"]),
                    "rom_sha256": sorted({record["rom_sha256"] for record in model["inputs"]
                                          if record.get("rom_sha256")}),
                }
                for role, model in models.items()
            },
            "passed": [
                "keyboard skip link, search and selection", "domain, evidence and move filters",
                "catalogue pagination and reset", "focus and selection labels",
                "ambiguous choice rows, contract IDs and projected explanations",
                "controller move and native input", "atlas previous and next", "screen and move deep link",
                "risk and patrol comparison on both builds", "witness to map", "coverage and build switching",
                "touch navigation", "horizontal overflow",
            ],
        }, indent=2))
        browser.close()


if __name__ == "__main__":
    main()
