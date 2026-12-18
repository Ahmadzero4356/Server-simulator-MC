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
ALLOWED_HOSTS = {"fill.papermc.io", "fill-data.papermc.io", "github.com"}
PAPER_API = "https://fill.papermc.io/v3/projects/paper/versions/{version}/builds/latest"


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
        host = url[len("https://"):].split("/", 1)[0]
        if host not in ALLOWED_HOSTS:
            raise VersionsError(f"{label}: host {host!r} is not in the allowed list")
        sha = entry.get("sha256", "")
        if not isinstance(sha, str) or not HEX64.match(sha):
            raise VersionsError(f"{label}: sha256 is missing or not 64 lowercase hex characters")

    return paper, plugins


USER_AGENT = "Server-simulator-MC/0.1 (+https://github.com/Ahmadzero4356/Server-simulator-MC)"


def download(url):
    """Return the bytes at url (separate function so tests can replace it).

    Sends a descriptive User-Agent: the default "Python-urllib" is refused by
    some download hosts (fill-data.papermc.io answered HTTP 403 to it on runners).
    """
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        raise VersionsError(f"download failed: {url} returned HTTP {e.code}") from e
    except urllib.error.URLError as e:
        raise VersionsError(f"download failed: {url}: {e.reason}") from e


def resolve_paper_from_api(version, get=None):
    """Ask Paper's v3 API for the latest build of `version`.

    Returns (url, sha256). Expected shape (verified only in CI, not locally):
    {"downloads": {"server:default": {"url": ..., "checksums": {"sha256": ...}}}}
    """
    import json as _json
    raw = (get or download)(PAPER_API.format(version=version))
    try:
        info = _json.loads(raw.decode("utf-8"))
        entry = info["downloads"]["server:default"]
        url = entry["url"]
        sha = entry["checksums"]["sha256"]
    except (KeyError, TypeError, ValueError, UnicodeDecodeError) as e:
        raise VersionsError(f"unexpected Paper API response for {version}: {e}") from e
    if not isinstance(url, str) or not url.startswith("https://"):
        raise VersionsError("Paper API returned a non-https download URL")
    host = url[len("https://"):].split("/", 1)[0]
    if host not in ALLOWED_HOSTS:
        raise VersionsError(f"Paper API download host {host!r} is not allowed")
    if not isinstance(sha, str) or not HEX64.match(sha):
        raise VersionsError("Paper API returned an invalid sha256")
    return url, sha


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
        if paper.get("source") == "api":
            # Option (ب): take URL and SHA from Paper's own JSON, not from the file.
            url, sha = resolve_paper_from_api(paper["version"])
            paper = {"version": paper["version"], "url": url, "sha256": sha}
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
