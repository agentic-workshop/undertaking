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
ACCEPTANCE = PROJECT / "acceptance" / "mine-field-guide"
UNDERTAKING = ACCEPTANCE.parent / "undertaking-opening"
ZOOM = ACCEPTANCE.parent / "undertaking-zoom"
ZOOM_FIX = ACCEPTANCE.parent / "undertaking-zoom-fix"
REPLAY = ACCEPTANCE / "integration" / "native-replay.json"
STATE_MODEL = ACCEPTANCE / "model" / "manifest.json"
REQUIRED_SYMBOLS = ("_mine_sim", "_ui", "_mine_window_y", "_vsync", ".remove_VBL", "s__DATA", "l__DATA")
LEVELS = "_world_chosen_levels"
PANEL_SYMBOLS = ("_mine_panel_phase", "_mine_view_scroll", "_mine_panel_bounds")
TITLE_MARKER = "_ui_title_init"
CODEX_PAGE = "_codex_page"
AMBIENT_BUSY = "_mine_ambient_busy"
FRAME_SETTLED = "_mine_frame_settled"
ZOOM_TELEMETRY = "_mine_zoom_telemetry"
ZOOM_TELEMETRY_BYTES = 17
ZOOM_OAM_ROLES = "_mine_zoom_oam_roles"
OAM_SLOTS = 40
ZOOM_STATES = ("MINE_ZOOM_OVERVIEW", "MINE_ZOOM_DETAIL", "MINE_ZOOM_PENDING_OVERVIEW",
               "MINE_ZOOM_PENDING_DETAIL", "MINE_ZOOM_PENDING_FALLBACK")
ROM_BANK_SIZE = 0x4000
DIGEST = re.compile(r"[0-9a-f]{64}")


def read_panel_bounds(rom, symbol):
    """Convert the linker bank and CPU address to a single ROM span."""
    bank, address = divmod(symbol, 0x10000)
    if bank == 0 and 0x150 <= address < ROM_BANK_SIZE:
        start = address
    elif 0x4000 <= address < 0x8000 and 1 <= bank <= 511:
        start = bank * ROM_BANK_SIZE + address - ROM_BANK_SIZE
    elif bank == 0 and 0x4000 <= address < 0x8000 and len(rom) == 0x8000 and rom[0x147] == 0:
        start = address
    else:
        raise ValueError("The linked panel bounds are outside the cartridge.")
    end = start + 20
    if end > len(rom) or start // ROM_BANK_SIZE != (end - 1) // ROM_BANK_SIZE:
        raise ValueError("The linked panel bounds are outside the cartridge.")
    bounds = [list(rom[offset:offset + 4]) for offset in range(start, end, 4)]
    if bounds[0] != [0, 0, 0, 0] or any(not width or not height or x + width > 20 or y + height > 16
                                       for x, y, width, height in bounds[1:]):
        raise ValueError("The linked panel bounds are outside the mine field.")
    return bounds


def telemetry_metadata(rom_path, replay_path):
    """Resolve addresses only from a symbol file verified with the running ROM."""
    rom = rom_path.read_bytes()
    noi = rom_path.with_suffix(".noi").read_bytes()
    replay_bytes = replay_path.read_bytes()
    replay = json.loads(replay_bytes)
    record = replay["rom"]
    rom_hash = hashlib.sha256(rom).hexdigest()
    noi_hash = hashlib.sha256(noi).hexdigest()
    if replay["first_failure"] is not None:
        raise ValueError("The native replay did not pass.")
    if (rom_hash, noi_hash, len(rom)) != (record["sha256"], record["noi_sha256"], record["bytes"]):
        raise ValueError("The ROM and symbol file need a matching native replay record.")
    model = replay["model"]
    fsm_hash = model["definition_sha256"]
    if not DIGEST.fullmatch(fsm_hash):
        raise ValueError("The native replay needs a valid state model identity.")
    labels = {name: int(address, 16) for name, address in
              re.findall(r"^DEF (\S+) 0x([0-9a-fA-F]+)$", noi.decode("ascii"), re.M)}
    symbols = {name: labels[name] for name in REQUIRED_SYMBOLS}
    if not 0x100 <= symbols["_vsync"] < symbols[".remove_VBL"] <= ROM_BANK_SIZE:
        raise ValueError("The linked VBlank wait is outside the fixed ROM bank.")
    metadata = {"schema_version": 1, "rom_sha256": rom_hash, "noi_sha256": noi_hash,
                "rom_bytes": len(rom), "fsm_sha256": fsm_hash, "symbols": symbols,
                "replay_sha256": hashlib.sha256(replay_bytes).hexdigest()}
    if any(name in labels for name in PANEL_SYMBOLS):
        phase_symbol, scroll_symbol, bounds_symbol = PANEL_SYMBOLS
        symbols[phase_symbol] = labels[phase_symbol]
        symbols[scroll_symbol] = labels[scroll_symbol]
        metadata["schema_version"] = 2
        metadata["panel_bounds"] = read_panel_bounds(rom, labels[bounds_symbol])
    if LEVELS in labels:
        symbols[LEVELS] = labels[LEVELS]
    else:
        digest = model.get("manifest_sha256", "")
        if metadata["schema_version"] != 2 or not DIGEST.fullmatch(digest):
            raise ValueError("Dynamic carts need panel symbols and an exact state model identity.")
        metadata["schema_version"] = 3
        metadata["model_sha256"] = digest
    if TITLE_MARKER in labels:
        if metadata["schema_version"] != 3:
            raise ValueError("The cartridge title needs the dynamic mine layout.")
        symbols[CODEX_PAGE] = labels[CODEX_PAGE]
        for name in (FRAME_SETTLED, AMBIENT_BUSY):
            if name in labels:
                symbols[name] = labels[name]
        metadata["schema_version"] = 4
    if ZOOM_TELEMETRY in labels:
        if metadata["schema_version"] != 4 or FRAME_SETTLED not in symbols:
            raise ValueError("Zoom telemetry needs the title layout and a settled frame signal.")
        address = labels[ZOOM_TELEMETRY]
        start = symbols["s__DATA"]
        end = start + symbols["l__DATA"]
        if not 0xc000 <= start <= address or not address + ZOOM_TELEMETRY_BYTES <= end <= 0xd000:
            raise ValueError("The linked zoom telemetry is outside fixed work RAM.")
        roles = labels[ZOOM_OAM_ROLES]
        if not 0xd000 <= roles <= 0xe000 - OAM_SLOTS:
            raise ValueError("The linked zoom object roles are outside banked work RAM.")
        symbols[ZOOM_TELEMETRY] = address
        symbols[ZOOM_OAM_ROLES] = roles
        metadata["schema_version"] = 5
    return metadata


