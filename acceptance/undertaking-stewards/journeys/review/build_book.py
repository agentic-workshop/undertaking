#!/usr/bin/env python3
"""Build a standalone HTML book from a native Undertaking journey run."""

from argparse import ArgumentParser
from base64 import b64encode
from collections import defaultdict
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
from string import Template
from struct import unpack

from blind import CASE_SLUGS, playtest_links
from editorial import CHAPTERS, EXTRA_LCD, OUTCOMES, SCREEN_CAPTIONS, SPECIAL_INPUTS


HERE = Path(__file__).resolve().parent
IDENTIFIER = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
BUTTON = {"up": "↑", "down": "↓", "left": "←", "right": "→"}
BUTTON_SPOKEN = {"up": "Up", "down": "Down", "left": "Left", "right": "Right",
                 "start": "Start", "select": "Select"}
LCD_SIZE = (160, 144)
GROUPS = list(dict.fromkeys(chapter[0] for chapter in CHAPTERS.values()))


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def local_file(root, name):
    path = (root / name).resolve()
    check(path.is_relative_to(root.resolve()), f"{name} lies outside {root}")
    return path


def matching_run(summary, record, name):
    for key in ("rom_sha256", "symbols_sha256"):
        check(record.get(key) == summary[key], f"{name} has a different {key}")


def encode_png(path, expected_hash=None):
    data = path.read_bytes()
    check(len(data) >= 24 and data[:16] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
          and unpack(">II", data[16:24]) == LCD_SIZE, f"{path} is not a 160 × 144 PNG")
    if expected_hash is not None:
        check(sha256(data).hexdigest() == expected_hash, f"LCD checksum differs for {path}")
    return "data:image/png;base64," + b64encode(data).decode("ascii")


def load_journey(root, summary, name, result):
    check(IDENTIFIER.fullmatch(name), f"Invalid journey ID {name}")
    report_path = local_file(root, result["report"])
    report = read_json(report_path)
    check(report.get("format") == "undertaking-goal-journey-1", f"Unknown report format in {report_path}")
    matching_run(summary, report, name)
    check(report["journey"] == name and report["passed"] == result["passed"]
          and len(report["steps"]) == result["steps"] and len(report["pad"]) == result["pad_events"],
          f"{name} disagrees with the journey summary")
    events = defaultdict(list)
    edges_by_pad = {}
    for session in report.get("controller_reports", []):
        native = read_json(local_file(report_path.parent, session))
        matching_run(summary, native, session)
        check(native["objective"] == name, f"{session} belongs to a different journey")
        for edge in native["edges"]:
            events[edge["milestone"]].append(edge)
            for pad_index in edge["pad_events"]:
                edges_by_pad[pad_index] = edge

    step_ids = set()
    for step in report["steps"]:
        key = step["id"]
        check(IDENTIFIER.fullmatch(key) and key not in step_ids, f"Invalid or repeated step ID in {name}: {key}")
        step_ids.add(key)
        lcd = step.get("lcd")
        if not step["passed"]:
            lcd = report.get("failure", {}).get("lcd")
        check(not step["passed"] or lcd is not None, f"No LCD witness for {name}/{key}")
        if lcd:
            step["image"] = encode_png(local_file(report_path.parent, lcd["path"]), lcd["sha256"])
        witness = step.get("witness")
        extra = EXTRA_LCD.get(key)
        if witness:
            path = local_file(report_path.parent, witness["path"])
            step["extra_image"] = (encode_png(path, witness["sha256"]), witness["caption"])
        elif extra and step["passed"]:
            path = local_file(report_path.parent, extra[0])
            if path.is_file():
                step["extra_image"] = (encode_png(path), extra[1])
        first = step["first_input"]
        end = step.get("next_input", first)
        check(0 <= first <= end <= len(report["pad"]), f"Invalid controller range for {name}/{key}")
        step["inputs"] = report["pad"][first:end]
        check(all(event["step"] == key for event in step["inputs"]), f"Controller range crosses {name}/{key}")
        step["input_edges"] = [edges_by_pad.get(i, {}) for i in range(first, end)]
        step["edges"] = events[key]
        step["prior_session"] = report["pad"][first - 1]["session"] if first else 1
    return report


def count_label(count, noun):
    return f"{count} {noun}" + ("" if count == 1 else "s")


def money(value):
    return f"${value:,}" if value >= 0 else f"−${-value:,}"


