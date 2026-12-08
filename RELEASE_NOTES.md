# Recoverable provider delivery

Receipt writes verify their exact blob at the immutable commit GitHub acknowledges, while preserving server-side compare-and-swap. Missing, conflicting, or uncertain acknowledgements still stop further effects; no receipt reset or upload retry is introduced. This corrects a reproduced stale-branch read-back failure path.

Provider configuration supports explicit `secretNames` bindings, including a catalog role bound to an existing organization `CURSEFORGE_API_KEY`. This restores a caller credential binding lost during the workflow extraction. Generated wrappers use the selected name without automatic aliases or token fallbacks. Missing credentials are detected for all selected providers before upload entry, with safe role/name diagnostics. Provider delivery remains optional per platform.

Source archives use UTC ZIP timestamps in local staging and tooling packaging. This preserves the hosted convention and leaves all previously published files untouched. Package version reporting is checked against `VERSION`.

Upgrade the exact tooling pin and regenerate wrappers together. [Credential configuration](docs/reference.md#run-commands), [adoption](docs/adoption.md), and [verification](docs/verification.md) describe the contracts, tested scope, and remaining live gates. Existing release/provider intents, namespaces, accepted IDs, partial effects, and uncertain receipts remain authoritative.
