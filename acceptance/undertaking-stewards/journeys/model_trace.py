"""Observe the labelled controller model without steering the cartridge twice."""

import json

from driver import ROOT, load_source
from playtest import CAMPAIGN, E, intro

OBSERVER = load_source("goal_lts_observer", ROOT / "acceptance/undertaking-stewards/navigation/observe/sweep.py")
NATIVE = OBSERVER.native


def house_context(game):
    phase = game.house(intro.PAGE)
    ui_mode, panel = game.m[game.ui + 4:game.ui + 6]
    if phase == intro.FIELD:
        page = "TITLE" if ui_mode == 6 else "FIELD_COMMAND" if panel else "FIELD"
    elif phase in (intro.TOWN, intro.STATION, intro.VISIT):
        page = "OPENING_STREET"
    elif phase in (intro.BANK, intro.CLUB, intro.WELL, intro.OFFER, intro.SIGNED, intro.PAYOFF):
        page = "OPENING_LEDGER"
    else:
        page = "OPENING"
    state = dict(page=page, raw_page=game.page, history=[], depth=0,
                 where=game.r("where"), active=game.r("active"))
    state["adjacent"] = dict(house_phase=phase, ui_mode=ui_mode, panel=panel,
                             site=game.house(intro.SITE), cursor=game.house(intro.CURSOR),
                             condition=game.house(intro.CONDITION),
                             offer=game.house(intro.OFFER_ID), loan=game.house(intro.LOAN),
                             balance=game.house(intro.DUE), working=bool(game.r("ready")))
    if phase == intro.FIELD and page != "TITLE":
        state["adjacent"].update(reticle=list(game.m[game.ui:game.ui + 3]),
                                 selected_action=game.m[game.ui + 3])
    key = ("FIELD", state["where"], state["active"]) if page == "FIELD" else (page, *([0] * 10))
    return dict(context=state, key=key, picked=None, position=OBSERVER.campaign(game), controls=[])


def observe(game):
    if game.house(intro.PAGE) != CAMPAIGN:
        return house_context(game)
    context = OBSERVER.context(game)
    state = NATIVE.read_state(game)
    context.update({k: state[k] for k in ("options", "lines", "title", "tab_labels", "tabs", "leaves")})
    # Prove the entry is painted in the current viewport, even after a
    # long scroll, before trusting the option table. Other controllers
    # (e.g. the map cursor) have their own witnesses in the goal scripts.
    layout = None
    if state["paint"] in (NATIVE.LIST, NATIVE.FORM):
        faults = (NATIVE.check_list if state["paint"] == NATIVE.LIST else NATIVE.check_form)(game, state)
        if faults:
            raise AssertionError((state["page"], state["cursor"], faults))
        layout = {k: state[k] for k in ("paint", "offset", "top", "visible", "cursor", "focus")}
    return dict(context=context, key=NATIVE.signature(game), layout=layout,
                picked=OBSERVER.selection(game), position=OBSERVER.campaign(game),
                controls=game.options())


def kind(source, target, pressed, picked):
    a, b = source["page"], target["page"]
    if a == "TITLE" and b in ("RESUME", "ORIGIN"):
        return "title-entry"
    if "adjacent" in source or "adjacent" in target:
        return "live-entry"
    if pressed == "a":
        tagged = OBSERVER.action_class(source, picked)
        if tagged == "link" and b in OBSERVER.ORDER_FORMS:
            return "quote-open" if b in NATIVE.DOCUMENTS else "prompt-open"
        return tagged
    if pressed in OBSERVER.DIRECTIONS:
        if a in OBSERVER.MAPS:
            return "map-move"
        if a == "GOOD" and source["mark"]:
            return "quote-quantity"
        if a == "ORIGIN":
            return "deed-edit"
        if a == b and source["tab"] != target["tab"]:
            return "tab"
        if source["leaf"] != target["leaf"] or source["details"] != target["details"]:
            return "continuation"
        return "focus" if a == b else "controller-handoff"
    if pressed == "a+b":
        return "map-lens"
    if pressed in ("select", "start"):
        return "hub"
    if pressed == "hold-b":
        return "escape"
    if pressed == "b" and a == b == "WORLD" and source["anchor"] != 255 and target["anchor"] == 255:
        return "anchor-cancel"
    return "back" if pressed == "b" else "unknown-input"