def verified_model(rom_path, replay_path, model_path):
    metadata = telemetry_metadata(rom_path, replay_path)
    return read_verified_model(metadata, replay_path, model_path)


def default_acceptance(rom_path):
    try:
        digest = hashlib.sha256(rom_path.read_bytes()).hexdigest()
    except OSError:
        return ACCEPTANCE
    for acceptance in (ZOOM_FIX, ZOOM, UNDERTAKING):
        try:
            replay = json.loads((acceptance / "integration" / "native-replay.json").read_bytes())
            if replay["rom"]["sha256"] == digest:
                return acceptance
        except (OSError, KeyError, TypeError, ValueError):
            continue
    return ACCEPTANCE


def read_verified_model(metadata, replay_path, model_path):
    model = model_path.read_bytes()
    manifest = json.loads(model)
    if manifest["definition_sha256"] != metadata["fsm_sha256"]:
        raise ValueError("The state model needs to match the native replay record.")
    digest = metadata.get("model_sha256")
    if digest is None:
        matches = model == replay_path.with_name("transition-manifest.json").read_bytes()
    else:
        matches = hashlib.sha256(model).hexdigest() == digest
    if not matches:
        raise ValueError("The state model needs to match the native replay record byte for byte.")
    if metadata["schema_version"] >= 4:
        states = manifest["machines"]["MINE_FSM_MODE"]["states"]
        if any(states.get(name, {}).get("value") != value for name, value in (
            ("MINE_MODE_CODEX", 5), ("MINE_MODE_TITLE", 6), ("MINE_MODE_TITLE_CODEX", 7)
        )):
            raise ValueError("The state model needs the native title and both Codex modes.")
    if metadata["schema_version"] >= 5:
        states = manifest["machines"]["MINE_FSM_ZOOM"]["states"]
        if any(states.get(name, {}).get("value") != value for value, name in enumerate(ZOOM_STATES)):
            raise ValueError("The state model needs the native Mine View states.")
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
                model = json.loads(read_verified_model(metadata, self.replay, self.model))
                mode = model["machines"].get("MINE_FSM_MODE", {})
                states = mode.get("states", {})
                codex = states.get("MINE_MODE_CODEX", {})
                metadata["has_field_guide"] = codex.get("value") == 5
            except (OSError, KeyError, TypeError, ValueError):
                self.send_error(409, "Live graph needs a matching qualified ROM, symbol file and state model")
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
    parser.add_argument("--port", type=int, default=8773)
    parser.add_argument("--runtime", type=Path, default=DEFAULT_RUNTIME,
                        help="local GB Studio web export containing js/ and css/")
    parser.add_argument("--rom", type=Path, default=ROM, help="native ROM with .noi linker symbols beside it")
    parser.add_argument("--acceptance-dir", type=Path,
                        help="matching native replay and state model evidence directory")
    args = parser.parse_args()
    runtime = args.runtime.expanduser().resolve()
    required = ("js/binjgb.js", "js/binjgb.wasm", "js/script.js", "js/debugger.js", "js/README.md", "css/style.css")
    missing = [name for name in required if not (runtime / name).is_file()]
    if missing:
        parser.error(f"runtime {runtime} is missing: {', '.join(missing)}; supply --runtime with a local GB Studio web export")
    rom = args.rom.expanduser().resolve()
    acceptance = args.acceptance_dir.expanduser().resolve() if args.acceptance_dir else default_acceptance(rom)
    handler = partial(PreviewHandler, runtime=runtime, rom=rom,
                      replay=acceptance / "integration" / "native-replay.json",
                      model=acceptance / "model" / "manifest.json")
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    print(f"Mine preview: http://127.0.0.1:{server.server_port}/ (runtime: {runtime})", flush=True)
    server.serve_forever()
