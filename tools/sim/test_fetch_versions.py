"""Tests for fv.py. Run: python3 -I -m unittest discover -s tools/sim -p 'test_*.py'"""

import hashlib
import json
import os
import tempfile
import unittest
from unittest import mock

import fetch_versions as fv

GOOD = b"jar-bytes"
GOOD_SHA = hashlib.sha256(GOOD).hexdigest()


def make_file(tmp, data):
    path = os.path.join(tmp, "versions.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    return path


def base(paper_version="26.3", plugins=None):
    return {
        "paper": {"version": paper_version, "url": "https://fill.papermc.io/paper.jar", "sha256": GOOD_SHA},
        "plugins": plugins if plugins is not None else [
            {"name": "Skript.jar", "url": "https://fill.papermc.io/Skript.jar", "sha256": GOOD_SHA}
        ],
    }


class ValidateTests(unittest.TestCase):
    def test_valid_file_passes(self):
        paper, plugins = fv.validate(base(), "26.3")
        self.assertEqual(paper["version"], "26.3")
        self.assertEqual(len(plugins), 1)

    def test_paper_version_mismatch_rejected(self):
        with self.assertRaisesRegex(fv.VersionsError, "paper version"):
            fv.validate(base("1.21.5"), "26.3")

    def test_missing_sha_rejected(self):
        d = base()
        del d["plugins"][0]["sha256"]
        with self.assertRaisesRegex(fv.VersionsError, "sha256"):
            fv.validate(d, "26.3")

    def test_uppercase_or_short_sha_rejected(self):
        d = base()
        d["paper"]["sha256"] = GOOD_SHA.upper()
        with self.assertRaisesRegex(fv.VersionsError, "sha256"):
            fv.validate(d, "26.3")

    def test_http_url_rejected(self):
        d = base()
        d["plugins"][0]["url"] = "http://fill.papermc.io/Skript.jar"
        with self.assertRaisesRegex(fv.VersionsError, "https"):
            fv.validate(d, "26.3")

    def test_path_traversal_name_rejected(self):
        d = base(plugins=[{"name": "../evil.jar", "url": "https://x.invalid/a.jar", "sha256": GOOD_SHA}])
        with self.assertRaisesRegex(fv.VersionsError, "invalid plugin file name"):
            fv.validate(d, "26.3")

    def test_non_jar_name_rejected(self):
        d = base(plugins=[{"name": "run.sh", "url": "https://x.invalid/a.jar", "sha256": GOOD_SHA}])
        with self.assertRaisesRegex(fv.VersionsError, "invalid plugin file name"):
            fv.validate(d, "26.3")

    def test_duplicate_name_rejected(self):
        p = {"name": "A.jar", "url": "https://x.invalid/a.jar", "sha256": GOOD_SHA}
        with self.assertRaisesRegex(fv.VersionsError, "duplicate"):
            fv.validate(base(plugins=[p, dict(p)]), "26.3")

    def test_missing_paper_rejected(self):
        with self.assertRaisesRegex(fv.VersionsError, "paper"):
            fv.validate({"plugins": []}, "26.3")


class MainTests(unittest.TestCase):
    def test_sha_mismatch_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            versions = make_file(tmp, base())
            server = os.path.join(tmp, "server")
            os.makedirs(server)
            with mock.patch.object(fv, "download", return_value=b"tampered"):
                rc = fv.main(["x", versions, server, "26.3"])
            self.assertEqual(rc, 1)
            self.assertFalse(os.path.exists(os.path.join(server, "paper.jar")))

    def test_valid_download_installs_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            versions = make_file(tmp, base())
            server = os.path.join(tmp, "server")
            os.makedirs(server)
            with mock.patch.object(fv, "download", return_value=GOOD):
                rc = fv.main(["x", versions, server, "26.3"])
            self.assertEqual(rc, 0)
            self.assertTrue(os.path.isfile(os.path.join(server, "paper.jar")))
            self.assertTrue(os.path.isfile(os.path.join(server, "plugins", "Skript.jar")))

    def test_bad_file_fails_before_any_download(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = base()
            del d["paper"]["sha256"]
            versions = make_file(tmp, d)
            server = os.path.join(tmp, "server")
            os.makedirs(server)
            with mock.patch.object(fv, "download") as dl:
                rc = fv.main(["x", versions, server, "26.3"])
            self.assertEqual(rc, 1)
            dl.assert_not_called()

    def test_http_error_names_url(self):
        import urllib.error
        err = urllib.error.HTTPError("https://fill.papermc.io/paper.jar", 403, "Forbidden", None, None)
        with mock.patch.object(fv.urllib.request, "urlopen", side_effect=err):
            with self.assertRaisesRegex(fv.VersionsError, "fill.papermc.io/paper.jar.*403"):
                fv.download("https://fill.papermc.io/paper.jar")

    def test_shipped_default_file_is_valid(self):
        here = os.path.dirname(os.path.abspath(fv.__file__))
        with open(os.path.join(here, "default-versions.json"), encoding="utf-8") as f:
            fv.validate(json.load(f), "26.3")


if __name__ == "__main__":
    unittest.main()


class PaperApiTests(unittest.TestCase):
    GOOD = b'{"downloads": {"server:default": {"url": "https://fill-data.papermc.io/v1/objects/x/paper.jar", "checksums": {"sha256": "%s"}}}}' % (b"a" * 64)

    def test_resolves_url_and_sha_from_api(self):
        url, sha = fv.resolve_paper_from_api("26.3", get=lambda u: self.GOOD)
        self.assertTrue(url.startswith("https://fill-data.papermc.io/"))
        self.assertEqual(sha, "a" * 64)

    def test_rejects_disallowed_host(self):
        bad = self.GOOD.replace(b"fill-data.papermc.io", b"evil.example")
        with self.assertRaises(fv.VersionsError):
            fv.resolve_paper_from_api("26.3", get=lambda u: bad)

    def test_rejects_unexpected_shape(self):
        with self.assertRaises(fv.VersionsError):
            fv.resolve_paper_from_api("26.3", get=lambda u: b"{}")

    def test_plugin_on_disallowed_host_rejected(self):
        data = {"paper": {"version": "26.3", "url": "https://fill.papermc.io/x.jar", "sha256": "a" * 64},
                "plugins": [{"name": "A.jar", "url": "https://evil.example/A.jar", "sha256": "a" * 64}]}
        with self.assertRaises(fv.VersionsError):
            fv.validate(data, "26.3")


class DownloadUserAgentTests(unittest.TestCase):
    def test_request_carries_descriptive_user_agent(self):
        seen = {}

        class Resp:
            def read(self):
                return b"x"

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def fake_urlopen(req, timeout=None):
            seen["ua"] = req.get_header("User-agent")
            return Resp()

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            fv.download("https://fill-data.papermc.io/v1/objects/x/paper.jar")
        self.assertEqual(seen["ua"], fv.USER_AGENT)
        self.assertNotIn("Python-urllib", seen["ua"])
