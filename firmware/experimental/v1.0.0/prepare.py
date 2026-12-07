#!/usr/bin/env python3
"""AERVOLA 1.0.0: reproduce exact v0.27 source and change ONLY Zigbee identity/version.

Requires the public, SHA-verified v0.27 SOURCE archive:
https://github.com/OstrokolovNikita/airwick-nrf52840-public/tree/main/firmware/v0.27
Usage: python firmware/experimental/v1.0.0/prepare.py /path/to/AirWick-nRF52840-v0.27-SOURCE.tar.gz
Then cd aervola-build-v1.0.0 and run:
west build -b promicro_nrf52840/nrf52840/uf2 . -d build -p always --no-sysbuild
"""
import hashlib
from pathlib import Path
import re
import shutil
import sys
import tarfile
import tempfile

ORIGINAL_MAIN_SHA256 = "458cf04c7d7fb22d50721d1f60349f6829da26e5871f51e047d37db4f2ac980f"
DESTINATION = Path("aervola-build-v1.0.0")
assert len("AirWick_nRF52840") == len("AERVOLA_nRF52840") == 16

if len(sys.argv) != 2 or not Path(sys.argv[1]).is_file():
    sys.exit("Pass the exact v0.27 SOURCE .tar.gz path")
if DESTINATION.exists():
    sys.exit(f"Refusing to overwrite {DESTINATION}")

with tempfile.TemporaryDirectory() as tmp:
    with tarfile.open(sys.argv[1], "r:gz") as archive:
        for entry in archive.getmembers():
            path = Path(entry.name)
            if path.is_absolute() or ".." in path.parts or not (entry.isfile() or entry.isdir()):
                raise ValueError(f"Unsafe archive entry {entry.name}")
        archive.extractall(tmp, filter="data")
    matches = [
        p for p in Path(tmp).rglob("src/main.c")
        if hashlib.sha256(p.read_bytes()).hexdigest() == ORIGINAL_MAIN_SHA256
    ]
    assert len(matches) == 1, "Original v0.27 src/main.c SHA mismatch"
    src = matches[0]
    old = src.read_text(encoding="utf-8")
    new = old
    for before, after in [
        (r'"\020AirWick_nRF52840"', r'"\020AERVOLA_nRF52840"'),
        (r'"\005v0.27"', r'"\006v1.0.0"'),
    ]:
        assert new.count(before) == 1, f"Source mismatch: {before}"
        new = new.replace(before, after)
    pattern = r"(?m)^(\s*static\s+zb_uint8_t\s+app_version\s*=\s*)\d+(\s*;)"
    assert len(re.findall(pattern, new)) == 1, "AppVersion declaration not found"
    new = re.sub(pattern, lambda m: m.group(1) + "100" + m.group(2), new)
    assert old != new
    src.write_text(new, encoding="utf-8", newline="")
    shutil.copytree(src.parent.parent, DESTINATION)
    print("SOURCE READY", DESTINATION)
    print("v0.27 main.c SHA-256:", ORIGINAL_MAIN_SHA256)
    print("v1.0.0 main.c SHA-256:", hashlib.sha256((DESTINATION/"src/main.c").read_bytes()).hexdigest())
    print("Only model ID, swBuildId, and Basic.app_version changed; NVS, clusters and behavior untouched.")
