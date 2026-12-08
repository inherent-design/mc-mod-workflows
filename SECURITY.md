# Security reporting

Report vulnerabilities privately through [GitHub security advisories](https://github.com/inherent-design/mc-mod-workflows/security/advisories/new). If private reporting is unavailable, contact the organization maintainers privately. Do not post tokens, player data, or uncertain publication receipts in public issues.

Include the tooling and caller revisions, affected permission/input boundary, reproduction, and observed effects. Sanitize examples without changing the behavior under review.

Publishing jobs can create releases and provider files; repository self-checks and ordinary mod builds do not need provider credentials. Keep untrusted build inputs separate from credentialed effects, validate selected files and identities, and retain durable receipts. If a write may have entered, reconcile its state before retrying. [Trust and recovery](docs/design.md#trust-and-recovery) defines these boundaries; [verification](docs/verification.md) states what has been exercised.
