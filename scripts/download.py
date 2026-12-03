#!/usr/bin/env python3
"""Stage the stable splify2 and steer-core packages for one feed format."""

import argparse
import hashlib
import json
import re
import shutil
import tempfile
import time
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import urlopen


MANIFEST = "https://raw.githubusercontent.com/splify2/releases/main/version.json"
ASSET_URL = re.compile(
    r"https://github\.com/splify2/(?:releases|splify2|steer)/releases/download/"
    r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.+-]+"
)


def stable_product(manifest, name):
    product = manifest["products"][name]
    matches = [
        release for release in product["versions"]
        if release["version"] == product["stable"] and release["channel"] == "stable"
    ]
    if len(matches) != 1:
        raise ValueError(f"{name}: expected exactly one stable release")
    return matches[0]


def download(asset, directory):
    name = asset["name"]
    expected_size = asset["size"]
    destination = directory / name
    for url in asset["urls"]:
        if not ASSET_URL.fullmatch(url) or urlsplit(url).path.rsplit("/", 1)[-1] != name:
            raise ValueError(f"{name}: unexpected release URL {url}")
        for attempt in range(3):
            try:
                with urlopen(url, timeout=60) as response:
                    data = response.read(expected_size + 1)
            except (OSError, URLError) as error:
                print(f"{name}: attempt {attempt + 1} at {url}: {error}", flush=True)
                time.sleep(2 ** attempt)
                continue
            if len(data) != expected_size or hashlib.sha256(data).hexdigest() != asset["sha256"]:
                raise ValueError(f"{name}: size or SHA-256 mismatch")
            destination.write_bytes(data)
            return destination
    raise RuntimeError(f"{name}: all release URLs failed")


def stage(manifest, extension, output):
    if manifest["schema"] != 1:
        raise ValueError("Unsupported splify2 release manifest schema")

    panel = stable_product(manifest, "splify2")
    core = stable_product(manifest, "steer")
    panel_arch = {"apk": "noarch", "ipk": "all"}[extension]
    panel_name = re.compile(rf"splify2-[A-Za-z0-9.+-]+_{panel_arch}\.{extension}")
    core_name = re.compile(rf"steer-core-[A-Za-z0-9.+-]+_([a-z0-9_][a-z0-9_-]*)\.{extension}")
    panel_assets = [asset for asset in panel["assets"] if panel_name.fullmatch(asset["name"])]
    if len(panel_assets) != 1:
        raise ValueError(f"splify2: expected exactly one {extension} package")

    cores = {}
    for asset in core["assets"]:
        match = core_name.fullmatch(asset["name"])
        if match:
            arch = match[1]
            if arch in cores:
                raise ValueError(f"steer-core: duplicate architecture {arch}")
            cores[arch] = asset
    if not cores:
        raise ValueError(f"steer-core: no {extension} architectures found")

    output.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as workdir:
        cache = Path(workdir)
        panel_file = download(panel_assets[0], cache)
        for arch, asset in sorted(cores.items()):
            feed = output / arch
            feed.mkdir()
            shutil.copyfile(panel_file, feed / panel_file.name)
            core_file = download(asset, cache)
            shutil.move(core_file, feed / core_file.name)
    print(f"splify2 {panel['version']}, steer-core {core['version']}: {len(cores)} {extension} feeds")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("format", choices=("apk", "ipk"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--manifest", type=Path, help="Reuse a previously downloaded release manifest")
    args = parser.parse_args()
    if args.manifest:
        manifest = json.loads(args.manifest.read_text())
    else:
        with urlopen(MANIFEST, timeout=60) as response:
            manifest = json.load(response)
    stage(manifest, args.format, args.output)


if __name__ == "__main__":
    main()
