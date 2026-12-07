# Roadmap

## Implemented in v0.1.0

- Explicit file selection and SHA-256 manifests, including delivery metadata.
- Decision receipts bound to a manifest, with UTC expiry.
- Consistency checks, CLI errors, synthetic demo, and regression tests.
- MIT license and documented format/trust boundaries.

This describes implementation status. It does not claim production integration, independent security review, users, downloads, dependents, or external contributors.

## Next: controlled workflow pilot

Run a real internal handoff through an authenticated review workflow. Keep its artifacts and receipt private. Record the version, scenario, expected result, observed result, and operator feedback. Confirm that edits to selected files and destination block handoff. Measure outcomes only when a reliable baseline and observation period exist.

Completion requires an actual reviewed handoff and documented operator feedback; passing the synthetic demo alone does not close this item.

## Next: integration contract and adapter

Design an adapter that maps a workflow's immutable work revision, asset selection, text, account, channel, action, and schedule into metadata. Specify who may record a decision, how revocation is checked, and how the exact verified package is delivered. Keep the core offline. Choose implementation only after the pilot identifies a real integration need.

## Next: interoperability and platform coverage

Collect reproducible Windows/macOS results and define cross-language golden fixtures if another implementation is needed. Report actual CI results and known limitations. Do not infer platform support from source inspection alone.

## Evidence policy

Release notes describe verified changes. Adoption reports distinguish internal trials, external users, downloads, package dependents, and contributions. No adoption figures are available at initial release. Any future program application must use dated, independently checkable evidence and the applicant's actual qualifications.
