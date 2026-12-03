#!/usr/bin/env python3
"""Generate a browsable catalog of the published OpenWrt feeds."""

import json
import sys
from html import escape
from pathlib import Path


SITE_URL = "https://2grey.github.io/splify2-feed"
README = "https://github.com/2Grey/splify2-feed#как-подключить-фид"
RELEASES = "https://github.com/splify2/releases/releases"
FEEDS = (
    ("24.10", "opkg", "IPK", "Packages.gz", "splify2-feed.pub"),
    ("25.12", "apk", "APK", "packages.adb", "splify2-feed.pem"),
)


def link(url, label):
    return f'<a href="{escape(url)}">{escape(label)}</a>'


def link_list(links):
    return "<ul>\n" + "\n".join(f"  <li>{link(url, label)}</li>" for url, label in links) + "\n</ul>"


def page(directory, heading, content):
    (directory / "index.html").write_text(f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(heading)} · splify2-feed</title>
  <style>
    :root {{ color-scheme: light dark; font-family: system-ui, sans-serif; }}
    body {{ max-width: 52rem; margin: 3rem auto; padding: 0 1.25rem; line-height: 1.6; }}
    code, a {{ overflow-wrap: anywhere; }}
  </style>
</head>
<body>
<main>
<h1>{escape(heading)}</h1>
{content}
</main>
</body>
</html>
""", encoding="utf-8")


def main():
    site = Path(sys.argv[1])
    products = json.loads(Path(sys.argv[2]).read_bytes())["products"]
    versions = f"splify2 {products['splify2']['stable']} и steer-core {products['steer']['stable']}"
    home = link_list([
        (f"{release}/", f"OpenWrt {release} · {format_name}")
        for release, _, format_name, _, _ in FEEDS
    ] + [
        ("keys/", "Открытые ключи"),
        (README, "Подключение фида"),
        (RELEASES, "Официальные релизы splify2"),
    ])
    page(site, "splify2 OpenWrt Feed", f"<p>Подписанные фиды пакетов {escape(versions)}.</p>\n{home}")
    page(
        site / "keys",
        "Открытые ключи",
        f'<p>{link("../", "Все фиды")}</p>\n' + link_list([
            (key, f"OpenWrt {release} · {key}") for release, _, _, _, key in FEEDS
        ]),
    )

    for release, manager, format_name, index, key in FEEDS:
        version_dir = site / release
        arch_dirs = sorted(item for item in version_dir.iterdir() if item.is_dir())
        if not arch_dirs:
            raise ValueError(f"No architectures in the OpenWrt {release} feed")
        page(
            version_dir,
            f"OpenWrt {release} · {format_name}",
            f'<p>{link("../", "Все фиды")}</p>\n' + link_list(
                (f"{arch.name}/", arch.name) for arch in arch_dirs
            ),
        )

        for arch in arch_dirs:
            if not (arch / index).is_file():
                raise ValueError(f"Missing {index} in {arch}")
            feed = f"{SITE_URL}/{release}/{arch.name}"
            if manager == "apk":
                feed = f"{feed}/{index}"
            files = sorted(item.name for item in arch.iterdir() if item.is_file() and item.name != "index.html")
            page(
                arch,
                f"OpenWrt {release} · {arch.name}",
                f'<p>{link("../", "Все архитектуры")}</p>\n'
                f'<p>Адрес фида для {manager}<br><code>{escape(feed)}</code></p>\n'
                f'<p>{link(f"../../keys/{key}", "Открытый ключ")}</p>\n'
                + link_list([(index, index)] + [(name, name) for name in files if name != index]),
            )


if __name__ == "__main__":
    main()