def duration(quarters):
    if quarters <= 0:
        return "No time passed" if quarters == 0 else "Clock reset"
    shifts, rest = divmod(quarters, 4)
    if not rest:
        return count_label(shifts, "shift")
    return f"{shifts or ''}{'¼½¾'[rest - 1]} " + ("shifts" if shifts else "shift")


def account_change(step):
    before = step["account_before"]
    after = step.get("account_after")
    if after is None:
        return ""
    start_page = step["from_context"]["selection"]["page"]
    end_page = step["to_context"]["selection"]["page"]
    was_at_title = start_page in ("opening-0", "TITLE", "RESUME")
    loaded = next((edge for edge in step["edges"] if edge["kind"] == "restore"), None)
    note = None
    if was_at_title and loaded:
        before = loaded["campaign_after"]
        note = "From journal load"
        if end_page in ("opening-0", "TITLE", "RESUME"):
            after = step["edges"][-1]["campaign_after"]
            note = "Comparison run before reset"

    elapsed = (after["turn"] - before["turn"]) * 4 + after["quarter"] - before["quarter"]
    paid = after["expenses"] - before["expenses"]
    received = after["receipts"] - before["receipts"]
    if min(elapsed, paid, received) < 0:
        items = [("House cash", money(after["cash"])), ("Clock", f"Shift {after['turn']}")]
    else:
        items = [
            ("House cash", money(after["cash"]) if after["cash"] == before["cash"] else
             f"{money(before['cash'])} → {money(after['cash'])}"),
            ("House ledger", f"{money(paid)} paid · {money(received)} received" if paid or received else "No entries"),
            ("Time", duration(elapsed)),
        ]
    metrics = "".join(f"<div><dt>{escape(label)}</dt><dd>{escape(value)}</dd></div>" for label, value in items)
    suffix = f'<p class="ledger-note">{escape(note)}</p>' if note else ""
    return f'<dl class="metrics" aria-label="House ledger and game time">{metrics}</dl>{suffix}'


def image_card(source, caption, alt):
    if source is None:
        return ""
    return (f'<figure class="lcd"><img src="{source}" alt="{escape(alt)}" width="160" height="144" '
            f'loading="lazy"><figcaption>{escape(caption)}</figcaption></figure>')


def button_name(event):
    button = event["button"]
    return BUTTON.get(button, BUTTON_SPOKEN.get(button, button.upper()))


def screen_text(value):
    return " ".join((value or "").replace("\ufffd", "").replace("[i]", "").split())


def selected_row(context):
    options = context.get("options") or []
    cursor = context.get("cursor", 0)
    return screen_text(options[cursor][-1]) if 0 <= cursor < len(options) else ""


def screen_name(context):
    page = context.get("page")
    fixed = {"TITLE": "the title screen", "ORIGIN": "A New Deed", "RESUME": "A Return Ticket",
             "FIELD": "the live mine", "FIELD_COMMAND": "the machine menu",
             "TOWN": "the Saint Orra map", "WORLD": "the regional chart"}
    if page == "END":
        return next((screen_text(line).title() for line in context.get("lines", []) if line.strip()), "")
    titled = screen_text(context.get("title"))
    if page in ("UPKEEP", "RISK", "SECURITY", "MINE", "REPORT", "SUPPLY", "CREWS", "POST"):
        section = {"UPKEEP": "Service & patrols", "RISK": "Forecast and patrols",
                   "SECURITY": "Permanent works and gear", "MINE": "Mine books", "REPORT": "Pit statement",
                   "SUPPLY": "Coal orders", "CREWS": "Crew and stations", "POST": "Choose a steward"}[page]
        return f"{section} at {titled}" if titled and titled != section else section
    if page == "FIELD_COMMAND":
        return "the machine menu"
    if page == "OFFICE":
        return "House offices"
    if page == "CANDIDATES":
        return "the hiring hall"
    return fixed.get(page) or titled


def map_destination(context):
    lines = [screen_text(line) for line in context.get("lines", []) if screen_text(line)]
    if not lines:
        return ""
    if lines[0].startswith("From "):
        return lines[1].removeprefix("To ") if len(lines) > 1 and lines[1].startswith("To ") else ""
    if lines[0] == "Open ground" and len(lines) > 1:
        return lines[1].partition(" Survey ")[0] if " Survey " in lines[1] else lines[0]
    return lines[0]


