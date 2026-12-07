# Contributing

Useful contributions solve a reproducible problem or make the documented workflow easier to use. Small, coherent changes are welcome.

1. Check existing issues and describe the problem with a synthetic example.
2. For a format change or new integration, discuss the contract and trust boundaries before implementation.
3. Add a regression test that fails for the reported behavior and passes with the fix.
4. Run `python -m unittest -v` and `python demo.py` from a checkout.
5. Open a pull request explaining the problem, resulting behavior, checks performed, and any compatibility change.

Runtime dependencies are intentionally empty. A new dependency needs a clear benefit and maintenance justification. Keep Python 3.10 compatibility unless a version-policy change is agreed.

Do not include real client data, credentials, private records, or third-party assets without redistribution permission. Do not submit generated activity, duplicated issues, inflated metrics, or unnecessary commits to create the appearance of adoption. AI-assisted contributions are welcome when the contributor understands and verifies the result.

Submit only material you have the right to contribute under the repository's MIT license. When adding or adapting third-party material, identify its source, version or revision, applicable license, and required notices in the pull request; preserve those notices in the relevant files. Explain the provenance of any new dependency or bundled asset. Contributors retain their copyright; this process does not require copyright assignment.

Document identity, authorization, expiry, revocation, and failure handling when adding an adapter. No adapter may equate a matching hash with permission to publish.

By contributing code, you agree to license your contribution under the repository's MIT license. Keep discussions respectful and specific.
