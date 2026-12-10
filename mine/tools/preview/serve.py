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
ACCEPTANCE = PROJECT / "acceptance" / "mine-v1"
REPLAY = ACCEPTANCE / "integration" / "native-replay.json"
STATE_MODEL = ACCEPTANCE / "model" / "manifest.json"
REQUIRED_SYMBOLS = ("_mine_sim", "_ui", "_vsync", ".remove_VBL", "s__DATA", "l__DATA")


def telemetry_metadata(rom_path, replay_path):
    """Resolve addresses only from a symbol file verified with the running ROM."""
    rom = rom_path.read_bytes()
    noi = rom_path.with_suffix(".noi").read_bytes()
    record = json.loads(replay_path.read_text())["rom"]
    rom_hash = hashlib.sha256(rom).hexdigest()
    noi_hash = hashlib.sha256(noi).hexdigest()
    if (rom_hash, noi_hash) != (record["sha256"], record["noi_sha256"]):
        raise ValueError("The ROM and symbol file need a matching native replay record.")
    labels = {name: int(address, 16) for name, address in
              re.findall(r"^DEF (\S+) 0x([0-9a-fA-F]+)$", noi.decode("ascii"), re.M)}
    return {"schema_version": 1, "rom_sha256": rom_hash, "noi_sha256": noi_hash,
            "rom_bytes": len(rom), "symbols": {name: labels[name] for name in REQUIRED_SYMBOLS}}

class PreviewHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, runtime, **kwargs):
        self.runtime = runtime
        super().__init__(*args, directory=str(PREVIEW), **kwargs)

    def do_GET(self):
        self._serve_request(include_body=True)

    def do_HEAD(self):
        self._serve_request(include_body=False)

    def _serve_request(self, include_body):
        path = urlsplit(self.path).path
        if path == "/telemetry.json":
            try:
                metadata = telemetry_metadata(ROM, REPLAY)
            except (OSError, KeyError, ValueError):
                self.send_error(409, "Live graph needs a matching qualified ROM and symbol file")
                return
            self._respond("application/json", json.dumps(metadata).encode(), include_body)
            return
        if path in ("/current.gbc", "/state-model.json"):
            asset = ROM if path == "/current.gbc" else STATE_MODEL
            try:
                data = asset.read_bytes()
            except FileNotFoundError:
                self.send_error(404, "Preview asset unavailable")
                return
            kind = "application/octet-stream" if asset == ROM else "application/json"
            self._respond(kind, data, include_body)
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
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--runtime", type=Path, default=DEFAULT_RUNTIME,
                        help="local GB Studio web export containing js/ and css/")
    args = parser.parse_args()
    runtime = args.runtime.expanduser().resolve()
    required = ("js/binjgb.js", "js/binjgb.wasm", "js/script.js", "js/debugger.js", "js/README.md", "css/style.css")
    missing = [name for name in required if not (runtime / name).is_file()]
    if missing:
        parser.error(f"runtime {runtime} is missing: {', '.join(missing)}; supply --runtime with a local GB Studio web export")
    server = ThreadingHTTPServer(("127.0.0.1", args.port), partial(PreviewHandler, runtime=runtime))
    print(f"Mine preview: http://127.0.0.1:{server.server_port}/ (runtime: {runtime})", flush=True)
    server.serve_forever()
