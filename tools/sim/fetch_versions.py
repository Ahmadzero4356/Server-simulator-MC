#!/usr/bin/env python3
"""Download the Paper server and plugin jars named in a versions file.

Usage: fetch_versions.py VERSIONS_JSON SERVER_DIR EXPECTED_PAPER_VERSION

VERSIONS_JSON format:
{
  "paper":   {"version": "26.3", "url": "https://...", "sha256": "<64 hex>"},
  "plugins": [{"name": "Skript.jar", "url": "https://...", "sha256": "<64 hex>"}]
}

Rules (any violation exits with status 1 before anything is written to SERVER_DIR):
- every URL must be https;
- every entry must have a sha256 (64 hex characters);
- paper.version must equal EXPECTED_PAPER_VERSION (the workflow's paper_version input);
- plugin names must be plain *.jar filenames, unique;
- a download whose SHA-256 differs from the listed value is rejected.

Output: SERVER_DIR/paper.jar and SERVER_DIR/plugins/<name>.
Standard library only.
"""

import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request

HEX64 = re.compile(r"^[0-9a-f]{64}$")
JAR_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.jar$")


class VersionsError(Exception):
    pass


def validate(data, expected_paper_version):
    """Return (paper_entry, plugin_entries) or raise VersionsError."""
    if not isinstance(data, dict):
        raise VersionsError("versions file must be a JSON object")

    paper = data.get("paper")
    if not isinstance(paper, dict):
        raise VersionsError("missing 'paper' entry")
    if paper.get("version") != expected_paper_version:
        raise VersionsError(
            f"paper version in file is {paper.get('version')!r}, "
            f"but paper_version input is {expected_paper_version!r}"
        )
    checked = [("paper", paper)]

    plugins = data.get("plugins", [])
    if not isinstance(plugins, list):
        raise VersionsError("'plugins' must be a list")
    names = set()
    for p in plugins:
        if not isinstance(p, dict):
            raise VersionsError("each plugin entry must be an object")
        name = p.get("name", "")
        if not JAR_NAME.match(name):
            raise VersionsError(f"invalid plugin file name: {name!r}")
        if name.lower() in names:
            raise VersionsError(f"duplicate plugin file name: {name!r}")
        names.add(name.lower())
        checked.append((name, p))

    for label, entry in checked:
        url = entry.get("url", "")
        if not isinstance(url, str) or not url.startswith("https://"):
            raise VersionsError(f"{label}: URL must start with https://")
        sha = entry.get("sha256", "")
        if not isinstance(sha, str) or not HEX64.match(sha):
            raise VersionsError(f"{label}: sha256 is missing or not 64 lowercase hex characters")

    return paper, plugins


def download(url):
    """Return the bytes at url (separate function so tests can replace it)."""
    try:
        with urllib.request.urlopen(url, timeout=120) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        raise VersionsError(f"download failed: {url} returned HTTP {e.code}") from e
    except urllib.error.URLError as e:
        raise VersionsError(f"download failed: {url}: {e.reason}") from e


def fetch_one(url, sha256, dest):
    data = download(url)
    actual = hashlib.sha256(data).hexdigest()
    if actual != sha256:
        raise VersionsError(
            f"SHA-256 mismatch for {url}: expected {sha256}, got {actual}"
        )
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".part"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, dest)


def main(argv):
    if len(argv) != 4:
        print(__doc__, file=sys.stderr)
        return 2
    versions_path, server_dir, expected = argv[1], argv[2], argv[3]
    try:
        with open(versions_path, encoding="utf-8") as f:
            data = json.load(f)
        paper, plugins = validate(data, expected)
        fetch_one(paper["url"], paper["sha256"], os.path.join(server_dir, "paper.jar"))
        print(f"paper {paper['version']}: verified")
        for entry in plugins:
            dest = os.path.join(server_dir, "plugins", entry["name"])
            fetch_one(entry["url"], entry["sha256"], dest)
            print(f"plugin {entry['name']}: verified")
    except (VersionsError, OSError, json.JSONDecodeError) as e:
        print(f"::error::{e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
