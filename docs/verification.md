# Verification

## Current coverage

[Published tooling 0.2.0](https://github.com/inherent-design/mc-mod-workflows/releases/tag/v0.2.0), source `e27f683e0f66ec81885432bdb09718156a8f258e`, supports normal checks, inventory-only security, exact-source GitHub staging/delivery, and separate provider planning/recovery. Its [final self checks](https://github.com/inherent-design/mc-mod-workflows/actions/runs/47998258319) pass 119 tests on Linux, Windows, and Intel macOS. [Release promotion](https://github.com/inherent-design/mc-mod-workflows/actions/runs/47998470936) and its repeated attempt retain the same release and four asset IDs/hashes. All four anonymous assets, both checksum sets, source/notes bindings, and ZIP CRC verify. The source ZIP is byte-exact with the selected checked artifact.

At that exact source, the pinned Bend/Lean checks and 148 compiled decision vectors pass, including the negative controls described below. These checks model selected decisions; they do not prove the whole implementation or live service behavior.

An actual [standalone maintenance caller](https://github.com/inherent-design/mc-mod-workflows/actions/runs/47995834849) passed at fixture source `2fdd3d2cad8afe61f3102bf6f0ba22e94eaca88a`, using tooling `8aade456a8bdf166550cb4344abb2b811e9f8f95`. Its downloaded artifact digest and check/security records were inspected: one fresh inventory command, five inventories, zero JARs, required-package completeness, and zero vulnerabilities or secrets. The preceding fixture failed because its exact-policy mode retained package-policy rows; validation now catches that shape before commands. This is synthetic Linux qualification, not a mod or provider release.

Re:form's local inventory-only exercise at source `79f0b186a9fa8f58a4899f934e7f1ed932b97e3d` ran its original task successfully and retained five inventories with no artifacts. Its actual Trivy review reported 56 known host advisories, zero blockers, and zero secrets. This local maintenance result cannot qualify release promotion.

## Provider-failure correction

The selected maintenance source passes 131 local tests. Its new controls first reproduced the receipt refusal with a stale branch read, refusal of an explicit catalog-secret binding, and time-zone-dependent source ZIP bytes. The corrections verify receipt contents at the acknowledged immutable commit, support explicit caller secret names, preflight all selected credential roles before uploads, and normalize archives to UTC.

Negative controls retain CAS conflicts, changed metadata/blob identity, malformed acknowledgements, uncertain writes without retry, disabled-provider bindings, and expression/value input. Both mod and historical re:form profiles use the same binding contract. This is simulated service qualification. The original failed GitHub read responses were not retained, so a stale branch response is a demonstrated implementation vulnerability, not a proven diagnosis of the historical server responses. Hosted patch qualification and actual corrected re:form provider delivery remain pending.

## Consumer contract checks

The suite covers configuration/target shapes, child-process failures and retained diagnostics, ZIP/POM packaging, exact run/attempt/digest selection, wrappers, security thresholds/expiry, required packages, secret-report boundaries, and simulated GitHub/provider recovery. Generic provider tests use real staged files with simulated services; they do not establish live permissions, metadata acceptance, moderation, or visibility.

Owner-reported local adoption of immutable tooling source `ab72bf0056be63a7e0c40c91b3e398a5df2c17b1` passed for Cooking and Styled. Cooking exercised normal checks, inventory-only execution, and its unchanged exact policy: 90 packages, twelve reviewed advisories, zero blockers, and three required pins. Its previous high/critical threshold moved into scanner configuration; lower findings are filtered, not claimed reviewed. Styled exercised normal and inventory-only profiles, with eight canonical bundles matching its frozen candidate and zero security findings. Dirty-source release refusal remained active. Compat's earlier local adoption retained its single-target packaging and native Windows commands. These reports establish their stated local scopes, not hosted releases or consumer-native acceptance from this project.

The Renovate preset validates against the published schema, and its JavaScript regular expressions compile. App access and actual bot execution remain unverified.

## Decision models

Bend and Lean accept the modeled decision laws. Compiled Bend agrees with Python on 128 source contexts, sixteen upload-entry decisions, and four provider triggers. The kernel refuses a broken uncertain-upload guard; the bridge refuses an always-accept eligibility adapter. A retained initial bridge failure omitted run ID/attempt context and was corrected. These are finite decisions under explicit assumptions with simulated services, not a proof of the whole Python program, YAML/Actions execution, filesystems, checksums, provider durability, or native behavior.

## Published tooling baseline

Published [tooling 0.1.2](https://github.com/inherent-design/mc-mod-workflows/releases/tag/v0.1.2), source `fd01c65d77d4f6434dd0138da7096cbd43762198`, passed [96 tests on three hosts](https://github.com/inherent-design/mc-mod-workflows/actions/runs/47980893330). [Promotion](https://github.com/inherent-design/mc-mod-workflows/actions/runs/47981351493) reused its checked source archive. All four assets, checksums, manifest bindings, and ZIP CRC were verified anonymously. A second attempt retained the same release and asset IDs and hashes. This historical baseline does not substitute for the current source's release gates.

## Hosted workflow and promotion checks

Actual reusable calls passed a [single-target three-OS fixture](https://github.com/inherent-design/mc-mod-workflows/actions/runs/47969164695) and a [four-target/security fixture](https://github.com/inherent-design/mc-mod-workflows/actions/runs/47974734409). Stage-only promotion of the latter selected four immutable artifact IDs, verified archive digests and check records, compared twelve distributions byte for byte, and emitted the source archive, notes, release manifest, and checksums. These are synthetic packaging fixtures, not runnable mods or native qualification. No fixture product release or provider version was created.

A separate [caller-relative security fixture](https://github.com/inherent-design/mc-mod-workflows/actions/runs/47981020492) exercises an ignore file referenced by the caller's scanner configuration. The scanner runs from that checkout, preserving its existing policy rather than adding another policy owner.

Meaningful negatives remain covered: malformed security reports and findings refuse; valid empty reports are admitted. Cross-platform staging refused OS-dependent ZIP metadata before the fixture was corrected. Local follow-ups retain distinct attempts instead of clearing prior results. Windows tests preserve required OS environment variables while removing GitHub execution context. Release selection refuses mismatched sources, failed or incomplete checks, expired artifacts, changed attempts, and conflicting bytes. Recovery retains partial and uncertain effects instead of recreating uploads or removing required metadata.

## Re:form adoption

Re:form selects the released tooling through one full-SHA configuration pin and generated wrappers. Its pilot runs the original project commands, retains failed XML and migration diagnostics, and uses the original security inventories and policy. The [hosted pilot](https://github.com/inherent-design/reform/actions/runs/47981419422) at re:form source `7008bfc3d02a1f0d15e0fad2d5bb4959712d4ef1` passed on all three hosts and passed security with zero blocking findings or secrets. Retained XML contains 4,096 JUnit test entries per host, with no failures or errors and 30/34/30 skips on Linux/Windows/macOS. All twelve distribution files match across hosts and match the frozen development candidate exactly. The result records retain the commands, source, tooling pin, configuration digest, diagnostics, and inspected file hashes.

Re:form subsequently published [0.7.0](https://github.com/inherent-design/reform/releases/tag/v0.7.0) through the released tooling. [Final Main checks](https://github.com/inherent-design/reform/actions/runs/48005006664) pass on three hosts plus security; all twelve distributions match the first local stable bytes and a clean final-source reconstruction. All sixteen anonymous GitHub assets and four independent public-only headless consumers verify. The [release workflow](https://github.com/inherent-design/reform/actions/runs/48005999224) initially refused a receipt read-back after five uploads. Ordinary reconciliation and a second attempt retained those IDs and completed the same draft; no reset or replacement occurred. The read-back discrepancy's cause remains unresolved.

The product's first provider delivery retained three verified Modrinth targets and an accepted fourth ID after a read-back refusal. A later verification-only call verified that same fourth ID without another upload. CurseForge stopped before entry because the configured catalog credential name was unavailable. The product's [verification](https://github.com/inherent-design/reform/blob/main/docs/development/verification.md) owns subsequent reconciliation and visibility observations. This exercises real partial delivery and conservative failure reporting; it does not establish provider completion.

A source-ZIP reproduction discriminator found identical Git archive entries but time-zone-dependent DOS timestamps. Regenerating with `TZ=UTC` exactly matches the Linux-hosted archive. [Reference](reference.md#records-and-integrity) documents this local staging prerequisite. No released bytes changed.

Read-only comparison of public re:form [v0.6.2](https://github.com/inherent-design/reform/releases/tag/v0.6.2) preserved all eight original provider keys, intent digests, and stored IDs, with the same canonical plan. At that baseline, the provider modules were byte-identical to the parity-tested tooling source. The comparison used GitHub reads, without initializing state, calling a provider, or changing receipts. The later product release above supplies separate live delivery observations; this historical comparison itself made no provider writes.

## Consumer review and limits

Source review covered Compat's single-target releases, Styled's four targets and separate proof checks, Cooking: The Book's single target and owned workflow checks, and Moxy's renderer/platform packaging. It informed target adapters, artifact selection, explicit draft/publication policy, and product-specific gates. That initial review made no consumer changes. Later owner-reported local adoptions are recorded above; this project did not release those mods. Metadata samples from playground, cfgate, empack, and Create: Skyweave informed documentation roles and task conventions, not product acceptance.

Documentation checks inspect inline relative destinations and heading anchors. They do not fetch websites, prove rendered layout, or validate every CommonMark construct. Shared build success does not establish native/GPU/world behavior, live provider permissions, moderation, or public visibility. Samples do not establish consumer adoption. Development dispatch checks cannot replace the eligible main-source checks required for final tag promotion. [Adoption](adoption.md) defines caller qualification and upgrades.
