# Security reporting

Report vulnerabilities privately through [GitHub security advisories](https://github.com/inherent-design/mc-mod-workflows/security/advisories/new). If private reporting is unavailable, contact the organization maintainers privately before disclosing details. Do not post tokens, player data, or uncertain publication receipts in a public issue.

Include the workflow/tooling revision, caller source revision, affected input or permission boundary, reproduction, and observed effects. Sanitize examples without changing the behavior being reported.

The current bootstrap checks make no provider writes and need no provider credentials. Future publishing code must separate untrusted build inputs from credentialed jobs, retain uncertain effects, validate artifact identity, and reconcile before retrying a creation. [Design](docs/design.md#trust-and-recovery) owns these requirements; their presence in documentation does not mean the publisher has been implemented.
