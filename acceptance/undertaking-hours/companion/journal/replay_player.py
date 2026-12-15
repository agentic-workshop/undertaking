"""Add optional play from the recorded screen to a private, isolated visit copy."""


def player_with_replay(original, get):
    text = original

    def change(old, new):
        nonlocal text
        assert text.count(old) == 1, (text.count(old), old[:72])
        text = text.replace(old, new, 1)

    change("</style>", get("handover.css") + "\n</style>")
    change("</nav>", "</nav>\n" + get("handover.html"))
    change('<canvas width="160"', '<canvas tabindex="-1" width="160"')
    change(
        "let archive = decode(visit.battery);",
        "let preparing=!!visit.scene;\nlet archive=visit.battery?decode(visit.battery):null;",
    )
    change("if (!journal(archive))", "if (visit.battery&&!journal(archive))")
    change(
        "function journalLabel() {",
        """function journalLabel() {
  $('export').disabled=!archive;
  if(!archive){$('save-status').textContent='New deed · Save in the House first.';return}""",
    )
    change("if (!next || bytes.subarray", "if (!next || archive && bytes.subarray")
    change("function idle(){return paused", "function idle(){return preparing||paused")
    change("if(dialog.open||event.altKey", "if(preparing||dialog.open||event.altKey")
    change("if(event.button!==0)return;", "if(preparing||event.button!==0)return;")
    change(
        "addEventListener('blur',()=>{blurred=true;release()});",
        "addEventListener('blur',()=>{if(!preparing){blurred=true;release()}});",
    )
    change(
        "addEventListener('focus',()=>{blurred=false;release()});",
        "addEventListener('focus',()=>{if(!preparing){blurred=false;release()}});",
    )
    change(
        "document.addEventListener('visibilitychange',release);",
        "document.addEventListener('visibilitychange',()=>{if(!preparing)release()});",
    )
    body = text[
        text.index("        joypad();\n") : text.index("        elapsed-=frameTime;")
    ]
    change(body, "        step(false);\n")
    change(
        "  function frame(now){",
        "  function step(replaying){\n"
        + body.replace("joypad();", "joypad(replaying);")
        + "  }\n  function frame(now){",
    )
    change(
        "  boot(archive);\n  requestAnimationFrame(frame);",
        "  boot(archive);\n" + get("handover.js"),
    )
    assert text.count("FIELD_BOOK_ENTRY") == 1
    return text
