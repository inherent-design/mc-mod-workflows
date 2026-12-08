# Verification

## Current coverage

The released [tooling 0.1.2](https://github.com/inherent-design/mc-mod-workflows/releases/tag/v0.1.2) is source `fd01c65d77d4f6434dd0138da7096cbd43762198`. Its [self checks](https://github.com/inherent-design/mc-mod-workflows/actions/runs/47980893330) passed 96 tests on Linux, Windows, and Intel macOS, plus documentation and workflow checks. [Release promotion](https://github.com/inherent-design/mc-mod-workflows/actions/runs/47981351493) reused the checked source archive. All four public assets, both checksum files, manifest bindings, and ZIP CRC were verified anonymously. A second release attempt preserved the same release ID, four asset IDs, and hashes.

The suite covers configuration and target shapes, actual child-process failures and retained diagnostics, ZIP/POM packaging, exact check selection, digest/run-attempt changes, full-pin wrappers, local follow-ups, secret-report boundaries, and simulated GitHub/provider recovery. Remote write faults are simulated; these tests do not upload provider files.

## Consumer contract upgrade

The development suite passes 118 tests, including exact advisory identity/expiry, required-package completeness, inventory-only execution/failure retention, branch/schedule rendering, and all provider selections. Replaying Cooking's retained 90-package report against its unchanged policy yields the same twelve reviewed advisory identities and zero blockers. The original re:form package-policy result also remains exact. Generic provider planning uses real staged archives with simulated remote metadata; no upload, live permission, moderation, or visibility acceptance is claimed.

The new Renovate preset validates against the published Renovate schema, and its JavaScript regular expressions compile. App installation and actual bot execution are unverified. Hosted maintenance and consumer uptake remain separate qualification boundaries from these local checks.

Bend and Lean independently accept the stated decision laws. The compiled Bend model agrees with Python on 128 source-context decisions, sixteen upload-entry decisions, and four provider-trigger decisions. The kernel refuses a broken uncertain-upload guard; the implementation bridge refuses an always-accept eligibility adapter. The original bridge failure omitted run ID/attempt context and is retained separately; the corrected model includes it. This is finite conformance under explicit assumptions with simulated services, not a proof of the whole Python program, YAML/GitHub execution, filesystems, checksums, provider durability, or native behavior.

## Hosted workflow and promotion checks

Actual reusable calls passed a [single-target three-OS fixture](https://github.com/inherent-design/mc-mod-workflows/actions/runs/47969164695) and a [four-target/security fixture](https://github.com/inherent-design/mc-mod-workflows/actions/runs/47974734409). Stage-only promotion of the latter selected four immutable artifact IDs, verified archive digests and check records, compared twelve distributions byte for byte, and emitted the source archive, notes, release manifest, and checksums. These are synthetic packaging fixtures, not runnable mods or native qualification. No fixture product release or provider version was created.

A separate [caller-relative security fixture](https://github.com/inherent-design/mc-mod-workflows/actions/runs/47981020492) exercises an ignore file referenced by the caller's scanner configuration. The scanner runs from that checkout, preserving its existing policy rather than adding another policy owner.

Meaningful negatives remain covered: malformed security reports and findings refuse; valid empty reports are admitted. Cross-platform staging refused OS-dependent ZIP metadata before the fixture was corrected. Local follow-ups retain distinct attempts instead of clearing prior results. Windows tests preserve required OS environment variables while removing GitHub execution context. Release selection refuses mismatched sources, failed or incomplete checks, expired artifacts, changed attempts, and conflicting bytes. Recovery retains partial and uncertain effects instead of recreating uploads or removing required metadata.

## Re:form adoption

Re:form selects the released tooling through one full-SHA configuration pin and generated wrappers. Its pilot runs the original project commands, retains failed XML and migration diagnostics, and uses the original security inventories and policy. The [hosted pilot](https://github.com/inherent-design/reform/actions/runs/47981419422) at re:form source `7008bfc3d02a1f0d15e0fad2d5bb4959712d4ef1` passed on all three hosts and passed security with zero blocking findings or secrets. Retained XML contains 4,096 JUnit test entries per host, with no failures or errors and 30/34/30 skips on Linux/Windows/macOS. All twelve distribution files match across hosts and match the frozen development candidate exactly. The result records retain the commands, source, tooling pin, configuration digest, diagnostics, and inspected file hashes.

Read-only comparison of public re:form [v0.6.2](https://github.com/inherent-design/reform/releases/tag/v0.6.2) preserved all eight original provider keys, intent digests, and stored IDs, with the same canonical plan. The provider modules are byte-identical between the parity-tested tooling source and this release. The comparison used GitHub reads, without initializing state, calling a provider, or changing receipts. New delivery through the extracted path remains acceptance for a separately selected product release.

## Consumer review and limits

Source review covered Compat's single-target releases, Styled's four targets and separate proof checks, Cooking: The Book's single target and owned workflow checks, and Moxy's renderer/platform packaging. It informed target adapters, artifact selection, explicit draft/publication policy, and product-specific gates. These repositories were reviewed read-only; none was migrated or released by this task. Metadata samples from playground, cfgate, empack, and Create: Skyweave informed documentation roles and task conventions, not product acceptance.

Documentation checks inspect inline relative destinations and heading anchors. They do not fetch websites, prove rendered layout, or validate every CommonMark construct. Shared build success does not establish native/GPU/world behavior, live provider permissions, moderation, or public visibility. Samples do not establish consumer adoption. Development dispatch checks cannot replace the eligible main-source checks required for final tag promotion. [Adoption](adoption.md) defines the remaining owner-selected rollouts.