def describe_input(step, position, event, edge):
    aliases = {"sign-the-nine-bells-deed": "sign-deed", "fit-the-replacement-drum": "repair-drum"}
    special = SPECIAL_INPUTS.get(aliases.get(step["id"], step["id"]), {})
    if position in special:
        return special[position]

    kind = edge.get("kind")
    start = edge.get("source_context", {})
    finish = edge.get("target_context", {})
    destination = screen_name(finish)
    row = selected_row(finish)
    chosen = screen_text(event.get("highlighted", {}).get("label") or edge.get("label"))
    button = event["button"]
    if step["id"] in ("compare-finance", "price-the-repair-note"):
        if step.get("pause_after_input") and position == 0:
            return "Ride to Saint Orra"
        opening = describe_finance_input(start, finish, button)
        if opening:
            return opening

    if kind == "tab":
        tabs = finish.get("tab_labels") or []
        tab = finish.get("tab", 0)
        return f"Open the {screen_text(tabs[tab])} tab" if 0 <= tab < len(tabs) else "Change tab"
    if kind == "focus":
        if finish.get("page") == "MANUAL":
            return "Move to the next marked word" if button == "down" else "Move to the previous marked word"
        return f"Highlight {row}" if row else "Move the highlight"
    if kind == "continuation":
        if finish.get("page") == "RISK":
            return "Read the next page of the risk figures"
        return "Read the next page" if button == "down" else "Read the previous page"
    if kind == "map-move":
        place = map_destination(finish)
        return f"Move the map cursor to {place}" if place else "Move the map cursor"
    if kind == "anchor-cancel":
        return "Cancel the station selection"
    if button in BUTTON and finish.get("page") == "FIELD":
        reticle = finish.get("adjacent", {}).get("reticle")
        if reticle:
            return f"Move the reticle to column {reticle[0]}, depth {reticle[1]}"
    if chosen:
        return chosen
    if kind == "exchange-sign":
        quote = next((screen_text(line) for line in start.get("lines", []) if screen_text(line)), "")
        operation, _, goods = quote.partition(" ")
        quantity = next((re.search(r"<\s*(\d+)\s*>", line) for line in start.get("lines", [])
                         if line.startswith("Quantity")), None)
        if goods and quantity:
            amount = "one" if quantity[1] == "1" else quantity[1]
            return f"{operation.title()} {amount} {goods}"
        return "Sign the trade"
    if button == "b":
        if start.get("page") == "LESSON" and finish.get("page") == "CLASH":
            return "Close the notes to start Trial 1"
        if destination and destination != screen_name(start):
            return f"Back to {destination}"
        if row:
            return f"Back to {row}"
        return "Back"
    if kind == "map-selection":
        place = screen_text(finish.get("title")) or map_destination(start)
        return f"Open {place}" if place else "Open the selected location"
    if kind == "title-entry":
        return "Enter from the title screen"
    if kind == "hub" and destination:
        return f"Open {destination}"
    if button == "a" and destination and destination != screen_name(start):
        return f"Open {destination}"
    if event["event"] != "tap":
        return {"press": "Press and hold", "release": "Release"}.get(event["event"], "")
    if button in BUTTON:
        return f"Move {button}"
    return "Continue" if button == "a" else ""


def describe_finance_input(start, finish, button):
    # The opening has a four-location town map and its own dialogue pages.
    source = start.get("adjacent", {})
    target = finish.get("adjacent", {})
    page = start.get("page")
    if page == "OPENING":
        if source.get("house_phase") == 2:
            return "Ride to Saint Orra. Wait for the accident report on the town map."
        return "Find a lender in town"
    if page == "OPENING_STREET":
        if button == "a":
            return "Open the Exchange Bank"
        places = ("the Exchange Bank", "the Cinder Club", "Central Station", "Saint’s Well")
        site = target.get("site")
        if site is not None and 0 <= site < len(places):
            action = "Stay at" if site == source.get("site") else "Move to"
            return f"{action} {places[site]}"
    if page == "OPENING_LEDGER":
        return "Reconsider and return to Replace a broken lift" if button == "b" else "Replace a broken lift"
    return ""


def reboot_marker(step):
    return ("Turn off without saving and restart from the original journal" if step["id"] == "read-railway"
            else "Turn the console off and back on")


def group_kind(event, edge):
    if event["event"] == "tap" and event["button"] in BUTTON:
        kind = edge.get("kind")
        if kind in ("focus", "map-move"):
            return kind
        if edge.get("source_context", {}).get("page") == "FIELD":
            return "reticle"
    return None


