"use strict";

(() => {
  class MineHandoffControl {
    constructor(clock, tracker, startStepped = false) {
      this.clock = clock;
      this.tracker = tracker;
      this.startStepped = startStepped;
      this.latest = tracker.view();
      this.snapshot = null;
      this.stale = false;
      this.pending = [];
      this.candidate = null;
      this.stop = null;
      this.intent = "";
      this.notice = "";
    }

    get state() {
      if (this.stop) return "held";
      if (this.intent) return "advancing";
      return "live";
    }

    get available() {
      return this.snapshot && !this.snapshot.paused && !this.notice &&
        this.latest.status !== "offline" && this.latest.status !== "lost";
    }

    get controls() {
      const state = this.state;
      const { edge, index, count } = this.stop ?? {};
      const sharedFrame = count > 1;
      let message = this.notice;
      if (this.intent === "enter") message = "Holding the next settled frame.";
      if (this.intent === "startup" || (this.intent === "next" && this.latest.status === "waiting")) {
        message = "Looking for the next observed load.";
      } else if (this.intent === "next") {
        message = "Advancing to the next observed handoff.";
      }
      if (this.stop) {
        message = sharedFrame
          ? `After handoff ${index} of ${count} at tick ${edge.tick}. These handoffs share one settled mine image.`
          : "Mine and graph held.";
      }
      return {
        state, canEnter: Boolean(this.available && state === "live"),
        canNext: Boolean(this.available && state !== "advancing"), canResume: state !== "live",
        edge: edge ?? null, sharedFrame, message,
      };
    }

    get displayed() {
      return this.stop?.view ?? this.latest;
    }

    begin(intent) {
      if (!this.clock.seek()) return false;
      this.stop = null;
      this.pending = [];
      this.candidate = null;
      this.intent = intent;
      return true;
    }

    enter() {
      return this.controls.canEnter && this.begin("enter");
    }

    next() {
      if (!this.controls.canNext) return false;
      if (this.pending.length) {
        this.stop = this.pending.shift();
        return true;
      }
      if (!this.begin("next")) return false;
      if (this.latest.status === "complete") this.latest = this.tracker.followNext();
      return true;
    }

    resume() {
      this.startStepped = false;
      this.intent = "";
      this.stop = null;
      this.pending = [];
      this.candidate = null;
      this.clock.resume();
    }

    followNext() {
      if (this.intent || this.latest.status === "offline" || this.snapshot?.opening) return;
      this.pending = [];
      this.latest = this.tracker.followNext();
      if (this.stop) this.stop = { view: this.latest };
    }

    holdSignal(message, stale = false) {
      this.resume();
      this.notice = message;
      this.stale = stale;
    }

    loseSignal(message) {
      this.holdSignal(message);
      this.snapshot = null;
      this.latest = this.tracker.update(null, message);
    }

    hold(snapshot, pending) {
      if (!this.clock.hold(snapshot)) {
        this.holdSignal("The settled frame passed before it could be held. Select Step mode to try again.");
        return;
      }
      this.intent = "";
      this.candidate = null;
      this.pending = pending;
      this.stop = this.pending.shift() ?? { view: this.latest };
    }

    observe(snapshot) {
      const previous = this.snapshot;
      const changedShift = previous?.mine && (previous.run_id !== snapshot.run_id ||
        previous.ui.session !== snapshot.ui.session || previous.mine.seed !== snapshot.mine?.seed);
      if (changedShift) this.resume();
      this.snapshot = snapshot;
      this.stale = false;
      this.notice = "";
      const views = [];
      this.latest = this.tracker.update(snapshot, undefined, this.intent ? view => views.push(view) : undefined);
      if (snapshot.opening) {
        // A stepped URL still waits for a native New Game input.
        return;
      }
      if (snapshot.paused) {
        this.holdSignal("Use the cartridge controls to leave the mine menu.");
      } else if (this.latest.status === "lost") {
        this.holdSignal("Use Follow next load to start a new observation.");
      } else if (this.startStepped) {
        if (this.begin("startup")) this.startStepped = false;
      } else if (this.candidate) {
        // The cartridge queues OAM during the tick. The next settled LCD
        // frame in this tick has displayed the resulting sprites and HUD.
        if (snapshot.mine.tick === this.candidate.tick) {
          this.hold(snapshot, this.candidate.pending);
        } else {
          this.holdSignal("The display frame for this handoff was missed. Select Step mode to try again.");
        }
      } else if (views.length) {
        const pending = views.map((view, index) => ({
          view: index + 1 === views.length ? this.latest : view,
          edge: view.transitions.at(-1), index: index + 1, count: views.length,
        }));
        this.candidate = { tick: snapshot.mine.tick, pending };
      } else if (this.intent === "enter") {
        this.hold(snapshot, []);
      }
    }
  }

  if (typeof module !== "undefined" && module.exports) module.exports = MineHandoffControl;
  if (typeof window !== "undefined") window.MineHandoffControl = MineHandoffControl;
})();
