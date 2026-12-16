"""Check that goal ledgers agree with the native controller observations."""

HOUSE_WORDS = ("cash", "receipts", "expenses", "turn")
HOUSE_BYTES = ("where", "active")
WORD_MAX = 65535


def integer(value, label, maximum=None):
    if type(value) is not int or value < 0 or maximum is not None and value > maximum:
        bounds = f"0 to {maximum}" if maximum is not None else "a nonnegative integer"
        raise ValueError(f"{label}: expected {bounds}, saw {value!r}")
    return value


def house(data, label):
    if not isinstance(data, dict):
        raise ValueError(f"{label}: expected a House ledger")
    values = {key: integer(data.get(key), f"{label}.{key}", WORD_MAX) for key in HOUSE_WORDS}
    values.update((key, integer(data.get(key), f"{label}.{key}", 255)) for key in HOUSE_BYTES)
    values["quarter"] = integer(data.get("quarter"), f"{label}.quarter", 3)
    values["elapsed_quarters"] = 4 * values["turn"] + values["quarter"]
    return values


def reported_account(step, key):
    label = f"{step['id']} {key}"
    data = step[key]
    values = house(data, label)
    elapsed = integer(data.get("elapsed_quarters"), f"{label}.elapsed_quarters")
    if elapsed != values["elapsed_quarters"]:
        raise ValueError(f"{label}: turn and quarter give {values['elapsed_quarters']} elapsed quarters, saw {elapsed}")
    return values


def balance(before, after, label):
    receipts = after["receipts"] - before["receipts"]
    expenses = after["expenses"] - before["expenses"]
    cash = after["cash"] - before["cash"]
    if receipts < 0 or expenses < 0:
        raise ValueError(f"{label}: House lifetime totals went backwards")
    # A capped counter may understate the change, in only one direction.
    net = receipts - expenses
    unexplained_gain = cash > net and after["receipts"] != WORD_MAX
    unexplained_spend = cash < net and after["expenses"] != WORD_MAX
    if unexplained_gain or unexplained_spend:
        raise ValueError(f"{label}: House cash changed by {cash}, receipts less expenses changed by {net}")


def check_endpoint(step, edge, index, account, side):
    label = f"{step['id']} {side} of milestone"
    indices = edge.get("pad_events", ()) if edge else ()
    if not indices or edge["milestone"] != step["id"]:
        raise ValueError(f"{label}: missing physical controller edge")
    endpoint = indices[0 if side == "before" else -1]
    if type(endpoint) is not int or endpoint != index:
        raise ValueError(f"{label}: expected physical pad index {index}, saw {endpoint!r}")
    observed = house(edge[f"campaign_{side}"], f"{label} native ledger")
    for key, actual in observed.items():
        if account[key] != actual:
            raise ValueError(f"{label}: native {key} is {actual}, reported {account[key]}")


def check_step(step, last_edge, *, first_edge=None):
    """Bind a complete milestone's House account to its physical input span."""
    milestone = step["id"]
    first = integer(step.get("first_input"), f"{milestone} first_input")
    end = integer(step.get("next_input"), f"{milestone} next_input")
    if first >= end:
        raise ValueError(f"{milestone}: empty or reversed physical input span")
    before = reported_account(step, "account_before")
    after = reported_account(step, "account_after")
    if first_edge is not None:
        check_endpoint(step, first_edge, first, before, "before")
    check_endpoint(step, last_edge, end - 1, after, "after")
    balance(before, after, milestone)


def campaign(data, label):
    values = house(data, label)
    for key in ("seed", "extracted", "crafted", "borrowed"):
        integer(data.get(key), f"{label}.{key}", WORD_MAX)
    for key in ("home", "travelling", "ending", "route", "round"):
        integer(data.get(key), f"{label}.{key}", 255)
    inventory = data.get("inventory")
    if not isinstance(inventory, list) or not inventory:
        raise ValueError(f"{label}.inventory: expected native stock counts")
    for index, stock in enumerate(inventory):
        integer(stock, f"{label}.inventory[{index}]", 255)
    return values


def check_change(edge, before, after, changed, label):
    kind = edge["kind"]
    if kind in {"restore", "restart"}:
        command = "OP_LOAD" if kind == "restore" else "OP_NEW"
        if edge["button"] == "a" and (edge.get("selection") or {}).get("command") == command:
            return
    if (kind == "title-entry" and changed <= {"seed", "home"}
            and edge["source_context"]["page"] == "TITLE"
            and edge["target_context"]["page"] in {"ORIGIN", "RESUME"}):
        return
    if kind == "live-entry":
        contexts = (edge["source_context"], edge["target_context"])
        allowed = any(c["page"] == "FIELD" or "adjacent" in c for c in contexts)
    else:
        allowed = kind in {"commit", "deed-sign", "exchange-sign"} and edge["button"] == "a"
        allowed = allowed and edge["target_context"]["page"] != "BAD"
    if not allowed:
        raise ValueError(f"{label}: {kind} changed campaign fields {', '.join(sorted(changed))}")
    if after["elapsed_quarters"] < before["elapsed_quarters"]:
        raise ValueError(f"{label}: House clock went backwards")
    balance(before, after, label)


def check_session(record):
    """Check the ledger from this boot through each physical button group."""
    session = record["journey"]
    previous = record["boot_observation"]["campaign"]
    campaign(previous, f"{session} boot ledger")
    end = 0
    for index, edge in enumerate(record["edges"], 1):
        label = f"{session} edge {index} ({edge['milestone']}, {edge['button']})"
        frame = integer(edge.get("frame"), f"{label} frame")
        frames = integer(edge.get("elapsed_frames"), f"{label} elapsed frames")
        if frame < end:
            raise ValueError(f"{label}: physical input overlaps the previous observation")
        end = frame + frames
        before, after = (edge[f"campaign_{side}"] for side in ("before", "after"))
        opening = campaign(before, f"{label} before")
        closing = campaign(after, f"{label} after")
        if previous != before:
            fields = sorted(key for key in previous.keys() | before.keys() if previous.get(key) != before.get(key))
            raise ValueError(f"{label}: campaign changed between observed inputs in {', '.join(fields)}")
        if before != after:
            if not frames:
                raise ValueError(f"{label}: campaign changed without any elapsed frames")
            changed = {key for key in before.keys() | after.keys() if before.get(key) != after.get(key)}
            check_change(edge, opening, closing, changed, label)
        previous = after
