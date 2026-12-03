#!/usr/bin/env python3
"""Check APK index metadata and use apk's package name and version on disk."""

import json
import re
import sys
from pathlib import Path


arch = sys.argv[1]
index = json.loads(Path("index.json").read_text())
packages = index["packages"]
arches = {"splify2": "noarch", "steer-core": arch}
if packages.keys() != arches.keys():
    raise ValueError(f"Unexpected APK index packages: {list(packages)}")

for name, suffix in arches.items():
    version = packages[name]
    if not re.fullmatch(r"[a-zA-Z0-9.+_~-]+", version):
        raise ValueError(f"Unexpected APK version: {version}")
    source, = Path.cwd().glob(f"{name}-*_{suffix}.apk")
    source.rename(f"{name}-{version}.apk")
