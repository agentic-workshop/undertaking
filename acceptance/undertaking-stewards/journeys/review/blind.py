"""Render the playtest sheet as spoiler-free cards linked to recorded journeys."""

from html import escape
import re


# Case numbers in PLAYTEST.md are stable even when the runner changes its order.
CASE_SLUGS = (
    "fund-patrol-after-vault",
    "deed-drum-and-return",
    "logistics-and-rail-fares",
    "six-coats-and-salt",
    "red-abbey-patrol",
    "steward-builds-while-away",
    "buy-make-and-sell-glass",
    "retainer-post-and-office",
    "earn-the-red-abbey-lease",
    "deliver-an-eberl-waybill",
    "seal-mount-orra",
    "file-country-and-range-surveys",
    "stand-for-lord-provost",
    "relieve-the-live-west-drill",
    "nine-bells-first-income",
    "red-abbey-patrol-lifetime",
    "red-abbey-payroll-strike",
    "replace-city-loan",
    "lend-to-eberl-and-collect",
)

CASE_PATTERN = re.compile(
    r"^(\d+)\. \*\*(.+?)\*\*[ \t]*\n"
    r"[ \t]+(Start with .+?)\s*\n"
    r"[ \t]+Objective[ \t]+(.+?)\s*$",
    re.MULTILINE,
)


def playtest_links(sheet, downloads):
    cases = CASE_PATTERN.findall(sheet.read_text(encoding="utf-8"))
    if [int(case[0]) for case in cases] != list(range(1, len(CASE_SLUGS) + 1)):
        raise ValueError("The playtest sheet must list all numbered cases with a starting position and an objective in order")

    cards, index = [], []
    available = [
        (slug, number, escape(title), escape(start), escape(goal))
        for slug, (number, title, start, goal) in zip(CASE_SLUGS, cases)
        if slug in downloads
    ]
    for i, (slug, number, title, start, goal) in enumerate(available):
        case_id = f"playtest/{slug}"
        index.append(f'<li value="{number}"><a href="#{case_id}">{title}</a></li>')
        before = ""
        after = ""
        if i:
            previous_slug, _, previous_title, _, _ = available[i - 1]
            before = f'<a href="#playtest/{previous_slug}">← {previous_title}</a>'
        if i + 1 < len(available):
            next_slug, _, next_title, _, _ = available[i + 1]
            after = f'<a href="#playtest/{next_slug}">{next_title} →</a>'
        switch = (f'<nav class="playtest-switch" aria-label="Adjacent playtest cases">{before}{after}</nav>'
                  if before or after else "")
        download = downloads[slug]
        if download:
            instructions = ('In Undertaking.html, choose <strong>Guide &amp; journal</strong>, then '
                            '<strong>Import .sav</strong>. Choose this file and '
                            '<strong>Open copy &amp; restart</strong>.')
        else:
            instructions = ('Use a blank cartridge or open a fresh session of Undertaking.html. If the title '
                            'offers Resume, open Undertaking.html in a separate private browser window. '
                            'Enter the deed above and leave Tutorial off.')
        cards.append(f"""
<article class="playtest-pane playtest-case" id="{case_id}" aria-labelledby="{case_id}-title">
  <a class="chapter-back" href="#playtest">← All playtest cases</a>
  <header class="playtest-heading">
    <p class="kicker">Case {number}</p>
    <h2 id="{case_id}-title" tabindex="-1">{title}</h2>
  </header>
  <div class="playtest-setup">
    <section>
      <h3>Objective</h3>
      <p>{goal}</p>
    </section>
    <section>
      <h3>Starting position</h3>
      <p>{start}</p>
    </section>
    <p class="practice-help">Back up your cartridge save. In Undertaking.html, use <strong>Export .sav</strong>
    under <strong>Guide &amp; journal</strong>.</p>
    {download}
    <p class="practice-help">{instructions}</p>
  </div>
  <details class="playtest-observer">
    <summary>Observer notes</summary>
    <p>Before each meaningful action, ask what screen or charge the player expects. Record the visible choice,
    their expectation, their input and what happens. Note any confusion, detours and the final result.</p>
    <div class="observation" hidden>
      <label>How did the player finish?
        <select autocomplete="off">
          <option>Still playing</option><option>Finished without help</option>
          <option>Finished with help</option><option>Stopped before finishing</option>
        </select>
      </label>
      <label>What happened at each choice?
        <textarea rows="4" autocomplete="off" spellcheck="false" placeholder="Write the choice, the expected result, the button and what happened. Start a new line for each choice."></textarea>
      </label>
      <button type="button">Download case notes</button>
      <small>Notes stay in this tab. Download them before you reload or close it.</small>
    </div>
  </details>
  <div class="playtest-compare">
    <p>After play, compare the route, costs, timing and results with what you recorded.</p>
    <a class="playtest-reveal" href="#{slug}">Reveal recorded route</a>
  </div>
  {switch}
</article>""")
    return "".join(index), "".join(cards)
