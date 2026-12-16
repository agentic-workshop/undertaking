"""Rebuild the Undertaking review-ROM source lineage inventory."""
import argparse
import collections
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
HEAD = "1ae353b3f2e207c821ce4bbd9726cd9e2060083a"
REVIEW = "6e8035b7847d1474acf489efd667ae7ebaa4ac840e2c9641a0a58f0804c0e1f6"
POWER = "49d1a0f7c05f2cb5da0dceb700c09ce6f79b9df1a07854e83335e97f4e901b24"
ACCEPTANCE = ROOT / "acceptance"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(*args, check=True):
    return subprocess.run(
        ["git", *args], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=check
    )


def campaign_path(path):
    return path if path.startswith("mine/") else "mine/campaign/" + path


def source(zip_file):
    return {
        name: zip_file.read(name)
        for name in zip_file.namelist()
        if name.startswith("mine/") and not name.endswith("/")
    }


def scopes(lines, name):
    """Find whole named C functions, named clauses, or explicit source lines."""
    if not name:
        return [(0, len(lines))]
    result = []
    if name.startswith("case "):
        for start, line in enumerate(lines):
            if not re.match(r"\s*" + re.escape(name) + r"\s*:", line):
                continue
            if re.search(r"break;|return", line):
                result.append((start, start + 1))
                continue
            indent = len(line) - len(line.lstrip())
            end = next(
                (i for i in range(start + 1, len(lines))
                 if lines[i].startswith(" " * indent + "case ")
                 or lines[i].startswith(" " * indent + "default:")
                 or lines[i].startswith(" " * max(0, indent - 4) + "}")),
                len(lines),
            )
            result.append((start, end))
        return result
    if name.startswith("block "):
        for start, line in enumerate(lines):
            if name.removeprefix("block ") not in line:
                continue
            depth = 0
            opened = False
            for end in range(start, len(lines)):
                fragment = lines[end]
                opened = opened or "{" in fragment
                depth += fragment.count("{") - fragment.count("}")
                if opened and depth == 0:
                    result.append((start, end + 1))
                    break
        return result
    literal = name.startswith("PG_") or " " in name or not re.fullmatch(r"[a-zA-Z_]\w*", name)
    for start, line in enumerate(lines):
        if literal and name not in line:
            continue
        if not literal and not re.match(
            r"^(?=[^=;]*\b" + re.escape(name) + r"\s*\()[^;]*$", line
        ):
            continue
        if not literal or name.startswith("export function") or name.startswith("enum "):
            end = next((i + 1 for i in range(start + 1, len(lines))
                        if lines[i].startswith("}")), len(lines))
            result.append((start, end))
        else:
            result.append((start, start + 1))
    return result


def git_blame(path, current, directory, commits):
    if git("cat-file", "-e", f"{HEAD}:{path}", check=False).returncode:
        return {}
    snapshot = directory / path.replace("/", "_")
    snapshot.write_bytes(current)
    data = git(
        "blame", "--line-porcelain", "--contents", str(snapshot), HEAD, "--", path
    ).stdout.decode()
    line_to_commit = {}
    for row in data.splitlines():
        match = re.fullmatch(r"([0-9a-f]{40}) \d+ (\d+)(?: \d+)?", row)
        if match:
            sha, line = match.groups()
            line_to_commit[int(line)] = sha if int(sha, 16) else None
            if int(sha, 16) and sha not in commits:
                metadata = git("show", "-s", "--format=%aI%n%cI%n%at%n%s", sha).stdout.decode()
                authored, committed, epoch, subject = metadata.rstrip("\n").split("\n", 3)
                commits[sha] = {
                    "authored": authored, "committed": committed, "authored_epoch": int(epoch),
                    "subject": subject,
                }
    return line_to_commit


def body(text, name):
    if text is None:
        return []
    lines = text.decode().splitlines()
    return [tuple(lines[start:end]) for start, end in scopes(lines, name)]


