"""The reviewed route for each milestone, independent of the navigation helpers."""

from dataclasses import dataclass
import json
from pathlib import Path

TABLE = Path(__file__).with_name("itineraries.tsv")
ACCOUNT = ("cash", "receipts", "expenses", "turn", "quarter", "where", "active")
BUTTONS = {"a", "b", "select", "start", "left", "right", "up", "down", "a+b", "hold-b"}


@dataclass(frozen=True)
class Expected:
    milestone: str
    maximum: int
    path: tuple
    authorizations: tuple
    buttons: tuple = ()
    account: tuple = ()
    results: tuple = ()


def read(path=TABLE):
    routes, group = {}, None
    for n, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            group = line[1:-1]
            if not group or group in routes:
                raise ValueError(f"{path.name} line {n} needs a unique objective")
            routes[group] = []
            continue
        name, limit, path_names, acts, moves, ledger, outcomes = line.split("\t")
        keys = tuple(moves.split())
        account = tuple(map(int, ledger.split()))
        required = json.loads(outcomes) if outcomes != "-" else {}
        if (group is None or not name.strip() or not path_names.strip() or not acts.strip()
                or not keys or len(keys) != int(limit) or not set(keys) <= BUTTONS
                or len(account) != len(ACCOUNT) or not 0 <= account[4] <= 3 or min(account) < 0
                or not isinstance(required, dict) or not all(k.strip() for k in required)):
            raise ValueError(f"Invalid review row at {path.name} line {n}")
        if any(row.milestone == name for row in routes[group]):
            raise ValueError(f"{group} repeats {name}")
        rows = tuple(acts.split()) if acts != "-" else ()
        routes[group].append(Expected(name, int(limit), tuple(path_names.split()), rows, keys,
                                      account, tuple(required.items())))
    if not routes or not all(routes.values()):
        raise ValueError("Each objective needs a route")
    for goal, steps in routes.items():
        if not any(row.results for row in steps):
            raise ValueError(f"{goal} needs a required gameplay result")
    return routes


def check_step(name, row, step, buttons):
    """Bind the actual press order, destination ledger and game facts to the independent review."""
    tag = name + "/" + row.milestone
    if row.buttons and row.buttons != tuple(buttons):
        raise ValueError(f"{tag} changed the controls. Expected {row.buttons}, saw {tuple(buttons)}")
    if row.account:
        for key, expected in zip(ACCOUNT, row.account):
            observed = step["account_after"][key]
            if type(observed) is not int or observed != expected:
                raise ValueError(f"{tag} expected {key} {expected}, saw {observed!r}")
    for label, value in row.results:
        wanted = json.dumps(value, sort_keys=True)
        if not any(test["assertion"] == label and test["passed"] is True and
                   all(json.dumps(test[key], sort_keys=True) == wanted for key in ("expected", "seen"))
                   for test in step["assertions"]):
            raise ValueError(f"{tag} missing the reviewed result {label!r} = {value!r}")


def controls(sessions, milestone):
    return tuple(edge["button"] for session in sessions for edge in session["edges"]
                 if edge["milestone"] == milestone)


def authorization(edge, actions):
    """Resolve an accepted form against the order that was actually on display."""
    source = edge["source_context"]
    selected = edge.get("selection") or {}
    kind = edge["kind"]
    if source["page"] == "ORIGIN" and edge["button"] == "a":
        return "DEED"
    # Opening menus use the House controller, before Album forms exist.
    before = source.get("adjacent", {})
    after = edge["target_context"].get("adjacent", {})
    if source["page"] == "OPENING_LEDGER" and not before.get("loan") and after.get("loan"):
        if before["offer"] != after["loan"] or edge["button"] != "a":
            raise ValueError("Opening signature disagrees with the financing offer")
        return f'NOTE({after["loan"]})'
    if source["page"] == "FIELD_COMMAND" and not before.get("working") and after.get("working"):
        x, depth, _ = before["reticle"]
        return f"FIT_DRUM({x},{depth})"
    if kind in ("restore", "save"):
        return kind.upper()
    if kind == "exchange-sign":
        return f'{actions[source["code"]]}({source["ref"]},x{source["mark"] & 127})'
    if kind == "commit" and selected.get("command") == "OP_ACCEPT":
        order = f'{actions[source["code"]]}({source["arg"]})'
        if edge["target_context"]["page"] == "BAD":
            if edge["campaign_before"] != edge["campaign_after"]:
                raise ValueError("A refused order changed the campaign")
            return f'REFUSED_{order}'
        return order
    if kind == "commit" and selected.get("action"):
        return f'{selected["action"].removeprefix("ACT_")}({selected["arg"]})'
    if edge.get("isolated_commit") or kind in ("commit", "setting", "restart", "unknown-action"):
        raise ValueError(f'Unclassified authorization on {source["page"]} with {selected}')
    return None


def route(sessions, milestone, actions):
    pages, effects, count = [], [], 0
    for session in sessions:
        first = True
        for edge in session["edges"]:
            if edge["milestone"] != milestone:
                continue
            count += 1
            source, target = (edge[k + "_context"]["page"] for k in ("source", "target"))
            if first:
                if pages:
                    pages.append("REBOOT")
                pages.append(source)
                first = False
            if source != pages[-1]:
                raise ValueError(f"{milestone} did not continue from {pages[-1]}")
            if target != source:
                pages.append(target)
            effect = authorization(edge, actions)
            if effect is not None:
                effects.append(effect)
    return count, tuple(pages), tuple(effects)


def validate(name, steps, sessions, expected, actions):
    """Validate observed choices without walking, searching or rewriting the menu."""
    if [s["id"] for s in steps] != [s.milestone for s in expected]:
        raise ValueError(f"{name} omitted, added or reordered a required milestone")
    observed = [edge["milestone"] for session in sessions for edge in session["edges"]]
    sequence = [m for i, m in enumerate(observed) if i == 0 or m != observed[i - 1]]
    if sequence != [s.milestone for s in expected]:
        raise ValueError(f"{name} has an unclaimed or out-of-order controller input")
    reports = {}
    for step, row in zip(steps, expected):
        count, pages, effects = route(sessions, row.milestone, actions)
        prefix = name + "/" + row.milestone
        if pages != row.path:
            raise ValueError(f"{prefix} changed the screen sequence. Expected {row.path}, saw {pages}")
        if effects != row.authorizations:
            raise ValueError(f"{prefix} changed the signed orders. Expected {row.authorizations}, saw {effects}")
        if not 0 < count <= row.maximum:
            raise ValueError(f"{prefix} used {count} inputs. Reviewed limit is {row.maximum}")
        buttons = controls(sessions, row.milestone)
        check_step(name, row, step, buttons)
        reports[row.milestone] = dict(inputs=count, maximum=row.maximum, pages=pages, authorizations=effects,
                                      controls=buttons, account=dict(zip(ACCOUNT, row.account)),
                                      required_results=dict(row.results))
    return reports