def choices(step):
    inputs = list(zip(step["inputs"], step["input_edges"]))
    if not inputs:
        return ""
    rows = []
    prior_session = step["prior_session"]
    position = 0
    while position < len(inputs):
        event, edge = inputs[position]
        button = event["button"]
        if prior_session != event["session"]:
            rows.append(f'<li class="power" data-input-count="0">{escape(reboot_marker(step))}</li>')
            prior_session = event["session"]
        last = position
        group = group_kind(event, edge)
        if group:
            while last + 1 < len(inputs):
                after, after_edge = inputs[last + 1]
                if (after["button"], after["session"], group_kind(after, after_edge)) != (button, prior_session, group):
                    break
                last += 1
        count = last - position + 1
        description = describe_input(step, last, *inputs[last])
        spoken = BUTTON_SPOKEN.get(button, button.upper())
        count_html = f'<span class="repetitions" aria-label="{count} times">×{count}</span>' if count > 1 else ""
        held = ('<span class="repetitions">Hold</span>'
                if event.get("event") == "tap" and event.get("hold_frames", 0) > 8 else "")
        rows.append(
            f'<li data-button="{escape(button)}" data-input-count="{count}">'
            f'<span class="input-keys"><kbd aria-label="{spoken}">{escape(button_name(event))}</kbd>{count_html}{held}</span>'
            f'<span class="input-action">{escape(description)}</span></li>'
        )
        pause = step.get("pause_after_input")
        if pause and position <= pause["index"] - step["first_input"] <= last:
            cue = escape(pause["cue"])
            rows.append(f'<li class="wait-cue" data-input-count="0" data-frames="{pause["frames"]}">{cue}</li>')
        position = last + 1
    return f'<h4>Play this step</h4><ol class="choices">{"".join(rows)}</ol>'


def input_budget(step, model):
    proof = model.get("witness", {}).get("itinerary", {}) if model else {}
    used = step.get("inputs_used", proof.get("inputs", len(step["edges"])))
    limit = step.get("input_limit", proof.get("maximum"))
    if limit is None:
        return f'<p class="input-budget" data-inputs-used="{used}">{count_label(used, "input")} recorded</p>'
    return (f'<p class="input-budget" data-inputs-used="{used}" data-input-limit="{limit}">'
            f'{count_label(used, "input")} in replay · Test limit {limit}</p>')


def tape(step):
    if not step["inputs"]:
        return ""
    keys = []
    last_session = step["prior_session"]
    for event in step["inputs"]:
        session = event["session"]
        if session != last_session:
            keys.append(f'<li class="power">{escape(reboot_marker(step))}</li>')
            last_session = session
        highlighted = event.get("highlighted", {}).get("label", "")
        details = f'{event["event"]} · frame {event["frame"]} · boot {session}'
        if event.get("hold_frames") is not None:
            details += f' · {event["hold_frames"]}f'
        if highlighted:
            details += f' · {highlighted}'
        button = button_name(event)
        modifier = {"press": " ↓", "release": " ↑"}.get(event["event"], "")
        keys.append(f'<li><kbd title="{escape(details)}">{escape(button + modifier)}</kbd></li>')
    return f'<ol class="tape" aria-label="Controller tape in order">{"".join(keys)}</ol>'


def dump(value):
    return f"<pre>{escape(json.dumps(value, ensure_ascii=False, indent=2))}</pre>"


def evidence(step, model):
    rows = []
    for assertion in step["assertions"]:
        verdict = "OK" if assertion["passed"] else "Failed"
        rows.append(f"<tr><th scope=\"row\">{escape(assertion['assertion'])}</th>"
                    f"<td>{verdict}</td><td>{dump(assertion['expected'])}</td><td>{dump(assertion['seen'])}</td></tr>")
    assertions = (
        '<div class="table-scroll" tabindex="0" role="region" aria-label="Assertion comparison">'
        '<table><thead><tr><th>Check</th><th>Result</th><th>Expected</th><th>Recorded</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>' if rows else ""
    )
    native = {key: step.get(key) for key in
              ("lcd", "witness", "account_before", "account_after", "from_context", "to_context")}
    model_data = f'<h4>Transition proof</h4>{dump(model)}' if model is not None else ""
    return (
        f'<details><summary>Checks and trace</summary>{assertions}'
        f'<h4>Native start and finish</h4>{dump(native)}'
        f'<h4>Pad events with frames and focus</h4>{dump(step["inputs"])}{model_data}</details>'
    )


