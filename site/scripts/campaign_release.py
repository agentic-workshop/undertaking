"""Pinned House release shared by Sites staging and local worker checks."""
from pathlib import Path

ROM_SHA256 = "ce9aaf07efed81a9b4362e77c9c06b5f5b2396a8bd9aff733fdc33cd663c1d68"
RELEASE = Path("acceptance/undertaking-survey/release") / ROM_SHA256[:8]
