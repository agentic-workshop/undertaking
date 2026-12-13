"""Pinned House release shared by Sites staging and local worker checks."""
from pathlib import Path

ROM_SHA256 = "69e50c3bdad1b99ee9a1aaadf12e602a83cd29da231b51d5259f3a040a71d1e8"
RELEASE = Path("acceptance/undertaking-reach/release") / ROM_SHA256[:8]