def segment(path, name, review, clock, power, revision, blame, commits):
    current = review[path]
    lines = current.decode().splitlines()
    ranges = scopes(lines, name)
    assert ranges, f"{path}: {name}"
    pieces = [tuple(lines[start:end]) for start, end in ranges]
    earlier = {key: body(content.get(path), name) for key, content in
               [("qualified_clock", clock), ("qualified_power_menu", power), ("git_head", revision)]}
    same = [key for key, fragment in earlier.items() if pieces == fragment]
    # Search the current source for new/corrected lines, without assigning
    # a wall-clock date to uncommitted changes or a file-wide edit.
    committed = collections.Counter()
    uncommitted = 0
    for start, end in ranges:
        for index in range(start, end):
            line = lines[index].strip()
            if not line or line in ("{", "}") or line.startswith(("//", "/*", "*")):
                continue
            sha = blame.get(index + 1)
            if sha:
                committed[sha] += 1
            else:
                uncommitted += 1
    latest = max(committed, key=lambda sha: commits[sha]["authored_epoch"], default=None)
    if "git_head" in same:
        phase = "committed"
    elif "qualified_clock" in same:
        phase = "clock"
    elif "qualified_power_menu" in same:
        phase = "power-menu"
    else:
        phase = "review"
    return dict(
        file=path,
        anchor=name or None,
        lines=[[start + 1, end] for start, end in ranges],
        sha256=digest(current),
        phase=phase,
        same_as=same,
        last_authored_commit=latest,
        retained_line_commits=dict(committed),
        uncommitted_nonblank_code_lines=uncommitted,
        changed_since_git_head=pieces != earlier["git_head"],
        changed_since_clock=pieces != earlier["qualified_clock"],
        changed_since_power_menu=pieces != earlier["qualified_power_menu"],
    )


def inspect_reports(archive, ids):
    evidence = {}
    found = collections.defaultdict(set)
    with ZipFile(archive) as reports:
        for path in sorted(reports.namelist()):
            data = reports.read(path)
            report = json.loads(data)
            assert report["rom_sha256"] == REVIEW, path
            pages = set()
            def walk(value):
                if isinstance(value, dict):
                    for key, child in value.items():
                        if key == "page" and type(child) is int and child in ids:
                            pages.add(ids[child])
                        elif key == "page" and isinstance(child, str):
                            page = child if child.startswith("PG_") else f"PG_{child}"
                            page = {"PG_LESSON": "PG_HOURS_REVIEW",
                                    "PG_OVERVIEW": "PG_CLAUSE"}.get(page, page)
                            if page in ids.values():
                                pages.add(page)
                        else:
                            walk(child)
                elif isinstance(value, list):
                    for child in value:
                        walk(child)
            walk(report)
            for page in pages:
                found[page].add(path)
            evidence[path] = {"sha256": digest(data), "album_pages": sorted(pages)}
    return evidence, {page: sorted(paths) for page, paths in found.items()}


def prior_controls(check_archive):
    pages = collections.defaultdict(dict)
    counts = {}
    with ZipFile(check_archive) as checks:
        for mode in ("full", "half", "quarter"):
            path = f"Checks/sweep-{mode}/report.json"
            data = checks.read(path)
            report = json.loads(data)
            assert report["rom_sha256"] == POWER
            counts[mode] = dict(
                states=len(report["states"]), edges=len(report["edges"]), forms=len(report["forms"]),
                pending=report["pending"], faults=len(report["faults"]), sha256=digest(data)
            )
            for observation in report["states"]:
                page = "PG_" + observation["page"]
                page = {"PG_OVERVIEW": "PG_CLAUSE", "PG_LESSON": "PG_HOURS_REVIEW"}.get(page, page)
                record = pages[page].setdefault(mode, {
                    "states": 0, "paint": [], "titles": [], "tab_strips": [], "example_route": None,
                })
                record["states"] += 1
                for key, value in [
                    ("paint", observation["paint"]), ("titles", observation.get("title")),
                    ("tab_strips", observation.get("tab_labels"))
                ]:
                    if value is not None and value not in record[key]:
                        record[key].append(value)
                if record["example_route"] is None:
                    record["example_route"] = observation["route"]
    return counts, pages


def read_surfaces():
    result = []
    for line in (HERE / "surfaces.txt").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        label, name, state, display, anchors, issue = line.split("|")
        refs = []
        for item in anchors.split(","):
            path, _, anchor = item.partition(":")
            refs.append((campaign_path(path), anchor))
        result.append((label, name, state, display, refs, issue))
    return result