class Recorder:
    def __init__(self):
        self.pending = None
        self.session = None
        self.callers = {}
        self.reports = []

    def boot(self, journey, battery_sha):
        provenance = {key: journey.report[key] for key in ("rom_sha256", "symbols_sha256")}
        self.session = dict(format="undertaking-goal-controller-observations/v1", **provenance,
                            journey=f'{journey.report["journey"]}/session-{journey.session}',
                            objective=journey.report["journey"], session=journey.session,
                            checkpoint=journey.report["checkpoint"] or "blank-cartridge",
                            journal=journey.report["checkpoint"], journal_sha256=battery_sha,
                            edges=[], states=[], pending=0, boundaries=[], faults=[])
        opening = observe(journey.game)
        self.session["boot_observation"] = dict(context=opening["context"], campaign=opening["position"],
                                                milestone=journey.current, pad_index=len(journey.report["pad"]))
        self.reports.append(self.session)
        self.callers = {}

    def button(self, game, stamp, index):
        if stamp["event"] == "release":
            if self.pending:
                self.pending["events"].append(index)
            return
        if self.pending and stamp["frame"] != self.pending["frame"]:
            self.flush(game)
        if self.pending is None:
            self.pending = dict(source=observe(game), buttons=[], events=[], frame=stamp["frame"],
                                step=stamp["step"])
        self.pending["buttons"].append((stamp["button"], stamp["hold_frames"]))
        self.pending["events"].append(index)

    def flush(self, game):
        if self.pending is None:
            return
        group = self.pending
        self.pending = None
        before, after = group["source"], observe(game)
        src, dst = (state["context"] for state in (before, after))
        buttons = group["buttons"]
        pressed = "+".join(sorted(button for button, _ in buttons))
        if pressed == "b" and (buttons[0][1] or 0) >= 30:
            pressed = "hold-b"
        picked = before["picked"] if pressed == "a" and src["page"] not in OBSERVER.MAPS else None
        edge_kind = kind(src, dst, pressed, picked)
        previous = self.session["edges"]
        route = [*(previous[-1]["route"] if previous else ()), pressed]
        edge = dict(source=before["key"], target=after["key"], button=pressed,
                    label=picked["label"] if picked else None, selection=picked,
                    source_context=src, target_context=dst, kind=edge_kind,
                    campaign_before=before["position"], campaign_after=after["position"],
                    route=route, disposition="goal-journey", milestone=group["step"],
                    pad_events=group["events"], controller_boundary="adjacent" in src or "adjacent" in dst,
                    frame=group["frame"], elapsed_frames=game.p.frame_count - group["frame"])
        if before.get("layout") and picked:
            edge["painted_choice"] = before["layout"]
        if edge_kind in OBSERVER.WITHHELD:
            edge["isolated_commit"] = True
        if edge_kind in ("quote-open", "prompt-open"):
            edge["form_lines"] = dst.get("lines", [])
        self.record_return(edge, before, after)
        if dst.get("invalid"):
            self.session["faults"].append(dict(faults=["Native menu marked invalid"], route=route,
                                               source_context=src, target_context=dst))
        previous.append(edge)

    def record_return(self, edge, before, after):
        src, dst = (state["context"] for state in (before, after))
        old, new = src["history"], dst["history"]
        if len(new) == len(old) + 1 and new[:-1] == old:
            self.callers[json.dumps(new, sort_keys=True)] = before
        if edge["kind"] != "back" or not old or new != old[:-1]:
            return
        caller = self.callers.get(json.dumps(old, sort_keys=True))
        if caller is None:
            return
        changed = [key for key, value in caller["position"].items() if before["position"][key] != value]
        if changed:
            edge["return_after_effect"] = dict(
                old_page=caller["context"]["page"], old_subject=caller["context"].get("ref"),
                observed_page=dst["page"], observed_subject=dst.get("ref"),
                changed_before_back=changed,
            )
            return
        expected = OBSERVER.pointer(caller["context"])
        observed = OBSERVER.pointer(dst)
        edge["return_probe"] = dict(
            expected=expected, observed=observed,
            source_options=caller["controls"], restored_options=after["controls"],
            expected_depth=caller["context"]["depth"], observed_depth=dst["depth"],
            matched=expected == observed and caller["controls"] == after["controls"],
            route=edge["route"], witness="actual-player-back",
        )

    def write(self, journey):
        paths = []
        for report in self.reports:
            path = journey.out / f'controller-session-{report["session"]}.json'
            path.write_text(json.dumps(report, separators=(",", ":")) + "\n", encoding="utf-8")
            paths.append(path.name)
        journey.report["controller_reports"] = paths