def step_html(report, step, number, model):
    key = step["id"]
    target = f'{report["journey"]}/{key}'
    policy = SCREEN_CAPTIONS.get(key, "Screen after this step") if step["passed"] else "Screen when the replay stopped"
    goal = escape(step["goal"])
    captured = step.get("image")
    screen_context = (
        step.get("to_context", {}) if step["passed"] else report.get("failure", {}).get("context", {})
    )
    lines = screen_context.get("lines", [])
    summary = " · ".join([line for line in lines if line.strip()][:5]) or policy
    lcd = image_card(captured, policy, summary)
    extra = step.get("extra_image")
    if extra:
        lcd += image_card(extra[0], extra[1], extra[1])
    screen_region = f'<div class="screens">{lcd}</div>' if lcd else ""
    outcome = OUTCOMES.get(key)
    if not step["passed"]:
        failed = report.get("failure", {})
        outcome = "Replay stopped here. " + failed.get("assertion", "The goal failed its checks.")
    elif outcome is None:
        # Keep newly recorded milestones usable while their player notes are reviewed.
        winning = next((entry for entry in reversed(step["assertions"]) if entry["passed"]), None)
        outcome = winning["assertion"] if winning else "The controller reached this recorded screen."
    model_data = model.get("milestones", {}).get(key) if model else None
    total = len(step["inputs"])
    tape_html = (f'<details><summary>Controller tape · {count_label(total, "event")}</summary>'
                 f'{tape(step)}</details>' if total else "")
    state = "outcome" if step["passed"] else "outcome failure"
    return f"""
<section class="step" id="{target}" aria-labelledby="{target}-title">
  <div class="step-heading">
    <span class="step-number" aria-label="Step {number}">{number}</span>
    <h3 id="{target}-title" tabindex="-1">{goal}</h3>
  </div>
  <div class="step-body">
    <div class="step-copy">
      {choices(step)}
      {input_budget(step, model_data)}
      <p class="{state}">{escape(outcome)}</p>
      {account_change(step)}
    </div>
    {screen_region}
  </div>
  <div class="step-evidence">{tape_html}{evidence(step, model_data)}</div>
</section>"""


def practice_download(report):
    if not report.get("checkpoint"):
        return ""
    # Only distribute test fixtures already checked into the acceptance archives.
    root = HERE.parents[3]
    source = local_file(root, report["checkpoint"])
    allowed = (root / "acceptance/undertaking-first-shift/lessons",
               root / "acceptance/undertaking-hours/release/journals")
    check(source.suffix == ".sav" and any(source.is_relative_to(base) for base in allowed),
          "The starting journal must be a project practice file")
    data = source.read_bytes()
    check(len(data) == 8192 and sha256(data).hexdigest() == report["checkpoint_sha256"],
          "The starting journal does not match this replay")
    link = "data:application/octet-stream;base64," + b64encode(data).decode("ascii")
    return f'<a class="practice-save" download="{escape(source.name)}" href="{link}">Download starting save · 8 KiB</a>'


def practice_copy(download):
    if not download:
        return ('<p class="practice-help">Use a fresh copy of Undertaking.html. If the title offers Resume, '
                'open a separate private browser window for this practice run. Keep your own save.</p>')
    return (download + '<p class="practice-help">Save any game you want to keep first. In Undertaking.html, choose '
            '<strong>Guide &amp; journal</strong>, then <strong>Import .sav</strong>. Choose this file and '
            '<strong>Open copy &amp; restart</strong>. Start the buttons below at the title screen.</p>')


