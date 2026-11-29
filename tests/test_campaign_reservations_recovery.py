"""Regression: a merged editorial branch is not an output reservation."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import campaign_reservations as reservations


class MergedPreparationBranchTests(unittest.TestCase):
    CID = "2026-11-29-mcp-a2a-zwei-verbindungen-01"
    REF = reservations.REF_PREFIX + CID

    def fake_git(self, root, *args):
        if args[0] == "for-each-ref":
            return (self.REF + "\n").encode()
        if args[0] == "show":
            selector = args[1]
            if selector.endswith(":campaign-manifests/" + self.CID + ".json"):
                raise subprocess.CalledProcessError(128, args)
            if selector.endswith(":orchestration/briefs/" + self.CID + ".json"):
                return b"same-brief"
            if selector.endswith(":visual-reviews/" + self.CID + ".json"):
                return b"same-review" if selector.startswith(self.REF) else (
                    b"stale-main-review" if getattr(self, "changed_review", False)
                    else b"same-review"
                )
            raise AssertionError(selector)
        if args[0] == "ls-tree":
            return b"artwork-receipts/" + self.CID.encode() + b".json" if (
                getattr(self, "partial_output", False)
            ) else b""
        raise AssertionError(args)

    def test_only_identical_merged_input_without_outputs_is_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(reservations, "git_bytes", side_effect=self.fake_git):
                with patch.object(reservations.subprocess, "run",
                                  return_value=SimpleNamespace(returncode=0)):
                    self.assertEqual(reservations.import_manifests(Path(folder)), [])
                    self.assertEqual(list(Path(folder).iterdir()), [])

    def test_unmerged_branch_still_blocks(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(reservations, "git_bytes", side_effect=self.fake_git):
                with patch.object(reservations.subprocess, "run",
                                  return_value=SimpleNamespace(returncode=1)):
                    with self.assertRaisesRegex(ValueError, "without campaign manifest"):
                        reservations.import_manifests(Path(folder))

    def test_review_drift_still_blocks(self):
        self.changed_review = True
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(reservations, "git_bytes", side_effect=self.fake_git):
                with patch.object(reservations.subprocess, "run",
                                  return_value=SimpleNamespace(returncode=0)):
                    with self.assertRaisesRegex(ValueError, "without campaign manifest"):
                        reservations.import_manifests(Path(folder))

    def test_partial_real_output_still_blocks(self):
        self.partial_output = True
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(reservations, "git_bytes", side_effect=self.fake_git):
                with patch.object(reservations.subprocess, "run",
                                  return_value=SimpleNamespace(returncode=0)):
                    with self.assertRaisesRegex(ValueError, "without campaign manifest"):
                        reservations.import_manifests(Path(folder))


if __name__ == "__main__":
    unittest.main()
