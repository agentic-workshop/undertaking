#!/usr/bin/env python3
"""Serve the current mine ROM and a locally available GB Studio web runtime."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit
import argparse
import hashlib
import json
import re

PREVIEW = Path(__file__).resolve().parent
MINE = PREVIEW.parents[1]
PROJECT = MINE.parent
ROM = MINE / "build" / "ono-sendai-mine.gbc"
DEFAULT_RUNTIME = PROJECT / "SignalLostResearchStation" / "build" / "web"
ACCEPTANCE = PROJECT / "acceptance" / "mine-panels"
REPLAY = ACCEPTANCE / "integration" / "native-replay.json"
STATE_MODEL = ACCEPTANCE / "model" / "manifest.json"
REQUIRED_SYMBOLS = ("_mine_sim", "_ui", "_mine_window_y", "_world_chosen_levels",
                    "_vsync", ".remove_VBL", "s__DATA", "l__DATA")


def telemetry_metadata(rom_path, replay_path):
    """Resolve addresses only from a symbol file verified with the running ROM."""
    rom = rom_path.read_bytes()
    noi = rom_path.with_suffix(".noi").read_bytes()
    replay = json.loads(replay_path.read_text())
    record = replay["rom"]
    rom_hash = hashlib.sha256(rom).hexdigest()
    noi_hash = hashlib.sha256(noi).hexdigest()
    if replay["first_failure"] is not None:
        raise ValueError("The native replay did not pass.")
    if (rom_hash, noi_hash, len(rom)) != (record["sha256"], record["noi_sha256"], record["bytes"]):
        raise ValueError("The ROM and symbol file need a matching native replay record.")
    fsm_hash = replay["model"]["definition_sha256"]
    if not re.fullmatch(r"[0-9a-f]{64}", fsm_hash):
        raise ValueError("The native replay needs a valid state model identity.")
    labels = {name: int(address, 16) for name, address in
              re.findall(r"^DEF (\S+) 0x([0-9a-fA-F]+)$", noi.decode("ascii"), re.M)}
    symbols = {name: labels[name] for name in REQUIRED_SYMBOLS}
    metadata = {"schema_version": 1, "rom_sha256": rom_hash, "noi_sha256": noi_hash,
                "rom_bytes": len(rom), "fsm_sha256": fsm_hash, "symbols": symbols}
    phase_symbol = "_mine_panel_phase"
    bounds_symbol = "_mine_panel_bounds"
    if phase_symbol in labels or bounds_symbol in labels:
        # The unbanked ROM stores five screen-tile rectangles as x, y, width, height.
        start = labels[bounds_symbol]
        end = start + 20
        if not 0x150 <= start < end <= min(len(rom), 0x8000):
            raise ValueError("The linked panel bounds are outside the cartridge.")
        symbols[phase_symbol] = labels[phase_symbol]
        symbols["_mine_view_scroll"] = labels["_mine_view_scroll"]
        metadata["schema_version"] = 2
        metadata["panel_bounds"] = [list(rom[offset:offset + 4]) for offset in range(start, end, 4)]
    return metadata


def verified_model(rom_path, replay_path, model_path):
    metadata = telemetry_metadata(rom_path, replay_path)
    model = model_path.read_bytes()
    if json.loads(model)["definition_sha256"] != metadata["fsm_sha256"]:
        raise ValueError("The state model needs to match the native replay record.")
    return model


class PreviewHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, runtime, rom=ROM, replay=REPLAY, model=STATE_MODEL, **kwargs):
        self.runtime = runtime
        self.rom = rom
        self.replay = replay
        self.model = model
        super().__init__(*args, directory=str(PREVIEW), **kwargs)

    def do_GET(self):
        self._serve_request(include_body=True)

    def do_HEAD(self):
        self._serve_request(include_body=False)

    def _serve_request(self, include_body):
        path = urlsplit(self.path).path
        if path == "/telemetry.json":
            try:
                metadata = telemetry_metadata(self.rom, self.replay)
            except (OSError, KeyError, TypeError, ValueError):
                self.send_error(409, "Live graph needs a matching qualified ROM and symbol file")
                return
            self._respond("application/json", json.dumps(metadata).encode(), include_body)
            return
        if path == "/state-model.json":
            try:
                model = verified_model(self.rom, self.replay, self.model)
            except (OSError, KeyError, TypeError, ValueError):
                self.send_error(409, "Machine graph needs a matching qualified state model")
                return
            self._respond("application/json", model, include_body)
            return
        if path == "/current.gbc":
            try:
                data = self.rom.read_bytes()
            except FileNotFoundError:
                self.send_error(404, "Preview asset unavailable")
                return
            self._respond("application/octet-stream", data, include_body)
            return
        if include_body:
            super().do_GET()
        else:
            super().do_HEAD()

    def _respond(self, mime, data, include_body):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if include_body:
            self.wfile.write(data)

    def translate_path(self, path):
        # Only runtime asset directories are served from the local export.
        clean = unquote(urlsplit(path).path)
        parts = Path(clean.lstrip("/")).parts
        if parts and parts[0] in ("js", "css") and all(p not in ("..", ".") for p in parts):
            return str(self.runtime.joinpath(*parts))
        return super().translate_path(path)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8769)
    parser.add_argument("--runtime", type=Path, default=DEFAULT_RUNTIME,
                        help="local GB Studio web export containing js/ and css/")
    parser.add_argument("--rom", type=Path, default=ROM, help="native ROM with .noi linker symbols beside it")
    parser.add_argument("--acceptance-dir", type=Path, default=ACCEPTANCE,
                        help="matching native replay and state model evidence directory")
    args = parser.parse_args()
    runtime = args.runtime.expanduser().resolve()
    required = ("js/binjgb.js", "js/binjgb.wasm", "js/script.js", "js/debugger.js", "js/README.md", "css/style.css")
    missing = [name for name in required if not (runtime / name).is_file()]
    if missing:
        parser.error(f"runtime {runtime} is missing: {', '.join(missing)}; supply --runtime with a local GB Studio web export")
    acceptance = args.acceptance_dir.expanduser().resolve()
    handler = partial(PreviewHandler, runtime=runtime, rom=args.rom.expanduser().resolve(),
                      replay=acceptance / "integration" / "native-replay.json",
                      model=acceptance / "model" / "manifest.json")
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    print(f"Mine preview: http://127.0.0.1:{server.server_port}/ (runtime: {runtime})", flush=True)
    server.serve_forever()