def verify_coverage(rows, review, current_reports):
    album = review["mine/campaign/album.h"].decode()
    ids = re.findall(r"\bPG_\w+\b", album.split("enum Page {", 1)[1].split("};", 1)[0])
    layout = review["mine/campaign/menu/layout.h"].decode()
    aliases = dict(re.findall(r"^#define (PG_\w+) (PG_\w+)$", layout, re.M))
    field = review["mine/src/fsm.def"].decode()
    states = re.findall(r"^MINE_STATE\(MINE_FSM_INTERACTION, (\w+),", field, re.M)
    expected = set(ids + list(aliases) + states + ["PG_SETTINGS"])
    indexed = [row[0] for row in rows]
    assert len(indexed) == len(set(indexed)), "duplicate IDs"
    assert expected == {x for x in indexed if x.startswith(("PG_", "MINE_INTERACTION_"))}, (
        sorted(expected - set(indexed)), sorted(set(indexed) - expected)
    )
    for alias, target in aliases.items():
        assert target in ids, (alias, target)
    assert current_reports["opening/opening.json"]["album_pages"], "missing review observation"
    return ids, aliases, states


def command_inventory(review, power):
    values = {
        "OP_BACK": "Album Back. Controller B has additional hold and special-map paths.",
        "OP_ATLAS": "Open Region focused on a campaign place.",
        "OP_HERE": "Return to the current place and clear the history.",
        "OP_DESK": "Push Core as a detour.",
        "OP_ENTER": "Enter the mine, visit a named station or return to live focus.",
        "OP_SOUND": "Toggle sound and acknowledge with a tone.",
        "OP_HOME": "Reserved number with no Hours handler or generated row.",
        "OP_READ": "Open inline reading. Intercepted by menu_read_key.",
        "OP_SAVE": "Save or bookmark. Stage replacement before overwriting.",
        "OP_LOAD": "Restore a verified record, with place or terminal-state routing.",
        "OP_LEAVE": "Open deed selection with the requested tutorial state.",
        "OP_NEW": "Start the new/replayed/surveyed deed.",
        "OP_ACCEPT": "Return from the quotation, then apply the signed order.",
        "OP_STREET": "Open a ward locally or review travel to the city.",
        "OP_ADVANCE": "Reserved number with no Hours handler or generated row.",
        "OP_TOWN": "Open city map locally or review travel.",
        "OP_CODEX": "Open the illustrated Codex in the album.",
        "OP_PLAN": "Open Region with a pending railway anchor.",
        "OP_LOCATE": "Locate a lot on the city map while in Saint Orra.",
        "OP_TUTOR": "Open a named lesson or toggle tutorial tips.",
        "OP_STATION": "Open Region focused on a station.",
        "OP_TRACE": "Open a temporary route trace and retain the original focus.",
        "OP_RULE": "Non-Hours trial toggle, inactive in Hours.",
        "OP_SIGN_RULES": "Non-Hours trial signature. Reused by OP_COMMAND in Hours.",
        "OP_ACTION": "Base of the direct economic-operation range at 128.",
        "OP_REVIEW": "Base of the staged Review range at 192.",
        "OP_COMMAND": "Open Mine commands from Core. Alias of OP_SIGN_RULES.",
        "OP_LAYOUT": "Retired Power Menu command. Its numeric OP_RULE value is inactive in Hours.",
    }
    album = review["mine/campaign/album.h"].decode().split("enum MenuOp {", 1)[1].split("};", 1)[0]
    names = list(dict.fromkeys(re.findall(r"\bOP_\w+\b", album)))
    rules = review["mine/campaign/menu/layout.h"].decode()
    aliases = dict(re.findall(r"^#define (OP_\w+) (OP_\w+)$", rules, re.M))
    former_rules = power["mine/campaign/menu/layout.h"].decode()
    assert "#define PG_SETTINGS PG_TERMS" in former_rules and "#define OP_LAYOUT OP_RULE" in former_rules
    assert "PG_SETTINGS" not in rules and "OP_LAYOUT" not in rules
    assert values.keys() == set(names) | aliases.keys() | {"OP_LAYOUT"}
    return values


