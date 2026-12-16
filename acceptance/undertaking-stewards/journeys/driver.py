"""Record native controller input and independent checks for a goal journey."""

from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import sys

from playtest import E, Run, TABLE
import itinerary
import ledger

ORDER = {number: name.removeprefix("ACT_") for name, number in E.items() if name.startswith("ACT_")}

ROOT = Path(__file__).resolve().parents[3]
LESSONS = ROOT / "acceptance/undertaking-first-shift/lessons"
EDITION = ROOT / "acceptance/undertaking-edition"


@dataclass(frozen=True)
class Scenario:
    goal: str
    actor: str
    setup: str
    checkpoint: Path | None
    play: object
    game_type: object = None


def load_source(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def digest(data):
    return sha256(data).hexdigest()


def normalized(line):
    return " ".join(line.replace("[i]", "").replace("\ufffd", "").split())


def hours(game, key, index=0):
    base = game.s["_realm"] + TABLE["Realm"]["hours"][0]
    return game.read("Hours", base, key, index)


def account(game):
    values = {key: game.r(key) for key in ("cash", "receipts", "expenses", "turn", "where", "active")}
    values["quarter"] = hours(game, "quarter")
    values["elapsed_quarters"] = 4 * values["turn"] + values["quarter"]
    return values


def selection(game):
    fields = ["ref", "tab", "leaf", "cursor", "city", "anchor", "overlay"]
    if game.page == "CONFIRM" or (game.page == "GOOD" and game.u("mark")):
        fields.extend(("code", "arg"))
    return dict(page=game.page, **{key: game.u(key) for key in fields}, atlas_cell=game.r("focus"))


def choices(game):
    labels = game.lines()
    return [
        dict(label=normalized(labels[game.u("row", i)]), opcode=op, subject=arg)
        for i, (op, arg) in enumerate(game.options())
    ]


def context(game):
    return dict(selection=selection(game), choices=choices(game),
                lines=[normalized(line) for line in game.lines() if line.strip()])


class Mismatch(AssertionError):
    def __init__(self, assertion, expected, seen):
        self.record = dict(assertion=assertion, expected=expected, seen=seen)
        super().__init__(f"{assertion}: expected {expected!r}, saw {seen!r}")


class Pad:
    """Observe controller calls from the scenario and inherited helpers."""

    def __init__(self, pyboy, journey):
        self.pyboy = pyboy
        self.journey = journey

    def __getattr__(self, key):
        return getattr(self.pyboy, key)

    def record(self, button, event, frames=None):
        game = self.journey.game
        press = dict(
            session=self.journey.session, frame=self.pyboy.frame_count,
            step=self.journey.current, button=button, event=event, hold_frames=frames,
            selection=selection(game),
        )
        if button == "a" and event != "release" and game.settled() and game.options():
            press["highlighted"] = choices(game)[game.u("cursor")]
        self.journey.recorder.button(game, press, len(self.journey.report["pad"]))
        self.journey.report["pad"].append(press)

    def button(self, button, delay=1):
        self.record(button, "tap", delay)
        self.pyboy.button(button, delay=delay)

    def button_press(self, button):
        self.record(button, "press")
        self.pyboy.button_press(button)

    def button_release(self, button):
        self.record(button, "release")
        self.pyboy.button_release(button)


class Journey:
    def __init__(self, out, rom, fixture, game_type=None, expected=None):
        from model_trace import Recorder

        self.out = out
        self.rom = rom
        self.fixture = fixture
        self.battery = fixture.read_bytes() if fixture else None
        self.game_type = game_type
        self.expected = expected
        self.current = None
        self.session = 0
        self.game = None
        self.recorder = Recorder()
        self.report = dict(
            format="undertaking-goal-journey-1", checkpoint=str(fixture.relative_to(ROOT)) if fixture else None,
            checkpoint_sha256=digest(self.battery) if fixture else None,
            sessions=[], steps=[], pad=[], passed=False,
        )
        out.mkdir(parents=True, exist_ok=True)

    def boot(self, battery):
        self.session += 1
        folder = self.out / f"session-{self.session}"
        if self.game_type:
            game = self.game_type(folder, self.rom, battery)
        else:
            game = Run(folder, battery, rom=self.rom)
        game.p = Pad(game.p, self)
        self.game = game
        battery_sha = digest(battery) if battery else None
        self.report["sessions"].append(dict(number=self.session, boot_frame=game.p.frame_count,
                                           battery_sha256=battery_sha))
        self.recorder.boot(self, battery_sha)

    def restart(self):
        self.check("Restart uses a running cartridge", True, self.game is not None)
        self.recorder.flush(self.game)
        _, battery = self.game.stop()
        self.game = None
        path = self.out / f"session-{self.session}-journal.sav"
        path.write_bytes(battery)
        self.report["sessions"][-1].update(saved_battery=path.name, saved_sha256=digest(battery))
        self.boot(battery)

    def replay_checkpoint(self):
        """Start an independent comparison between two completed milestones."""
        if self.battery is None or not self.report["steps"][-1].get("passed"):
            raise Mismatch("Comparison requires an archived journal and a completed milestone", True, False)
        self.current = None
        self.recorder.flush(self.game)
        self.game.p.stop(save=False)
        self.game = None
        self.boot(self.battery)

    def capture(self, name):
        path = self.out / f"{name}.png"
        self.game.p.screen.image.save(path)
        return dict(path=path.name, sha256=digest(path.read_bytes()))

    def witness(self, name, caption):
        """Keep a decision or receipt separate from the destination after the step."""
        step = self.report["steps"][-1]
        if "witness" in step or not caption.strip():
            raise Mismatch("One captioned decision screen per milestone", step["id"], name)
        step["witness"] = dict(self.capture(name), caption=caption,
                               session=self.session, pad_index=len(self.report["pad"]))

    @contextmanager
    def step(self, identifier, goal):
        if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", identifier) or not goal.strip():
            raise Mismatch("Named milestone", "a unique slug and a player goal", (identifier, goal))
        if identifier in {step["id"] for step in self.report["steps"]}:
            raise Mismatch("Unique milestone", "unused step ID", identifier)
        self.current = identifier
        index = len(self.report["steps"])
        if self.expected is not None:
            expected = self.expected[index].milestone if index < len(self.expected) else "journey complete"
            if identifier != expected:
                raise Mismatch("Milestones in reviewed order", expected, identifier)
        game = self.game
        entry = dict(id=identifier, goal=goal, from_context=context(game),
                     account_before=account(game), first_input=len(self.report["pad"]),
                     assertions=[], passed=False)
        self.report["steps"].append(entry)
        try:
            yield
            if not entry["assertions"]:
                raise Mismatch("Milestone postcondition", "one or more player outcomes", 0)
            if self.expected is not None:
                self.recorder.flush(self.game)
                required = self.expected[index]
                n, pages, acts = itinerary.route(self.recorder.reports, identifier, ORDER)
                self.check("Reviewed screen sequence", required.path, pages)
                self.check("Only the intended orders and subjects", required.authorizations, acts)
                entry["inputs_used"] = n
                entry["input_limit"] = required.maximum
                if not 0 < n <= required.maximum:
                    raise Mismatch("Controller input limit", [1, required.maximum], n)
                entry.update(account_after=account(self.game), next_input=len(self.report["pad"]))
                edges = [edge for report in self.recorder.reports for edge in report["edges"]
                         if edge["milestone"] == identifier]
                ledger.check_step(entry, edges[-1], first_edge=edges[0])
                itinerary.check_step(self.report["journey"], required, entry,
                                     itinerary.controls(self.recorder.reports, identifier))
            entry["passed"] = True
        finally:
            if self.game:
                self.recorder.flush(self.game)
                entry.update(to_context=context(self.game), account_after=account(self.game),
                             next_input=len(self.report["pad"]))
            if entry["passed"]:
                entry["lcd"] = self.capture(identifier)

    def check(self, name, expected, seen):
        passed = seen == expected
        self.report["steps"][-1]["assertions"].append(
            dict(assertion=name, expected=expected, seen=seen, passed=passed)
        )
        if not passed:
            raise Mismatch(name, expected, seen)

    def page(self, name, subject=None):
        self.check("Destination page", name, self.game.page)
        if subject is not None:
            self.check("Destination subject", subject, self.game.u("ref"))

    def text(self, *expected):
        lines = [normalized(line) for line in self.game.lines()]
        for phrase in expected:
            if not any(phrase in line for line in lines):
                raise Mismatch("Printed text", phrase, lines)
            self.check("Text in current page data", phrase, phrase)

    def choose(self, opcode, subject, target, *, label=None, target_subject=None):
        """Choose one rendered row on the current tab, verifying the signed subject."""
        game = self.game
        opcode = E[opcode] if isinstance(opcode, str) else opcode
        available = choices(game)
        matches = [
            (index, row) for index, row in enumerate(available)
            if row["opcode"] == opcode and (subject is None or row["subject"] == subject)
            and (label is None or label in row["label"])
        ]
        if len(matches) != 1 or not matches[0][1]["label"]:
            raise Mismatch("Exactly one printed choice",
                           dict(opcode=opcode, subject=subject, label=label), available)
        index, row = matches[0]
        self.check("Printed choice occurs once", 1,
                   sum(choice["label"] == row["label"] for choice in available))
        for _ in range(len(available)):
            difference = index - game.u("cursor")
            if not difference:
                break
            game.key("up" if difference < 0 else "down", game.page)
        self.check("Selected row", row, choices(game)[game.u("cursor")])
        game.key("a", allow_error=True)
        self.report["steps"][-1].setdefault("choices_made", []).append(row)
        self.page(target, target_subject)

    def same(self, label, before, after):
        self.check(label, before, after)

    def money_time(self, before, *, quarters, expense, receipt=None):
        after = account(self.game)
        self.check("Elapsed quarters", quarters, after["elapsed_quarters"] - before["elapsed_quarters"])
        self.check("House expense delta", expense, after["expenses"] - before["expenses"])
        income = after["receipts"] - before["receipts"]
        if receipt is not None:
            self.check("House receipt delta", receipt, income)
        self.check("House cash delta matches ledger", income - expense, after["cash"] - before["cash"])
        return after

    def finish(self, error=None):
        try:
            if self.game:
                self.recorder.flush(self.game)
            self.recorder.write(self)
            if self.expected is not None and not error and len(self.report["steps"]) != len(self.expected):
                error = Mismatch("All required milestones", [s.milestone for s in self.expected],
                                 [s["id"] for s in self.report["steps"]])
            if self.expected is not None and error is None:
                try:
                    for session in self.recorder.reports:
                        ledger.check_session(session)
                    itinerary.validate(self.report["journey"], self.report["steps"],
                                       self.recorder.reports, self.expected, ORDER)
                except (ValueError, KeyError) as exc:
                    error = exc
            if self.fixture:
                unchanged = self.fixture.read_bytes() == self.battery
                self.report["checkpoint_unchanged"] = unchanged
                if not unchanged and error is None:
                    error = Mismatch("Immutable checkpoint", digest(self.battery),
                                     digest(self.fixture.read_bytes()))
            if error:
                failure = error.record if isinstance(error, Mismatch) else dict(
                    assertion="Controller helper", expected="the scenario's next named milestone",
                    seen=str(error) or type(error).__name__,
                )
                failure["step"] = self.current
                if self.game:
                    failure.update(context=context(self.game), account=account(self.game),
                                   lcd=self.capture("failure"))
                self.report["failure"] = failure
            self.report["passed"] = error is None
            (self.out / "report.json").write_text(
                json.dumps(self.report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            return self.report["passed"]
        finally:
            if self.game:
                self.game.p.stop(save=False)
