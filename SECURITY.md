# Security and trust boundaries

SG Artifact Guard checks local consistency. It does not provide authentication, digital signatures, access control, legal consent, malware scanning, or a publishing service.

## Supported scope

The initial 0.1.x line receives fixes through this repository. There is no paid support contract, response-time commitment, external audit, or production-security certification.

## Threat model

The intended case is accidental drift in a trusted working directory: a replaced asset, changed caption, wrong account, stale manifest, or expired review receipt. The program rejects common malformed-document and path-traversal inputs. These checks do not make a hostile or concurrently modified filesystem safe.

An attacker who can edit a manifest and receipt can recompute their hashes, change the reviewer label, or extend expiry. No secret or signature prevents this. A surrounding system must authenticate reviewers, enforce permissions and revocation, protect stored approvals, and use immutable artifact storage where necessary.

The tool reads selected files and writes JSON only to explicit output paths. It makes no network requests and executes no package contents. Unlisted files are ignored. Do not treat successful verification as approval of an entire directory.

## Private data

Manifests reveal selected filenames and delivery metadata; receipts reveal reviewer labels and timestamps. Keep real packages and receipts in the access-controlled system for the work. Public issue reports, examples, and test fixtures must contain synthetic data. Never attach credentials, private client files, patient information, or financial records.

## Reporting a problem

Use a minimal synthetic reproduction. If the repository's private vulnerability-reporting control is available, prefer it for sensitive findings. Otherwise, open an issue requesting a private reporting channel without including exploit details, credentials, or affected private files. Do not assume a private channel exists until a maintainer confirms it.
