# SG Artifact Guard

**Check that the files and delivery context still match a recorded review decision.**

An agency reviews a creative, its caption, and its intended account. A later edit can leave the old approval attached to a different delivery. SG Artifact Guard provides a small, local consistency check for that handoff.

It creates a SHA-256 manifest of explicitly selected files, including a JSON file describing the delivery context. A review receipt records a decision against the exact manifest digest. Verification fails when a selected file, caption, destination, manifest revision, or receipt binding changes, or when the receipt has expired.

**Status:** v0.1.1, early development. Standalone CLI; no production Studio integration or external adoption is claimed. Built and maintained by [Social Growth](https://socialgrowth.gr).

## Who it can help

Agencies and content teams can evaluate this check where reviewed materials pass to an operator or delivery tool. Developers building approval workflows can inspect and use its local CLI, explicit file selection, and JSON results. Integration and operational benefits still need a real pilot.

This is Social Growth's own development project, shared as open source under MIT. Start with the demo below and the [practical use cases in English and Greek](USE_CASES.md), including optional implementation support. Development evidence for the [v0.1.1 prerelease](https://github.com/socialgrowthgr-ship-it/sg-artifact-guard/releases/tag/v0.1.1): a 26-test suite and a [successful CI run across four jobs](https://github.com/socialgrowthgr-ship-it/sg-artifact-guard/actions/runs/47776642025).

## What it does

- Freezes a manifest of selected artifacts and their metadata file.
- Checks file contents and sizes, with streaming reads for large assets.
- Records an explicit `approve` or `reject` decision and UTC expiry.
- Verifies consistency, approval decision, manifest binding, and expiry.
- Rejects path traversal, symlink artifacts, duplicate JSON keys, ambiguous input paths, and unsupported schemas.
- Produces JSON output and useful process exit codes for scripts.

**A receipt is an unsigned local record.** It does not authenticate the reviewer, prove human review, grant publishing rights, or authorize an action. Anyone who can replace the package and receipt can create a matching set. Use a trusted approval system for identity, authorization, revocation, and storage. See [SECURITY.md](SECURITY.md).

## Requirements and installation

Python 3.10 or later. No runtime dependencies. No network calls, accounts, API keys, or telemetry.

Run directly from a checkout:

```sh
python sg_artifact_guard.py --help
python demo.py
python -m unittest -v
```

Or install the checkout into your Python environment:

```sh
python -m pip install .
sg-artifact-guard --help
```

The build uses setuptools. There is no PyPI release at this stage.

## A complete handoff

Create a package directory containing `creative.txt` and `metadata.json`. The files below are synthetic examples:

```text
Synthetic creative version A
```

```json
{
  "action": "publish",
  "channel": "demo-channel",
  "destination": "demo-account",
  "caption": "Synthetic example; no client data.",
  "scheduled_at": "2030-01-02T10:00:00Z"
}
```

1. Freeze the exact files and context that will be reviewed:

```sh
python sg_artifact_guard.py freeze --root package --metadata metadata.json --package campaign-demo --revision 1 --out manifest.json creative.txt
```

The metadata path is relative to `--root` and is automatically included in the file hashes. Other file paths are also relative to that root. Outputs are relative to the current working directory.

2. Inspect the selected files, metadata, and manifest in your review process. Then record the actual decision, using a reviewer label and an appropriate future expiry:

```sh
python sg_artifact_guard.py record --root package --manifest manifest.json --reviewer demo-reviewer --decision approve --expires-at 2030-01-02T12:00:00Z --out receipt.json
```

These dates and the reviewer label are illustrative. `record` does not display the assets, contact a reviewer, or obtain approval on their behalf. The caller must only record a decision they are authorized to record.

3. Before handoff, check the exact package against the receipt:

```sh
python sg_artifact_guard.py verify --root package --manifest manifest.json --receipt receipt.json
```

A valid result returns JSON with `status: "valid"` and exit code `0`. Changing `creative.txt` or `metadata.json` makes verification return an error and exit code `1`. Rebuilding a manifest after an edit requires a new review receipt; the old receipt will not match.

To check file consistency without asserting approval:

```sh
python sg_artifact_guard.py check --root package --manifest manifest.json
```

`check` returns `status: "consistent"`. CLI usage errors return `2` with plain-text usage diagnostics on stderr. Failed checks, invalid documents, and file-access errors return `1` with JSON diagnostics on stderr. Successful results are JSON on stdout.

## Operating boundaries

- Only listed files are checked. Unlisted files are ignored. A downstream publisher must use the exact selected package and rerun verification immediately before acting.
- Include every decision-relevant field in `metadata.json`. Fields such as account, action, channel, caption, and schedule are examples, not enforced business rules. Missing context cannot be detected automatically.
- Paths must be relative POSIX-style paths. Symlinks and duplicate or case-colliding paths are rejected. Work on a stable, trusted copy; this is not a sandbox for hostile filesystems.
- The metadata file is byte-bound: even a formatting-only edit changes its file hash. Manifest formatting and JSON key order do not change the manifest digest.
- JSON documents are limited to 1 MiB and 32 nesting levels. Metadata supports strings, booleans, null, arrays, objects, and integers within ±(2^53−1); represent decimals as strings. Up to 1,024 selected files including metadata are supported.
- Output files are created exclusively and never overwrite existing files. Use new names for new revisions. Revision labels are caller-managed, not a version database.
- Verification uses the machine's UTC clock. An incorrect clock can produce incorrect expiry decisions.

## Development and evidence

```sh
python -m unittest -v
python demo.py
```

The test suite exercises both the Python API and actual CLI processes, including asset and destination changes, stale receipts, expiry boundaries, malformed JSON, path traversal, and symlinks. `demo.py` uses a temporary synthetic package, demonstrates a valid handoff and two rejected edits, then removes its temporary files. It does not publish anything.

Local validation of v0.1.1: 26 tests passed on Python 3.12.16 / Linux on 2026-12-07. This includes two regression tests added after a separate technical review reproduced defects in root-path error handling and four-digit timestamp formatting. This is development evidence, not a production audit or proof of customer use. See the [CI runs](https://github.com/socialgrowthgr-ship-it/sg-artifact-guard/actions) for results tied to specific commits and platforms.

Read [PROTOCOL.md](PROTOCOL.md), [CONTRIBUTING.md](CONTRIBUTING.md), and [ROADMAP.md](ROADMAP.md) before extending the project.

## Ελληνικά

Το εργαλείο ελέγχει ότι το επιλεγμένο αρχείο, το κείμενο και τα στοιχεία προορισμού παραμένουν ίδια με εκείνα της καταγεγραμμένης απόφασης. Αλλαγή μετά την έγκριση απαιτεί νέο manifest και νέα καταγραφή. Η ταυτότητα του εγκρίνοντος, η άδεια χρήσης και η πραγματική δημοσίευση ανήκουν στο σύστημα διαχείρισης της εργασίας.

## License

[MIT](LICENSE), including the associated documentation. Commercial use is permitted under MIT; paid implementation and support are optional. Read [licensing and official support / άδειες και επίσημη υποστήριξη](LICENSING.md) for the distinction between the open tool, custom work and official Social Growth support.

Contributions are welcome; report reproducible problems using synthetic examples.
