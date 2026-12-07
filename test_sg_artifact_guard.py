"""Behavioral regression tests using only synthetic data and the standard library."""

import copy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import sg_artifact_guard as guard


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / "creative.txt").write_text("Synthetic creative version A\n", encoding="utf-8")
        self.metadata = {"action": "publish", "channel": "demo-channel", "destination": "demo-account",
                         "caption": "Synthetic example, no client data.", "scheduled_at": "2026-01-01T10:00:00Z"}
        self.save_metadata()
        self.now = datetime(2026, 1, 1, 9, tzinfo=timezone.utc)
        self.manifest = self.freeze()
        self.receipt = guard.record_decision(self.root, self.manifest, "synthetic-reviewer", "approve",
                                             "2026-01-02T09:00:00Z", now=self.now)

    def save_metadata(self):
        (self.root / "metadata.json").write_text(json.dumps(self.metadata), encoding="utf-8")

    def freeze(self, paths=None):
        return guard.freeze(self.root, paths or ["creative.txt"], "metadata.json", "demo", "1")

    def verify(self, manifest=None, receipt=None, now=None):
        return guard.verify(self.root, manifest if manifest is not None else self.manifest,
                            receipt if receipt is not None else self.receipt,
                            now=now if now is not None else self.now)

    def test_valid_package_includes_metadata(self):
        result = self.verify()
        self.assertEqual(result["status"], "valid")
        self.assertEqual(result["files"], 2)
        self.assertEqual([entry["path"] for entry in self.manifest["files"]],
                         ["creative.txt", "metadata.json"])

    def test_same_size_asset_edit_invalidates_receipt(self):
        (self.root / "creative.txt").write_text("Synthetic creative version B\n", encoding="utf-8")
        with self.assertRaisesRegex(guard.GuardError, "artifact differs"):
            self.verify()

    def test_caption_and_destination_edits_are_detected(self):
        for field in ("caption", "destination", "channel", "action", "scheduled_at"):
            with self.subTest(field=field):
                original = self.metadata[field]
                self.metadata[field] = "different value"
                self.save_metadata()
                with self.assertRaisesRegex(guard.GuardError, "artifact differs"):
                    self.verify()
                self.metadata[field] = original
                self.save_metadata()

    def test_new_package_cannot_reuse_old_receipt(self):
        (self.root / "creative.txt").write_text("Completely new creative", encoding="utf-8")
        updated = self.freeze()
        with self.assertRaisesRegex(guard.GuardError, "different manifest"):
            self.verify(manifest=updated)

    def test_revision_and_package_identity_are_bound(self):
        for field in ("revision", "package_id"):
            with self.subTest(field=field):
                updated = copy.deepcopy(self.manifest)
                updated[field] = "another"
                with self.assertRaisesRegex(guard.GuardError, "different manifest"):
                    self.verify(manifest=updated)

    def test_context_cannot_disagree_with_metadata_file(self):
        updated = copy.deepcopy(self.manifest)
        updated["context"]["destination"] = "different"
        with self.assertRaisesRegex(guard.GuardError, "does not match"):
            guard.check_package(self.root, updated)

    def test_manifest_json_formatting_does_not_change_digest(self):
        pretty = json.loads(json.dumps(self.manifest, indent=4, sort_keys=False))
        reversed_keys = dict(reversed(list(pretty.items())))
        self.assertEqual(guard.manifest_digest(self.manifest), guard.manifest_digest(reversed_keys))

    def test_expiry_boundary_is_exclusive(self):
        before = datetime(2026, 1, 2, 8, 59, 59, tzinfo=timezone.utc)
        self.assertEqual(self.verify(now=before)["status"], "valid")
        with self.assertRaisesRegex(guard.GuardError, "expired"):
            self.verify(now=before + timedelta(seconds=1))

    def test_future_and_rejected_receipts_fail(self):
        with self.assertRaisesRegex(guard.GuardError, "future"):
            self.verify(now=self.now - timedelta(seconds=1))
        receipt = dict(self.receipt, decision="reject")
        with self.assertRaisesRegex(guard.GuardError, "does not record approval"):
            self.verify(receipt=receipt)

    def test_non_utc_expiry_and_reversed_interval_fail(self):
        for value in ("tomorrow", "2026-01-03T09:00:00+02:00", "2026-02-31T09:00:00Z",
                      "2026-01-01T09:00:00Z"):
            with self.subTest(value=value), self.assertRaises(guard.GuardError):
                guard.record_decision(self.root, self.manifest, "demo", "approve", value, now=self.now)
        with self.assertRaises(guard.GuardError):
            self.verify(receipt=dict(self.receipt, expires_at="2025-01-01T09:00:00Z"))

    def test_recorded_timestamp_preserves_four_digit_year(self):
        for year in (1, 999, 1000):
            with self.subTest(year=year):
                current = datetime(year, 1, 1, 9, tzinfo=timezone.utc)
                receipt = guard.record_decision(
                    self.root, self.manifest, "synthetic-reviewer", "approve",
                    f"{year:04d}-01-02T09:00:00Z", now=current)
                self.assertEqual(receipt["recorded_at"], f"{year:04d}-01-01T09:00:00Z")
                self.assertEqual(self.verify(receipt=receipt, now=current)["status"], "valid")

    def test_missing_asset_fails(self):
        (self.root / "creative.txt").unlink()
        with self.assertRaises(FileNotFoundError):
            self.verify()

    def test_traversal_absolute_and_ambiguous_paths_fail(self):
        for value in ("../secret", "/secret", "a/../secret", "a//b", "./creative.txt", "C:/secret",
                      "a\\secret", "trailing.", "trailing ", "a\nfile"):
            with self.subTest(value=value), self.assertRaises(guard.GuardError):
                self.freeze([value])

    def test_duplicate_and_case_colliding_paths_fail(self):
        for paths in (["creative.txt", "creative.txt"], ["creative.txt", "CREATIVE.TXT"]):
            with self.subTest(paths=paths), self.assertRaisesRegex(guard.GuardError, "duplicate"):
                self.freeze(paths)

    def test_metadata_alias_collision_fails(self):
        (self.root / "METADATA.JSON").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(guard.GuardError, "case-colliding"):
            self.freeze(["METADATA.JSON"])

    def test_symlink_file_and_parent_are_rejected(self):
        try:
            (self.root / "alias.txt").symlink_to(self.root / "creative.txt")
            (self.root / "alias-directory").symlink_to(self.root, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("symlink creation unavailable on this platform")
        for path in ("alias.txt", "alias-directory/creative.txt"):
            with self.subTest(path=path), self.assertRaisesRegex(guard.GuardError, "symlinks"):
                self.freeze([path])

    def test_unknown_fields_and_schema_fail_closed(self):
        for document in (dict(self.manifest, extra=True), dict(self.manifest, schema="future")):
            with self.subTest(document=document), self.assertRaises(guard.GuardError):
                guard.check_package(self.root, document)
        for receipt in (dict(self.receipt, extra=True), dict(self.receipt, schema="future")):
            with self.subTest(receipt=receipt), self.assertRaises(guard.GuardError):
                self.verify(receipt=receipt)

    def test_invalid_file_entry_types_and_order_fail(self):
        for size in (True, -1, 3.5, "30"):
            updated = copy.deepcopy(self.manifest)
            updated["files"][0]["size"] = size
            with self.subTest(size=size), self.assertRaises(guard.GuardError):
                guard.validate_manifest(updated)
        updated = copy.deepcopy(self.manifest)
        updated["files"].reverse()
        with self.assertRaisesRegex(guard.GuardError, "sorted"):
            guard.validate_manifest(updated)

    def test_metadata_must_be_present(self):
        updated = copy.deepcopy(self.manifest)
        updated["files"] = updated["files"][:1]
        with self.assertRaisesRegex(guard.GuardError, "included"):
            guard.validate_manifest(updated)

    def test_json_duplicate_keys_invalid_numbers_and_encoding_fail(self):
        samples = [b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":0.5}', b'{"a":9007199254740992}',
                   b'[]', b'\xff', b'{"a":"\\ud800"}', b'{"a":' + b'9' * 5000 + b'}']
        for raw in samples:
            path = self.root / "bad.json"
            path.write_bytes(raw)
            with self.subTest(raw=raw), self.assertRaises(guard.GuardError):
                guard.read_json(path)

    def test_json_size_and_depth_are_bounded(self):
        path = self.root / "large.json"
        path.write_bytes(b" " * (guard.MAX_JSON_BYTES + 1))
        with self.assertRaisesRegex(guard.GuardError, "1 MiB"):
            guard.read_json(path)
        value = {"a": "leaf"}
        for _ in range(34):
            value = {"a": value}
        path.write_text(json.dumps(value), encoding="utf-8")
        with self.assertRaisesRegex(guard.GuardError, "nesting"):
            guard.read_json(path)

    def test_output_is_exclusive_and_does_not_overwrite_assets(self):
        existing = self.root / "creative.txt"
        before = existing.read_bytes()
        with self.assertRaises(FileExistsError):
            guard.write_new_json(existing, self.manifest)
        self.assertEqual(existing.read_bytes(), before)

    def test_unicode_context_and_empty_asset_are_supported(self):
        self.metadata["caption"] = "Δοκιμή — synthetic 🌱"
        self.save_metadata()
        (self.root / "creative.txt").write_bytes(b"")
        manifest = self.freeze()
        self.assertEqual(manifest["files"][0]["size"], 0)
        self.assertEqual(guard.check_package(self.root, manifest), guard.manifest_digest(manifest))

    def test_unlisted_files_are_outside_selected_package(self):
        (self.root / "unselected.txt").write_text("not selected", encoding="utf-8")
        self.assertEqual(self.verify()["status"], "valid")

    def test_cli_symlink_loop_root_has_json_error(self):
        loop = self.root / "loop"
        try:
            loop.symlink_to("loop", target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("symlink creation unavailable on this platform")
        output = self.root / "unused-manifest.json"
        result = subprocess.run(
            [sys.executable, str(Path(guard.__file__).resolve()), "freeze",
             "--root", str(loop / "package"), "--metadata", "metadata.json",
             "--package", "synthetic", "--revision", "1", "--out", str(output),
             "creative.txt"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stderr)["status"], "error")
        self.assertEqual(result.stdout, "")
        self.assertFalse(output.exists())

    def test_cli_round_trip_and_changed_asset_exit_code(self):
        script = str(Path(guard.__file__).resolve())
        manifest_path = self.root / "manifest.json"
        receipt_path = self.root / "receipt.json"
        def run(*args):
            return subprocess.run([sys.executable, script, *map(str, args)], capture_output=True, text=True)
        created = run("freeze", "--root", self.root, "--metadata", "metadata.json", "--package", "demo",
                      "--revision", "1", "--out", manifest_path, "creative.txt")
        self.assertEqual(created.returncode, 0, created.stderr)
        expires = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        recorded = run("record", "--root", self.root, "--manifest", manifest_path, "--reviewer", "synthetic",
                       "--decision", "approve", "--expires-at", expires, "--out", receipt_path)
        self.assertEqual(recorded.returncode, 0, recorded.stderr)
        checked = run("check", "--root", self.root, "--manifest", manifest_path)
        self.assertEqual(checked.returncode, 0, checked.stderr)
        verified = run("verify", "--root", self.root, "--manifest", manifest_path, "--receipt", receipt_path)
        self.assertEqual(json.loads(verified.stdout)["status"], "valid")
        self.assertEqual(verified.returncode, 0)
        (self.root / "creative.txt").write_text("edited", encoding="utf-8")
        changed = run("verify", "--root", self.root, "--manifest", manifest_path, "--receipt", receipt_path)
        self.assertEqual(changed.returncode, 1)
        self.assertEqual(json.loads(changed.stderr)["status"], "error")
        self.assertEqual(changed.stdout, "")


if __name__ == "__main__":
    unittest.main()
