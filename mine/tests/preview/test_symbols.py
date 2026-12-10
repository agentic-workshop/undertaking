"""Validate the address map and reject mismatched build inputs."""
import importlib.util
import json
from functools import partial
from http.client import HTTPConnection
from pathlib import Path
import tempfile
from threading import Thread
import unittest


MINE = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("mine_preview", MINE / "tools/preview/serve.py")
preview = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(preview)


class TelemetryMetadataTest(unittest.TestCase):
    def test_verified_map(self):
        info = preview.telemetry_metadata(preview.ROM, preview.REPLAY)
        frozen = json.loads(preview.REPLAY.read_text())["rom"]
        self.assertEqual(info["schema_version"], 2)
        self.assertEqual(info["rom_sha256"], frozen["sha256"])
        self.assertEqual(info["noi_sha256"], frozen["noi_sha256"])
        symbols = info["symbols"]
        self.assertLess(symbols["_vsync"], symbols[".remove_VBL"])
        self.assertLessEqual(symbols["s__DATA"], symbols["_mine_sim"])
        self.assertLess(symbols["_mine_sim"], symbols["_ui"])
        self.assertLess(symbols["_ui"], symbols["s__DATA"] + symbols["l__DATA"])
        self.assertGreaterEqual(symbols["_mine_window_y"], symbols["s__DATA"])
        self.assertLess(symbols["_mine_window_y"], symbols["s__DATA"] + symbols["l__DATA"])
        self.assertGreaterEqual(symbols["_mine_panel_phase"], symbols["s__DATA"])
        self.assertLess(symbols["_mine_panel_phase"], symbols["s__DATA"] + symbols["l__DATA"])
        self.assertNotEqual(symbols["_mine_panel_phase"], symbols["_mine_window_y"])
        self.assertGreaterEqual(symbols["_mine_view_scroll"], symbols["s__DATA"])
        self.assertLess(symbols["_mine_view_scroll"], symbols["s__DATA"] + symbols["l__DATA"])
        self.assertEqual(info["panel_bounds"],
                         [[0, 0, 0, 0], [8, 8, 4, 2], [5, 7, 10, 4], [3, 6, 14, 6], [1, 5, 18, 8]])
        self.assertGreaterEqual(symbols["_world_chosen_levels"], symbols["s__DATA"])
        self.assertLessEqual(symbols["_world_chosen_levels"] + 4, symbols["s__DATA"] + symbols["l__DATA"])

    def test_mixed_rom_and_symbols(self):
        with tempfile.TemporaryDirectory() as work:
            rom = Path(work) / preview.ROM.name
            noi = rom.with_suffix(".noi")
            rom.write_bytes(preview.ROM.read_bytes())
            actual_symbols = preview.ROM.with_suffix(".noi").read_bytes()
            noi.write_bytes(actual_symbols + b"\n")
            with self.assertRaisesRegex(ValueError, "matching native replay"):
                preview.telemetry_metadata(rom, preview.REPLAY)
            noi.write_bytes(actual_symbols)
            rom.write_bytes(rom.read_bytes()[:-1])
            with self.assertRaisesRegex(ValueError, "matching native replay"):
                preview.telemetry_metadata(rom, preview.REPLAY)

    def test_failed_replay_cannot_qualify_matching_bytes(self):
        with tempfile.TemporaryDirectory() as work:
            replay_path = Path(work) / "native-replay.json"
            replay = json.loads(preview.REPLAY.read_bytes())
            replay["first_failure"] = "fixture: native assertion failed"
            replay_path.write_text(json.dumps(replay))
            with self.assertRaisesRegex(ValueError, "native replay did not pass"):
                preview.telemetry_metadata(preview.ROM, replay_path)

    def test_model_definition_matches_native_replay(self):
        with tempfile.TemporaryDirectory() as work:
            qualified = preview.verified_model(preview.ROM, preview.REPLAY, preview.STATE_MODEL)
            model = json.loads(qualified)
            model["definition_sha256"] = "0" * 64
            stale_path = Path(work) / "manifest.json"
            stale_path.write_text(json.dumps(model))
            with self.assertRaisesRegex(ValueError, "state model needs to match"):
                preview.verified_model(preview.ROM, preview.REPLAY, stale_path)

    def test_http_rejects_expired_receipt(self):
        class QuietHandler(preview.PreviewHandler):
            def log_message(self, *_args):
                pass

        for release in ("mine-v1", "mine-works"):
            with self.subTest(release=release):
                expired = preview.ACCEPTANCE.parent / release / "integration" / "native-replay.json"
                self.assertTrue(expired.is_file(), "the archived native replay is missing")
                handler = partial(QuietHandler, runtime=preview.DEFAULT_RUNTIME, replay=expired)
                with preview.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
                    listener = Thread(target=server.serve_forever)
                    listener.start()
                    try:
                        for path in ("/telemetry.json", "/state-model.json", "/current.gbc"):
                            connection = HTTPConnection(*server.server_address, timeout=5)
                            try:
                                connection.request("HEAD", path)
                                response = connection.getresponse()
                                self.assertEqual(response.status, 200 if path == "/current.gbc" else 409, path)
                                self.assertEqual(response.read(), b"")
                            finally:
                                connection.close()
                    finally:
                        server.shutdown()
                        listener.join()


if __name__ == "__main__":
    unittest.main()
