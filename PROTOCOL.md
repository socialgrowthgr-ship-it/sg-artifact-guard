# Protocol v1

This document describes the local consistency format implemented by v0.1.0. It is not a signature, credential, or publication authorization format.

## Manifest

The top-level object contains exactly:

| Field | Meaning |
| --- | --- |
| `schema` | `sg-artifact-guard/manifest/v1` |
| `package_id` | Caller-defined non-empty package label |
| `revision` | Caller-defined non-empty revision label |
| `metadata_path` | Relative path to the selected metadata JSON file |
| `context` | Non-empty object copied from that metadata file |
| `files` | Non-empty array of file entries sorted by path |

Each file entry contains exactly `path`, `size`, and `sha256`. Size is a non-negative integer byte count. SHA-256 is lowercase hexadecimal with 64 characters. Paths are relative, slash-separated, unique under case folding, and may not contain dot segments, empty segments, backslashes, colons, control characters, or components ending in a dot or space. Artifact files must be regular files; symlink artifacts and symlink directory components are rejected.

The metadata file is always a selected artifact. Its parsed object must equal `context`. Additional fields inside that object are allowed and bound by the manifest. The program does not interpret business semantics such as which destination is permitted or whether the scheduled time is appropriate.

## Digest

The implementation recursively accepts only JSON values supported by the README. Canonical encoding is the Python standard-library expression:

```python
json.dumps(document, sort_keys=True, ensure_ascii=True,
           allow_nan=False, separators=(",", ":")).encode("ascii")
```

The digest is SHA-256 over those bytes, with no trailing newline. Key sorting follows Python string ordering. Unicode normalization is not performed. File arrays must already be sorted. This encoding is a versioned project convention; it is not RFC 8785/JCS. Cross-language implementations need compatibility fixtures before claiming interoperability.

The stored manifest may use different indentation or key order. The metadata artifact's bytes are hashed as-is, so changing its formatting still invalidates the package.

## Receipt

The top-level object contains exactly:

| Field | Meaning |
| --- | --- |
| `schema` | `sg-artifact-guard/receipt/v1` |
| `manifest_sha256` | Exact manifest digest |
| `reviewer` | Non-empty descriptive label, not an authenticated identity |
| `decision` | `approve` or `reject`; verification only accepts `approve` |
| `recorded_at` | UTC timestamp, `YYYY-MM-DDTHH:MM:SSZ` |
| `expires_at` | UTC timestamp, strictly later than `recorded_at` |

Verification requires `recorded_at <= now < expires_at`, exact manifest binding, an approval decision, and consistent artifacts/context. Future-dated receipts fail. Revocation is outside this format: the surrounding workflow must determine whether the receipt is still authorized and current.

## Integration contract

1. A trusted workflow exports a stable, explicitly selected package and complete context.
2. A reviewer examines those exact materials through the workflow's authenticated review process.
3. An authorized caller records that decision against the manifest and protects the record from unauthorized replacement.
4. The delivery adapter checks identity, current authorization and revocation, verifies this package, and acts only on the exact selected files and context.

Changes between verification and delivery are possible if another process can mutate the files. Use an immutable snapshot or equivalent protected storage. A receipt is not a substitute for these controls.

Unknown top-level fields, unknown schema versions, duplicate JSON keys, unsupported numeric values, and malformed timestamps are rejected. Future format changes require explicit migration and new regression tests.