def comparison(name, goal, source, runs):
    """Show a different route from the same journal, after the scripted solution."""
    if not runs or not goal["passed"]:
        return ""

    def shot(route, screen, caption, **expected):
        record = runs[route]
        check(record["fixture_sha256"] == goal["checkpoint_sha256"], f"{route} started at another journal")
        check(record["checks"] and all(row["passed"] for row in record["checks"]), f"{route} failed")
        item = record["captures"][screen]
        check(all(item[k] == v for k, v in expected.items()), f"{route} changed at {screen}")
        image = encode_png(local_file(source.parent / route, item["lcd"]), item["sha256"])
        return image_card(image, caption, caption)

    if name == "fund-patrol-after-vault":
        title = "Can I move the money first?"
        note = ("Yes. The two purchases cost $30. After comparing the court and vault, press B to return to "
                "the mine. Choose Mine works, then Send spare cash. Move $14 to the House first. "
                "You can now buy the vault and hire the patrol without seeing the $3 shortfall.")
        pictures = shot("patrol-prefund", "sent", "Before either purchase, the House has $41.", cash=41, works=0)
        pictures += shot("patrol-prefund", "final", "Both routes leave $11 in the House and $14 in the mine.",
                         cash=11, works=8, patrol=2, quarter=3)
    elif name == "lend-to-eberl-and-collect":
        title = "How we checked Eberl’s repayment"
        note = ("The shift report shows Eberl’s $37 payment and your $11 profit. To test the report, we also "
                "ran four shifts from the same save without signing. On Shift 26 the House gained $43 in that run "
                "and $80 in the signed run. The difference confirms the $37 payment.")
        pictures = shot("loan-control", "shift-twenty-six", "Cancelled. The House finishes with $281.",
                        cash=281, turn=26, leverage=0)
        pictures += shot("loan-offers", "shift-twenty-six", "Signed. The House finishes with $292.",
                         cash=292, turn=26, leverage=1)
    else:
        return ""
    return (f'<aside class="alternate"><h3>{escape(title)}</h3><p>{escape(note)}</p>'
            f'<div class="alternate-screens">{pictures}</div></aside>')


def chapter(report, annotation, model, download, alternate):
    name = report["journey"]
    group, title, outcome, prompt = annotation
    title, outcome, prompt = map(escape, (title, outcome, prompt))
    marker = "Complete" if report["passed"] else "Replay stopped"
    if not report["passed"]:
        outcome = "The controller run stopped before reaching its goal."
    starting_status = "Archived journal" if report.get("checkpoint") else "Fresh cartridge"
    links = "".join(
        f'<li><a href="#{name}/{step["id"]}">{escape(step["goal"])}</a></li>' for step in report["steps"]
    )
    steps = "".join(step_html(report, step, i, model) for i, step in enumerate(report["steps"], 1))
    card = (f'<li><a class="index-card" href="#{name}">'
            f'<span class="card-title">{title}</span><span class="card-description">{outcome}</span>'
            f'<span class="card-meta">{count_label(len(report["steps"]), "step")} · {marker}'
            '<span aria-hidden="true"> ↗</span></span></a></li>')
    source = {
        key: report.get(key)
        for key in ("checkpoint", "checkpoint_sha256", "checkpoint_unchanged", "sessions", "controller_reports")
        if key in report
    }
    playtest = (f'<a href="#playtest/{name}">Blind playtest case</a>' if name in CASE_SLUGS else "")
    page = f"""
<article class="chapter" id="{name}" aria-labelledby="{name}-title">
  <nav class="chapter-links" aria-label="Journey navigation">
    <a class="chapter-back" href="#journeys">← All journeys</a>{playtest}
  </nav>
  <header class="chapter-head">
    <p class="kicker">{escape(group)} <span>·</span> {marker}</p>
    <h2 id="{name}-title" tabindex="-1">{title}</h2>
    <p class="chapter-outcome">{outcome}</p>
    <h3 class="kicker">Starting position · {starting_status}</h3>
    <p>{escape(report["actor"])}. {escape(report["initial_conditions"])}.</p>
    {practice_copy(download)}
    <p class="play-note">Follow the buttons in order. Tap once unless a count or hold is shown. Match your screen to the picture. The test counts presses to catch detours. The game has no button limit.</p>
    <details class="step-index"><summary>Jump to a step</summary><ol>{links}</ol></details>
  </header>
  {steps}
  {alternate}
  <aside class="review-note"><h3>Review the route</h3><p>{prompt}</p></aside>
  <details class="chapter-evidence"><summary>Starting journal and power-on sessions</summary>{dump(source)}</details>
  <nav aria-label="Journey navigation" class="chapter-return chapter-links">
    <a href="#journeys">← All journeys</a>{playtest}
  </nav>
</article>"""
    return group, card, page