def tab_inventory(review):
    campaign = "mine/campaign/"
    legacy_path = campaign + "hours/scroll.c"
    hours_path = campaign + "hours/hours_pages.c"
    paper_path = campaign + "menu/paper.c"
    legacy = review[legacy_path].decode().split("static const Subjects subjects[]=", 1)[1].split("};", 1)[0]
    known = {}
    for page, count, labels in re.findall(r'\{ (PG_\w+),\s+(\d+), \{([^}]+)\}', legacy):
        strips = re.findall(r'"([^"]+)"', labels)
        assert len(strips) == int(count), page
        known[page] = {"strips": [strips], "source": legacy_path}

    labels = {
        "PG_DESK": [["Go", "Staff", "Work", "Trade", "Guide"]],
        "PG_CABINET": [["House", "Accounts", "Politics"]],
        "PG_MANUAL": [["A-E", "F-L", "M-R", "S-Z"], []],
        "PG_SHEET": [["State", "Work", "Risk", "Orders"], []],
        "PG_OFFICE": [["Foundry", "Wards", "Moor", "Watch"], []],
        "PG_CANDIDATES": [["Mine", "Rail", "Ward", "Portraits"]],
        "PG_APPEAL": [["Gaols", "Heights"], ["Witness", "Ruling"]],
        "PG_FACTIONS": [["Families", "Institutions"]],
        "PG_FACTION": [["Terms", "Record"]],
        "PG_HOURS_MARKET": [["Forecast", "Rates"]],
        "PG_SUPPLY": [["Bunker", "Standing bid"]],
        "PG_RISK": [["Forecast", "Defences"]],
        "PG_SECURITY": [["Permanent works", "Gear"]],
        "PG_CREWS": [["Crew", "Stations"]],
        "PG_HOURS_DISPATCH": [["Orders", "Drills"]],
        "PG_CASES": [["Bell", "Stag", "Moth", "Petitions"]],
        "PG_TREASURY": [["Bell", "Stag", "Moth", "Petitions"]],
        "PG_SCIENCE": [["Eng", "Wks", "Ind", "Cap", "Svc", "State"]],
    }
    hours = review[hours_path].decode()
    tab_count = hours.split("uint8_t hours_tabs(", 1)[1].split("uint8_t hours_chunks(", 1)[0]
    assert labels.keys() == set(re.findall(r"case (PG_\w+):", tab_count)), "uncatalogued Hours tab strip"
    for page, strips in labels.items():
        known[page] = {"strips": strips, "source": hours_path}
    known["PG_HELP"]["inactive"] = True
    known["PG_CONFIRM"] = {"strips": [["Review", "Terms"]], "source": paper_path}
    known["PG_RIDE"] = {"strips": [["Journey", "Terms"]], "source": paper_path}
    return dict(sorted(known.items()))


def view_table(inventory):
    labels = {
        "committed": "Git", "clock": "Clock", "power-menu": "Power Menu", "review": "Review",
    }
    output = [
        "# View ledger", "",
        "The lineage column names the newest surviving implementation among the anchors for that row."
        " It links to the corresponding source files. A shared renderer can be newer than the "
        "page content. The [audit guide](README.md) defines each layout and lineage label. "
        "Exact snapshot ranges and every supporting anchor are in [the inventory](inventory.json).",
        "",
    ]
    groups = [
        ("Album IDs, in numeric order", lambda identifier: identifier.startswith("PG_")),
        ("Title, opening and mine", lambda identifier: not identifier.startswith(("PG_", "NAV_"))),
        ("Navigation and input", lambda identifier: identifier.startswith("NAV_")),
    ]
    for title, includes in groups:
        output.extend([
            "## " + title, "",
            "| ID and player view | State | Layout | Lineage and source | Audit point |",
            "| --- | --- | --- | --- | --- |",
        ])
        for row in inventory["surfaces"]:
            if not includes(row["id"]):
                continue
            phase = row["last_anchor_phase"]
            anchors = [a for a in row["anchors"] if a["phase"] == phase]
            relevant = list(dict.fromkeys(a["file"] for a in anchors))
            links = [f"[{Path(file).name}](../../../{file})" for file in relevant[:2]]
            lineage = labels[phase]
            candidate_commits = [a["last_authored_commit"] for a in anchors if a["last_authored_commit"]]
            if phase == "committed" and candidate_commits:
                commits = inventory["commits"]
                commit = max(candidate_commits, key=lambda sha: commits[sha]["authored_epoch"])
                lineage += f" `{commit[:7]}` ({commits[commit]['authored'][:10]})"
            output.append(
                f"| `{row['id']}` · {row['title']} | {row['state']} | {row['profile']} | "
                f"{lineage} · {', '.join(links)} | {row['audit_point']} |"
            )
        output.append("")
    output.extend([
        "## Subject tabs", "",
        "Left/Right changes a subject strip. An empty variant indicates an applicable reference "
        "with one subject, so the renderer omits the strip. The Codex and Quill lessons page "
        "vertically and have no subject tabs.", "",
        "| Page ID | Tab labels | Definition |",
        "| --- | --- | --- |",
    ])
    for page, tab in inventory["tab_strips"].items():
        labels = " / ".join(", ".join(strip) if strip else "No strip" for strip in tab["strips"])
        if tab.get("inactive"):
            labels += " (inactive in Hours)"
        path = tab["source"]
        output.append(f"| `{page}` | {labels} | [{Path(path).name}](../../../{path}) |")
    output.append("")
    return "\n".join(output)


