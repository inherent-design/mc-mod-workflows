# Security reporting

Report vulnerabilities through [GitHub's private advisory form](https://github.com/inherent-design/mc-mod-workflows/security/advisories/new). If private reporting is unavailable, contact the organization maintainers privately. Keep tokens, player data, and uncertain publication receipts out of public issues.

Include the exact tooling and caller revisions, affected input or permission boundary, reproduction, and observed effects. Distinguish confirmed writes from unknown outcomes. Sanitize the evidence while preserving the behavior needed to investigate it.

Release and provider jobs can write remotely; self-checks, ordinary mod builds, and inventory maintenance need no provider credentials. Keep untrusted build inputs separate from those effects, validate selected files and identities, and retain durable receipts. An uncertain write needs reconciliation before another attempt.

[Trust and recovery](docs/design.md#trust-and-recovery) defines the supported boundaries. [Verification](docs/verification.md) records exercised behavior and remaining limits. A successful inventory command, scan, or model check establishes only its own result; none certifies the whole mod runtime or provider service.
