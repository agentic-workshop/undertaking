"""Pinned House release shared by Sites staging and local worker checks."""
from pathlib import Path

ROM_SHA256 = "f942cd2e2f8b9bc1ce57214b8310af5ad5784f2843dc9be716b3b7777797801e"
RELEASE = Path("acceptance/undertaking-bell/release") / ROM_SHA256[:8]
