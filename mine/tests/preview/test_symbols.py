"""Validate the address map and reject mismatched build inputs."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


MINE = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("mine_preview", MINE / "tools/preview/serve.py")
preview = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(preview)


class TelemetryMetadataTest(unittest.TestCase):
    def test_verified_map(self):
        info = preview.telemetry_metadata(preview.ROM, preview.REPLAY)
        frozen = json.loads(preview.REPLAY.read_text())["rom"]
        self.assertEqual(info["rom_sha256"], frozen["sha256"])
        self.assertEqual(info["noi_sha256"], frozen["noi_sha256"])
        symbols = info["symbols"]
        self.assertLess(symbols["_vsync"], symbols[".remove_VBL"])
        self.assertLessEqual(symbols["s__DATA"], symbols["_mine_sim"])
        self.assertLess(symbols["_mine_sim"], symbols["_ui"])
        self.assertLess(symbols["_ui"], symbols["s__DATA"] + symbols["l__DATA"])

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


if __name__ == "__main__":
    unittest.main()
