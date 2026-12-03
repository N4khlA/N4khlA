#!/usr/bin/env python3
"""Re-download the self-hosted README images listed in assets/sources.json.

A file is only replaced when the new download is a clean SVG, so an outage at
one of the services keeps the last good copy instead of breaking the README.
To add an image: put its path and URL in sources.json, then run this script.
"""
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "assets" / "sources.json"
UNSAFE = re.compile(rb"<script|javascript:|\son\w+\s*=", re.I)


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "readme-asset-refresh"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def main() -> int:
    sources = json.loads(SOURCES.read_text())
    changed = failed = 0
    for rel, url in sources.items():
        path = ROOT / rel
        try:
            data = fetch(url)
        except Exception as exc:  # network error, 4xx/5xx, timeout
            print(f"keep  {rel}: {exc}")
            failed += 1
            continue
        if b"<svg" not in data[:2048] or UNSAFE.search(data):
            print(f"keep  {rel}: response is not a clean SVG")
            failed += 1
            continue
        if path.exists() and path.read_bytes() == data:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        print(f"update {rel}")
        changed += 1
    print(f"{changed} updated, {failed} kept after a failed download, {len(sources)} total")
    # Fail only if everything failed: that points at a broken runner, not one flaky service.
    return 1 if failed == len(sources) else 0


if __name__ == "__main__":
    sys.exit(main())