def build():
    releases = {
        "clock": ACCEPTANCE / "undertaking-shift-clock/release/Undertaking-Clock-Edition-546c5bca-source.zip",
        "power": ACCEPTANCE / "undertaking-navigation/release/Undertaking-Power-Menu-49d1a0f7-source.zip",
        "power_checks": ACCEPTANCE / "undertaking-navigation/release/Undertaking-Power-Menu-49d1a0f7-checks.zip",
    }
    with ZipFile(releases["clock"]) as data:
        clock = source(data)
    with ZipFile(releases["power"]) as data:
        power = source(data)
    with ZipFile(HERE / "review-overlay.zip") as data:
        review = power | source(data)
        authority = json.loads(data.read("review-link.json"))
        frozen = json.loads(data.read("audited-source-sha256.json"))
    assert authority["rom_sha256"] == REVIEW
    assert all(digest(review[path]) == sha for path, sha in frozen.items()), "review source mismatch"
    rows = read_surfaces()
    ids = re.findall(
        r"\bPG_\w+\b",
        review["mine/campaign/album.h"].decode().split("enum Page {", 1)[1].split("};", 1)[0],
    )
    current, seen = inspect_reports(HERE / "review-traces.zip", dict(enumerate(ids)))
    ids, aliases, field = verify_coverage(rows, review, current)
    commands = command_inventory(review, power)
    tabs = tab_inventory(review)
    previous, history = prior_controls(releases["power_checks"])
    paths = {path for row in rows for path, _ in row[4]}
    assert paths <= frozen.keys(), "source anchor outside frozen overlay manifest"
    commits, blame, revision = {}, {}, {}
    with tempfile.TemporaryDirectory() as temp:
        for path in sorted(paths):
            blame[path] = git_blame(path, review[path], Path(temp), commits)
            contents = git("show", f"{HEAD}:{path}", check=False)
            if not contents.returncode:
                revision[path] = contents.stdout
        inventory = []
        for label, title, state, view, refs, issue in rows:
            anchors = [segment(path, name, review, clock, power, revision, blame[path], commits)
                       for path, name in refs]
            phase = max((a["phase"] for a in anchors),
                        key=["committed", "clock", "power-menu", "review"].index)
            id_value = ids.index(aliases.get(label, label)) if aliases.get(label, label) in ids else None
            inventory.append(dict(
                id=label, code=id_value, alias_of=aliases.get(label), title=title,
                state=state, profile=view, last_anchor_phase=phase, anchors=anchors, audit_point=issue,
                review_named_page_reports=seen.get(aliases.get(label, label), []),
                power_menu_sweeps=history.get(aliases.get(label, label), {}),
            ))
    return dict(
        review_rom=REVIEW, review_symbols=authority["symbols_sha256"], git_head=HEAD,
        phase_order=["committed", "clock", "power-menu", "review"],
        predecessor_artifacts={
            name: {"path": str(path.relative_to(ROOT)), "sha256": digest(path.read_bytes())}
            for name, path in releases.items()
        },
        coverage={"album_ids_including_sentinels": len(ids), "current_aliases": aliases,
                  "field_interaction_ids": len(field), "catalogued_surfaces": len(inventory),
                  "menu_names_including_reuse_and_retired": len(commands),
                  "tabbed_page_ids_including_inactive": len(tabs),
                  "review_report_count": len(current), "review_named_page_count": len(seen)},
        commits=dict(sorted(commits.items())),
        review_reports=current, power_menu_sweep_counts=previous, surfaces=inventory,
        menu_commands=commands, tab_strips=tabs,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="refresh inventory.json after an audit edit")
    args = parser.parse_args()
    result = build()
    inventory = HERE / "inventory.json"
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    ledger = HERE / "VIEWS.md"
    table = view_table(result)
    if args.write:
        inventory.write_text(rendered)
        ledger.write_text(table)
    else:
        assert inventory.read_text() == rendered, "inventory differs, or Git history is incomplete"
        assert ledger.read_text() == table, "view ledger differs"
    print(json.dumps(result["coverage"], indent=2))


if __name__ == "__main__":
    main()
