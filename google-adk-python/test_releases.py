"""Offline tests for the Google ADK release task."""

import hashlib
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch
from zipfile import ZipFile

import check_releases as adk


def wheel(dependency="pymongo<5,>=4.9", source="raise RuntimeError()\n"):
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as archive:
        archive.writestr(
            "google_adk-2.10.0.dist-info/METADATA",
            "Name: google-adk\nVersion: 2.10.0\nProvides-Extra: mongodb\n"
            f'Requires-Dist: {dependency}; extra == "mongodb"\n',
        )
        if source is not None:
            archive.writestr(adk.MODULE + "__init__.py", "")
            archive.writestr(adk.MODULE + "_client.py", source)
        archive.writestr("google/adk/unrelated.py", "invalid syntax!")
    data = buffer.getvalue()
    return data, hashlib.sha256(data).hexdigest()


class TestReleases(unittest.TestCase):
    def setUp(self):
        self.index = {
            "2.9.2": [{"yanked": False}],
            "2.10.1": [{"yanked": False}],
            "2.10.0": [{"yanked": False}],
            "2.11.0": [{"yanked": True}],
        }

    def test_select_all_and_individual_releases(self):
        self.assertEqual(list(dict(adk.releases(self.index))), ["2.10.0", "2.10.1"])
        self.assertEqual(list(dict(adk.releases(self.index, "2.10.1"))), ["2.10.1"])
        self.assertEqual(list(adk.releases(self.index, "2.11.0")), [])

    def test_only_lint_mongodb_without_importing_it(self):
        adk.check_wheel(*wheel(), "2.10.0")

    def test_invalid_mongodb_source(self):
        with self.assertRaisesRegex(ValueError, "F821"):
            adk.check_wheel(*wheel(source="print(undefined_name)"), "2.10.0")

    def test_digest_mismatch(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            adk.check_wheel(b"damaged", wheel()[1], "2.10.0")

    def test_missing_module(self):
        with self.assertRaisesRegex(ValueError, "missing MongoDB"):
            adk.check_wheel(*wheel(source=None), "2.10.0")

    def test_dependency_drift(self):
        with self.assertRaisesRegex(ValueError, "expected pymongo"):
            adk.check_wheel(*wheel("pymongo>=4.9"), "2.10.0")

    def test_missing_wheel(self):
        with self.assertRaisesRegex(ValueError, "no published wheel"):
            adk.check_release("2.10.0", [{"packagetype": "sdist"}])

    @patch("check_releases.subprocess.run")
    def test_missing_resolved_dependency(self, resolve):
        resolve.return_value.stdout = "google-adk==2.10.0\n"
        with self.assertRaisesRegex(ValueError, "did not select pymongo"):
            adk.check_dependencies("2.10.0")

    @patch("sys.argv", ["check_releases.py"])
    @patch("check_releases.check_release", side_effect=[ValueError("failed"), None])
    def test_continue_after_failure(self, check):
        index = io.BytesIO(json.dumps({"releases": self.index}).encode())
        with patch("check_releases.urlopen", return_value=index):
            with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
                self.assertEqual(adk.main(), 1)
        self.assertEqual(
            [call.args[0] for call in check.call_args_list], ["2.10.0", "2.10.1"]
        )
