"""Validate the address map and reject mismatched build inputs."""
import hashlib
import importlib.util
import json
from functools import partial
from http.client import HTTPConnection
from pathlib import Path
import tempfile
from threading import Thread
import unittest
from unittest.mock import patch


MINE = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("mine_preview", MINE / "tools/preview/serve.py")
preview = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(preview)
PANEL_BOUNDS = [[0, 0, 0, 0], [8, 8, 4, 2], [5, 7, 10, 4], [3, 6, 14, 6], [1, 5, 18, 8]]
PANEL_BYTES = bytes(value for row in PANEL_BOUNDS for value in row)


def sha(data):
    return hashlib.sha256(data).hexdigest()


class TelemetryMetadataTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        directory = Path(work.name)
        self.rom = directory / "fixture.gbc"
        self.noi = self.rom.with_suffix(".noi")
        self.replay = directory / "native-replay.json"
        self.model = directory / "manifest.json"
        self.definition_sha = sha(b"model definition\n")

    def test_default_acceptance_keeps_both_zoom_builds_available(self):
        root = self.rom.parent
        corrected = root / "undertaking-zoom-fix"
        baseline = root / "undertaking-zoom"
        for archive, image in ((corrected, b"corrected"), (baseline, b"baseline")):
            record = archive / "integration" / "native-replay.json"
            record.parent.mkdir(parents=True)
            record.write_text(json.dumps({"rom": {"sha256": sha(image)}}))
        with patch.multiple(preview, ZOOM_FIX=corrected, ZOOM=baseline):
            for archive, image in ((corrected, b"corrected"), (baseline, b"baseline"),
                                   (preview.ACCEPTANCE, b"unknown")):
                self.rom.write_bytes(image)
                self.assertEqual(preview.default_acceptance(self.rom), archive)

    def fixture(self, schema=3, *, panel_symbol=None, omit=(), extra_symbols=None, panel_bytes=PANEL_BYTES,
                field_guide=False, invalid_title=False):
        rom = bytearray(0x20000 if schema >= 4 else 0x10000 if schema == 3 else 0x8000)
        if schema >= 3:
            rom[0x147] = 0x19  # MBC5
            rom[0x148] = schema - 2
        ui = 0xc822 if schema >= 3 else 0xc808
        symbols = {"_mine_sim": 0xc692, "_ui": ui, "_mine_window_y": ui + 0x0f,
                   "_vsync": 0x1bd, ".remove_VBL": 0x1cd, "s__DATA": 0xc0a0, "l__DATA": 0xe43}
        if schema < 3:
            symbols["_world_chosen_levels"] = 0xce4d
        if schema >= 2:
            # The enriched example places the table in switchable ROM bank 2.
            symbols.update(_mine_panel_phase=ui + 0x1f, _mine_view_scroll=ui + 0x20,
                           _mine_panel_bounds=panel_symbol if panel_symbol is not None else
                           (0x24280 if schema >= 3 else 0x6280))
            offset = 0x8280 if schema >= 3 else 0x6280
            rom[offset:offset + len(panel_bytes)] = panel_bytes
        if schema >= 4:
            symbols.update(_ui_title_init=0x14a85, _codex_page=ui + 0x0a, _mine_frame_settled=ui + 0x0b)
        if schema == 5:
            symbols.update(_mine_zoom_telemetry=ui + 0x28, _mine_zoom_oam_roles=0xd9d8)
        symbols.update(extra_symbols or {})
        for name in omit:
            symbols.pop(name)
        noi = "".join(f"DEF {name} 0x{address:X}\n" for name, address in symbols.items()).encode("ascii")
        states = {"MINE_MODE_CODEX": {"value": 5}} if field_guide or schema >= 4 else {}
        if schema >= 4:
            states.update(MINE_MODE_TITLE={"value": 6}, MINE_MODE_TITLE_CODEX={"value": 8 if invalid_title else 7})
        machines = {"MINE_FSM_MODE": {"states": states}} if states else {}
        if schema == 5:
            machines["MINE_FSM_ZOOM"] = {"states": {
                name: {"value": value} for value, name in enumerate(preview.ZOOM_STATES)}}
        model_bytes = json.dumps({"schema_version": 1, "definition_sha256": self.definition_sha,
                                  "machines": machines}, indent=2).encode() + b"\n"
        model = {"definition_sha256": self.definition_sha}
        if schema >= 3:
            model["manifest_sha256"] = sha(model_bytes)
        else:
            self.replay.with_name("transition-manifest.json").write_bytes(model_bytes)
        record = {"first_failure": None, "rom": {"sha256": sha(rom), "noi_sha256": sha(noi), "bytes": len(rom)},
                  "model": model}
        self.rom.write_bytes(rom)
        self.noi.write_bytes(noi)
        self.replay.write_text(json.dumps(record))
        self.model.write_bytes(model_bytes)
        return record

    def test_enriched_map_and_banked_panel_bounds(self):
        frozen = self.fixture()
        info = preview.telemetry_metadata(self.rom, self.replay)
        self.assertEqual(info["schema_version"], 3)
        self.assertEqual(info["rom_sha256"], frozen["rom"]["sha256"])
        self.assertEqual(info["noi_sha256"], frozen["rom"]["noi_sha256"])
        self.assertEqual(info["replay_sha256"], sha(self.replay.read_bytes()))
        self.assertEqual(info["model_sha256"], frozen["model"]["manifest_sha256"])
        self.assertEqual(info["fsm_sha256"], self.definition_sha)
        symbols = info["symbols"]
        self.assertNotIn("_world_chosen_levels", symbols)
        self.assertLess(symbols["_vsync"], symbols[".remove_VBL"])
        self.assertLessEqual(symbols["s__DATA"], symbols["_mine_sim"])
        self.assertLess(symbols["_mine_sim"], symbols["_ui"])
        self.assertNotEqual(symbols["_mine_panel_phase"], symbols["_mine_window_y"])
        for name in ("_ui", "_mine_window_y", "_mine_panel_phase", "_mine_view_scroll"):
            self.assertGreaterEqual(symbols[name], symbols["s__DATA"])
            self.assertLess(symbols[name], symbols["s__DATA"] + symbols["l__DATA"])
        self.assertEqual(info["panel_bounds"], PANEL_BOUNDS)

    def test_legacy_maps(self):
        for version in (1, 2):
            with self.subTest(version=version):
                self.fixture(version)
                info = preview.telemetry_metadata(self.rom, self.replay)
                self.assertEqual(info["schema_version"], version)
                self.assertEqual(info["symbols"]["_world_chosen_levels"], 0xce4d)
                if version == 2:
                    self.assertEqual(info["panel_bounds"], PANEL_BOUNDS)
                else:
                    self.assertNotIn("panel_bounds", info)
                self.assertEqual(preview.verified_model(self.rom, self.replay, self.model), self.model.read_bytes())

    def test_title_uses_the_linked_page_and_both_qualified_modes(self):
        self.fixture(4)
        info = preview.telemetry_metadata(self.rom, self.replay)
        self.assertEqual(info["rom_bytes"], 0x20000)
        self.assertEqual(info["schema_version"], 4)
        self.assertEqual(info["symbols"]["_codex_page"], info["symbols"]["_ui"] + 10)
        self.assertEqual(info["symbols"]["_mine_frame_settled"], info["symbols"]["_ui"] + 11)
        self.check_http(self.replay, 200, field_guide=True)

        self.fixture(4, invalid_title=True)
        self.check_http(self.replay, 409)

        self.fixture(4, omit=("_codex_page",))
        self.check_http(self.replay, 409)

    def test_invalid_panel_symbols(self):
        for symbol in (0x14280, 0x4280, 0x240, 0x24000 - 4, 0x27ff8, 0x44280):
            with self.subTest(symbol=hex(symbol)):
                self.fixture(panel_symbol=symbol)
                with self.assertRaisesRegex(ValueError, "linked panel bounds are outside"):
                    preview.telemetry_metadata(self.rom, self.replay)
        self.fixture(panel_bytes=bytes(20))
        with self.assertRaisesRegex(ValueError, "outside the mine field"):
            preview.telemetry_metadata(self.rom, self.replay)
        self.fixture(omit=("_mine_view_scroll",))
        with self.assertRaisesRegex(KeyError, "_mine_view_scroll"):
            preview.telemetry_metadata(self.rom, self.replay)

    def test_vblank_wait_must_be_in_fixed_bank(self):
        self.fixture(extra_symbols={"_vsync": 0x14000, ".remove_VBL": 0x14010})
        with self.assertRaisesRegex(ValueError, "VBlank wait is outside the fixed ROM bank"):
            preview.telemetry_metadata(self.rom, self.replay)

    def test_zoom_uses_the_linked_fixed_layout_and_exact_model(self):
        self.fixture(5)
        info = preview.telemetry_metadata(self.rom, self.replay)
        self.assertEqual(info["schema_version"], 5)
        self.assertEqual(info["symbols"]["_mine_zoom_telemetry"], info["symbols"]["_ui"] + 0x28)
        self.assertEqual(info["symbols"]["_mine_zoom_oam_roles"], 0xd9d8)
        self.check_http(self.replay, 200, field_guide=True)

        manifest = json.loads(self.model.read_bytes())
        manifest["machines"]["MINE_FSM_ZOOM"]["states"]["MINE_ZOOM_DETAIL"]["value"] = 3
        self.model.write_text(json.dumps(manifest))
        replay = json.loads(self.replay.read_bytes())
        replay["model"]["manifest_sha256"] = sha(self.model.read_bytes())
        self.replay.write_text(json.dumps(replay))
        self.check_http(self.replay, 409)

        self.fixture(5, extra_symbols={"_mine_zoom_telemetry": 0xcfe8})
        self.check_http(self.replay, 409)
        self.fixture(5, omit=("_mine_frame_settled",))
        self.check_http(self.replay, 409)
        self.fixture(5, extra_symbols={"_mine_zoom_oam_roles": 0xdff0})
        self.check_http(self.replay, 409)

    def test_mixed_rom_and_symbols(self):
        self.fixture()
        actual_symbols = self.noi.read_bytes()
        self.noi.write_bytes(actual_symbols + b"\n")
        with self.assertRaisesRegex(ValueError, "matching native replay"):
            preview.telemetry_metadata(self.rom, self.replay)
        self.noi.write_bytes(actual_symbols)
        self.rom.write_bytes(self.rom.read_bytes()[:-1])
        with self.assertRaisesRegex(ValueError, "matching native replay"):
            preview.telemetry_metadata(self.rom, self.replay)

    def test_failed_replay_cannot_qualify_matching_bytes(self):
        replay = self.fixture()
        replay["first_failure"] = "fixture: native assertion failed"
        self.replay.write_text(json.dumps(replay))
        with self.assertRaisesRegex(ValueError, "native replay did not pass"):
            preview.telemetry_metadata(self.rom, self.replay)

    def test_enriched_replay_needs_exact_model_identity(self):
        replay = self.fixture()
        del replay["model"]["manifest_sha256"]
        self.replay.write_text(json.dumps(replay))
        with self.assertRaisesRegex(ValueError, "exact state model identity"):
            preview.telemetry_metadata(self.rom, self.replay)

    def test_model_definition_and_bytes_match_native_replay(self):
        for version in (2, 3):
            with self.subTest(version=version):
                self.fixture(version)
                qualified = preview.verified_model(self.rom, self.replay, self.model)
                self.model.write_bytes(qualified + b"\n")
                with self.assertRaisesRegex(ValueError, "byte for byte"):
                    preview.verified_model(self.rom, self.replay, self.model)
                model = json.loads(qualified)
                model["definition_sha256"] = "0" * 64
                self.model.write_text(json.dumps(model))
                with self.assertRaisesRegex(ValueError, "state model needs to match"):
                    preview.verified_model(self.rom, self.replay, self.model)

    def check_http(self, replay, graph_status, *, field_guide=False):
        class QuietHandler(preview.PreviewHandler):
            def log_message(self, *_args):
                pass

        handler = partial(QuietHandler, runtime=preview.DEFAULT_RUNTIME, rom=self.rom, replay=replay, model=self.model)
        with preview.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            listener = Thread(target=server.serve_forever)
            listener.start()
            try:
                for path, status in (("/telemetry.json", graph_status), ("/state-model.json", graph_status),
                                     ("/current.gbc", 200)):
                    connection = HTTPConnection(*server.server_address, timeout=5)
                    try:
                        connection.request("HEAD", path)
                        response = connection.getresponse()
                        self.assertEqual(response.status, status, path)
                        self.assertEqual(response.read(), b"")
                    finally:
                        connection.close()
                if graph_status == 200:
                    connection = HTTPConnection(*server.server_address, timeout=5)
                    try:
                        connection.request("GET", "/telemetry.json")
                        response = connection.getresponse()
                        self.assertEqual(response.status, 200)
                        self.assertIs(json.load(response)["has_field_guide"], field_guide)
                    finally:
                        connection.close()
            finally:
                server.shutdown()
                listener.join()

    def test_http_rejects_expired_receipt(self):
        self.fixture()
        for release in ("mine-v1", "mine-works", "mine-panels", "mine-enrichment"):
            with self.subTest(release=release):
                expired = preview.ACCEPTANCE.parent / release / "integration" / "native-replay.json"
                self.assertTrue(expired.is_file(), "the archived native replay is missing")
                self.check_http(expired, 409)

    def test_http_requires_exact_model(self):
        self.fixture()
        self.check_http(self.replay, 200)
        self.model.write_bytes(self.model.read_bytes() + b"\n")
        self.check_http(self.replay, 409)

    def test_http_reads_field_guide_from_the_qualified_model(self):
        self.fixture(field_guide=True)
        self.check_http(self.replay, 200, field_guide=True)
        self.model.write_bytes(self.model.read_bytes().replace(b"MINE_MODE_CODEX", b"STATE_REMOVED"))
        self.check_http(self.replay, 409)


if __name__ == "__main__":
    unittest.main()
