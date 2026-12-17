# Workflow standard

Release the files that passed the selected source checks, then retain the actual delivery outcome. This standard defines the shared procedure and its trust boundaries; [verification](verification.md) records which local, hosted, and live paths have been exercised.

[Implementation](implementation.md) maps the shared entry points and code owners. [Adoption](adoption.md) applies this procedure to a mod; [the reference](reference.md) defines commands and records.

## Procedure

1. Check the source using the project's required tests, OS/toolchain matrix, docs checks, security inventories, and packaging checks.
2. Retain distributable files and a structured check result identifying the source, commands, actual targets, checks, artifacts, and limitations.
3. Select successful push checks on the declared release branch for the exact commit and workflow. Reject missing, expired, ambiguous, or changed artifacts.
4. Prepare an inspected GitHub draft from those files. Compare required cross-platform outputs, validate packaging/remapping, generate manifests, checksums, source archive, and git-cliff notes.
5. Publish the inspected draft under the project's release authority, without rebuilding its files.
6. Deliver to providers only when enabled, retaining original intents, IDs, partial effects, and verification results.
7. Hand off exact artifacts, compatibility, checks, and limits to the selected receiving owner. Installation is a separate operation.

Native, GPU, or other product-specific qualification stays with the mod. A shared green build cannot certify those behaviors. Build/release timing should be measured; no extra build is needed merely because a tag or provider upload is selected.

Scheduled and manually dispatched security maintenance prepare fresh inventories without packaging the mod. Their check results retain the real source event and `security` profile. Neither an accepted event nor a successful scan qualifies publication: release selection still requires the exact origin-branch push, and bundle validation requires the `release` profile and complete checked artifacts.

## Artifact names

Use re:form's convention for new adopted releases:

```text
<mod-id>-<version>-mc<game-version>-<loader>.jar
<mod-id>-<version>-mc<game-version>-<loader>-sources.jar
<mod-id>-<version>-mc<game-version>-<loader>.pom
<mod-id>-<version>-source.zip
SHA256SUMS
SHA512SUMS
release-manifest.json
```

POMs apply when the project produces them. Target-specific sources and shared source artifacts need an explicit representation; do not create fictitious targets for symmetry. Runtime JARs, sources, POMs, and source archives have distinct roles. Only selected installable files become provider versions.

Use stable machine target keys and derive names from the actual project/version/game/loader inputs. A rollout updates staging, metadata, release selection, docs, and relevant consumer references together. Existing published names and bytes remain immutable.

## Input and result owners

| Owner                       | Meaning                                                                                                                         |
| --------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| Project configuration       | Identity, task/target-source bindings, qualification profile, release policy, and optional provider/dependency project IDs      |
| Target definitions and pins | The project's authoritative build inputs and admitted compatibility                                                             |
| Release manifest            | Resolved source/version/channel, artifact roles, sizes, hashes, targets, and dependency relationships for the inspected release |
| Receipts                    | The actual attempted and observed effects, request identity, provider IDs, and recovery history                                 |

Do not duplicate the handwritten target matrix in another configuration. The release manifest is generated from target owners and inspected files. Bind the manifest's integrity without recursive self-hashing. Current tooling may process old release data without executing its scripts; use that release's original config/target facts when constructing intent.

Common records are `check-result.json`, `release-manifest.json`, `release-result.json`, and, when selected, `provider-result.json`. Their schemas define field presence, unknown-field refusal, and statuses; the command reference defines exits and recovery. Preserve check-level results and actual omissions. Human output derives from these records; progress belongs off JSON stdout. These records are emitted by the shared commands; repository self-checks remain a separate lane.

## Shared entry points

Use the reusable check, security-maintenance, release-preparation, and provider-delivery entries backed by the same local commands. A mod declares its task entry points and generates thin wrappers instead of copying orchestration. The shared procedure resolves declared target data; it does not discover another repository's Gradle layout by convention.

Pin the shared tooling and third-party Actions to inspected full commits. Keep caller source and tooling revisions distinct. Existing tool versions remain in their owning config; do not replace exact build/test identities with an assertion about every admitted version. Disabled capabilities need no credentials or unrelated target fields.

Each mod selects GitHub release preparation separately from provider delivery. Enable neither provider, Modrinth only, CurseForge only, or both, requiring identities and credentials only for enabled services. Other consumer rollouts remain owner-selected. Modpacks remain with empack; datapacks, resource packs, and a hosted publishing service are deferred.

## Trust and recovery

Keep publishing credentials out of PR/build jobs and source. Validate source, target, paths, archive entries, complete asset selection, and hashes before effects. Treat tags, notes, filenames, and manual inputs as data. Preserve product qualification gates and required dependency metadata.

Store publication state in the caller's repository. Serialize its writes without cancelling an entered upload; use compare-and-swap receipts. Lost acknowledgements require reconciliation, not a new upload. Retain successes when another target fails. This does not provide a cross-provider transaction.

Keep old receipt identities and digests usable through upgrades. A new planner or schema cannot make an accepted upload disappear. The historical re:form pre-entry recovery exception remains tied to its original source and evidence; it provides no general reset operation.

Submit declared CurseForge Java IDs. CurseForge does not expose those tags through the selected read API, so its verification output excludes that comparison under the confirmed policy. Other metadata stays checked. Verify authenticated metadata and actual download hashes separately from moderation, anonymous access, and search visibility. Do not claim public availability from a private delivery.

GitHub releases published with `GITHUB_TOKEN` may not trigger a separate published-event workflow. Provide explicit selected dispatch for that path and retain published-event/manual paths where appropriate. Duplicate triggers reconcile the same intent.
