# Changelog

## Unreleased

- Declare the existing MIT license through an SPDX expression and explicit license-file metadata, using setuptools 77.0.3 or later.
- Add project homepage and licensing-document links to package metadata.
- Clarify contribution authority, third-party provenance, and preservation of required notices without copyright assignment.

## 0.1.1 — 2026-12-07

- Return a JSON runtime error when resolving the package root encounters a symlink loop on Python versions that raise `RuntimeError`.
- Preserve four-digit UTC years when the Python API records decisions for dates before the year 1000, so generated receipts remain valid under the documented timestamp format.
- Add two regression tests that reproduce the original failures and verify the corrections; retain all 24 existing tests.
- Clarify that argparse usage errors are plain-text diagnostics with exit code 2, while runtime/check errors use JSON with exit code 1.

This remains a standalone preview. The changes do not add authentication, publishing authorization, production integration, or external adoption evidence.

## 0.1.0 — 2026-12-07

Initial standalone implementation:

- Added `freeze`, `check`, `record`, and `verify` commands.
- Bound selected artifacts and delivery metadata to an exact manifest digest.
- Added explicit decisions, UTC expiry, and rejection of stale or mismatched receipts.
- Added strict document/path validation, 24 behavioral tests, and a synthetic CLI demo.
- Documented protocol, security limits, contribution process, and the next internal pilot.

No production integration or external adoption is claimed.
