"""Pinned House release shared by Sites staging and local worker checks."""
from pathlib import Path

ROM_SHA256 = "1d7fb4c57ce418ccf5e3c209dca4cda2e6faf3fd4ffbbc74021822c59679a54f"
RELEASE = Path("acceptance/undertaking-exchange/release") / ROM_SHA256[:8]
