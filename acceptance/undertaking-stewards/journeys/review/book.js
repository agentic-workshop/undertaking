(() => {
  const index = document.getElementById("index-view");
  const journeys = document.getElementById("journeys");
  const playtestIndex = document.getElementById("playtest");
  const skip = document.querySelector(".skip");
  const cartridge = document.getElementById("cartridge");
  const chapters = [...document.querySelectorAll(".chapter")];
  const bookTitle = document.title;
  let active = null;
  let activePlaytest = null;

  function navigate(focus) {
    const id = location.hash.slice(1);
    const target = document.getElementById(id);
    const stamp = id === "cartridge";
    const chapter = stamp ? active : (target?.closest(".chapter") || null);
    const playtest = target?.classList.contains("playtest-pane") ? target : null;

    index.hidden = Boolean(chapter);
    chapters.forEach((item) => { item.hidden = item !== chapter; });
    const heading = (chapter || playtest)?.querySelector("h2");
    document.title = heading ? heading.textContent + " · Undertaking" : bookTitle;
    skip.href = playtest ? "#" + id : "#journeys";
    skip.textContent = playtest ? "Skip to playtest content" : "Skip to the journeys";

    if (playtest) {
      const previous = playtest === playtestIndex && activePlaytest &&
        playtestIndex.querySelector('a[href="#' + activePlaytest.id + '"]');
      if (focus) (previous || heading).focus({ preventScroll: true });
      if (previous) previous.scrollIntoView({ block: "center" });
      else window.scrollTo(0, 0);
      active = null;
      activePlaytest = playtest;
      return;
    }
    activePlaytest = null;

    // Opening the cartridge stamp keeps the current chapter in view.
    if (stamp) {
      cartridge.open = true;
      cartridge.scrollIntoView();
      if (focus) cartridge.querySelector("summary").focus();
      return;
    }

    if (chapter) {
      const destination = target.querySelector("h2, h3") || heading;
      if (focus) destination.focus({ preventScroll: true });
      if (target === chapter) window.scrollTo(0, 0);
      else target.scrollIntoView({ block: "start" });
    } else if (id === "journeys") {
      const link = active && index.querySelector('a[href="#' + active.id + '"]');
      const destination = link || journeys;
      if (focus) destination.focus({ preventScroll: true });
      destination.scrollIntoView({ block: link ? "center" : "start" });
    } else if (focus) {
      window.scrollTo(0, 0);
    }
    active = chapter;
  }

  // Each blind case keeps its own unsaved notes, including after a route reveal.
  for (const form of document.querySelectorAll(".observation")) {
    const card = form.closest(".playtest-case");
    const file = card.querySelector(".practice-save")?.download || "Blank cartridge";
    const slug = card.id.split("/")[1];
    form.hidden = false;
    form.querySelector("button").addEventListener("click", () => {
      const lines = [
        "Undertaking   /   " + card.querySelector(".kicker").textContent + "   /   " + card.querySelector("h2").textContent,
        "ROM   " + document.querySelector('meta[name="undertaking-rom-sha256"]').content,
        "Starting save   " + file,
        "",
        ...Array.from(card.querySelectorAll(".playtest-setup section p"), p => p.textContent),
        "",
        "Result   " + form.querySelector("select").value,
        form.querySelector("textarea").value,
        ""
      ];
      const link = document.createElement("a");
      const fileURL = URL.createObjectURL(new Blob([lines.join("\n")], {type: "text/plain;charset=utf-8"}));
      link.href = fileURL;
      link.download = slug + "-playtest.txt";
      link.click();
      setTimeout(() => URL.revokeObjectURL(fileURL), 1000);
    });
  }
  addEventListener("hashchange", () => navigate(true));
  navigate(false);
})();