def build(journeys, conformance_path, alternatives=None):
    summary = read_json(journeys / "summary.json")
    for key in ("rom_sha256", "symbols_sha256"):
        check(re.fullmatch(r"[0-9a-f]{64}", summary[key]), f"Invalid {key} in summary")
    runs = {}
    if alternatives is not None:
        other = read_json(alternatives)
        check(other["passed"] and other["rom_sha256"] == summary["rom_sha256"] and
              other["noi_sha256"] == summary["symbols_sha256"], "Alternate playtests differ from the book")
        runs = other["routes"]
    conformance = read_json(conformance_path) if conformance_path else None
    model = {}
    if conformance is not None:
        check(conformance["schema"] == "undertaking.goal-conformance/v1", "Unknown conformance schema")
        matching_run(summary, conformance, "Conformance")
        check(conformance.get("passed") is True, "Transition conformance did not pass")
        check(conformance["itineraries_sha256"] == summary["itineraries_sha256"] and
              conformance["journey_summary_sha256"] == sha256((journeys / "summary.json").read_bytes()).hexdigest(),
              "Conformance and player journeys came from different runs")
        for name, result in summary["journeys"].items():
            record = local_file(journeys, result["report"])
            check(conformance["reports_sha256"][name] == sha256(record.read_bytes()).hexdigest(),
                  f"{name} changed after conformance was checked")
        model = conformance["objective_matrix"]
    check(summary["journeys"], "The run has no journeys")
    reports = {
        name: load_journey(journeys, summary, name, result)
        for name, result in summary["journeys"].items()
    }
    downloads = {name: practice_download(report) for name, report in reports.items()}
    playtest_index, playtest_cases = playtest_links(HERE.parent / "PLAYTEST.md", downloads)
    chapters = []
    index = defaultdict(list)
    for name in dict.fromkeys((*CHAPTERS, *reports)):
        if name not in reports:
            continue
        report = reports[name]
        annotation = CHAPTERS.get(name, ("Other journeys", report["goal"], "", "Where would you look for the next action?"))
        if name in model:
            recorded_steps = {step["id"] for step in report["steps"]}
            check(model[name]["goal"] == report["goal"] and set(model[name]["milestones"]) == recorded_steps,
                  f"Conformance does not match the milestones for {name}")
        extra = comparison(name, report, alternatives, runs)
        group, card, page = chapter(report, annotation, model.get(name), downloads[name], extra)
        index[group].append(card)
        chapters.append(page)
    groups = "".join(
        f'<section class="intent"><h3>{escape(group)}</h3><ul>{"".join(cards)}</ul></section>'
        for group in (*GROUPS, "Other journeys") if (cards := index[group])
    )
    preview = next((step for report, key in (
        (reports.get("logistics-and-rail-fares"), "keep-track"),
        (reports.get("deed-drum-and-return"), "sign-deed"),
    ) if report for step in report["steps"] if step["id"] == key and step.get("image")), None)
    if preview is None:
        preview = next((step for report in reports.values() for step in report["steps"] if step.get("image")), None)
    hero = (image_card(preview["image"], "Native cartridge LCD", preview["goal"]) if preview else "")
    status = "Complete controller runs" if summary["passed"] else "Replay failures recorded"
    run_data = {key: summary[key] for key in ("rom_sha256", "symbols_sha256", "emulator", "emulator_version")}
    if conformance is not None:
        run_data["transition_proof"] = {
            "passed": conformance["passed"],
            "routes_in_proof": sorted(model),
            "checks": conformance["contract_checks"],
        }
    return Template((HERE / "book.html").read_text(encoding="utf-8")).substitute(
        styles=(HERE / "book.css").read_text(encoding="utf-8"),
        script=(HERE / "book.js").read_text(encoding="utf-8"),
        hero=hero, groups=groups, chapters="".join(chapters), source=dump(run_data),
        playtest_entry='<a class="playtest-entry" href="#playtest">Open blind playtest</a>' if playtest_index else "",
        playtest_index=playtest_index, playtest_cases=playtest_cases,
        rom=escape(summary["rom_sha256"]), rom_prefix=escape(summary["rom_sha256"][:12]),
        route_count=count_label(len(reports), "journey"), status=status,
    )


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--journeys", type=Path, required=True, help="Runner output containing summary.json")
    parser.add_argument("--conformance", type=Path, help="Optional conformance.json for the same run")
    parser.add_argument("--alternatives", type=Path, help="Same-ROM independent playtest report")
    parser.add_argument("--output", type=Path, required=True, help="Standalone HTML file to write")
    args = parser.parse_args()
    try:
        document = build(args.journeys, args.conformance, args.alternatives)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(re.sub(r"(?m)^[ \t]+$", "", document), encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Journey book: {error}\n")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
