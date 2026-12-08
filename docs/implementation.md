# Implementation and release readiness

The shared workflows and local commands implement the contracts below. Hosted qualification, release, and consumer adoption remain distinct acceptance boundaries. [Design](design.md) owns the procedure, and [verification](verification.md) owns observed coverage.

## Public entry points

Keep four reusable workflows backed by the same locally callable Python implementation:

| Entry           | Responsibility                                                                               | Credentials                                                       |
| --------------- | -------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| `build.yml`     | Configured checks, distributions, failure diagnostics, and checked source/artifact facts     | Read-only; no publishing tokens                                   |
| `release.yml`   | Select exact checks, compare runner outputs, and stage or prepare a draft without rebuilding | Read access for selection; write access only for selected effects |
| `security.yml`  | Prepare fresh inventories and scan dependencies/source                                       | Read-only; no publishing tokens                                   |
| `providers.yml` | Plan, preflight, publish, reconcile, or verify existing release files                        | Only selected provider and receipt operations                     |

The existing `check.yml` checks this repository. Keep it separate and do not add success-returning placeholder mod entries. Scheduled/manual security has its own entry; build and release scans use the same scanner and classifier. Callers retain their triggers, product checks, and release authority.

## Configuration and execution identity

Use `mod-workflows.json` as the nonsecret configuration. Reference existing target, version, dependency, and security owners rather than copying their values. Preserve re:form's `release-providers.json` and its IDs.

| Section           | Required meaning                                                                                                                       |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| Project           | Repository, display name, mod ID, artifact prefix, and version-source binding; these identities may differ                             |
| Tooling           | Shared repository and one inspected full commit SHA                                                                                    |
| Targets/artifacts | Source adapters, actual runtime/source/POM roles, staging paths, filenames, and comparison groups                                      |
| Checks            | Runners/toolchains, task bindings, security inventories/policy, bounded diagnostics, retention, and product qualification requirements |
| Release           | Eligible source/checks, tag/version/channel, notes source, and draft/publication policy                                                |
| Providers         | Disabled or selected capabilities, existing configuration, and compatible receipt storage/profile                                      |

Validate versioned schemas before tasks or credentials. Reject unknown fields, unsupported versions, conflicting identities, escaping paths, and incomplete selected capabilities. Disabled providers need no IDs/tokens; a single-target mod needs no unused loader/toolchain settings. Project task code runs only in the admitted check phase. Release preparation consumes retained resolved facts and files, without executing historical tag scripts or rebuilding a guessed target matrix.

Reusable workflows run in the caller's context: ordinary checkout retrieves the caller repository. Use separate caller/tooling directories and record both revisions. Generate thin wrappers from the one configured tooling SHA: their literal reusable-workflow `uses` and tooling-checkout input must match that pin. A configuration check compares the wrapper with its generated form; the job verifies the actual tooling checkout. Do not select publishing code from mutable `main`. [GitHub documents the caller-context behavior](https://docs.github.com/en/actions/concepts/workflows-and-actions/reusing-workflow-configurations).

Pass named secrets only where used. Keep one concurrency owner per lane; a reusable job must not cancel its own caller. Checks may supersede read-only work, but release/provider operations must not cancel an entered write.

## Result contracts

The checked-in schemas and validators define these records; negative fixtures cover their input and recovery boundaries:

| Record                  | Required facts                                                                                                                                                     |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `check-result.json`     | Caller/tooling revisions, profile, run ID/attempt, runners/toolchains, per-check commands/results, diagnostics, artifact roles/hashes, and qualification omissions |
| `release-manifest.json` | Source/tag/version/channel, selected check/artifact identities, resolved targets/dependencies, payload roles, sizes, and SHA-256/SHA-512                           |
| `release-result.json`   | Intended operation, selected inputs, confirmed/uncertain effects, release/asset IDs, notes identity, and safe continuation                                         |
| `provider-result.json`  | Per-provider/target attempts, original intent/receipt identities, returned IDs, verification, visibility/moderation, and partial failures                          |

Local results explicitly lack GitHub run IDs. Missing or expired evidence never becomes a pass. Retain configured diagnostics and a useful result after failure when possible, while preserving the failed exit. Cancellation can prevent terminal recording; that outcome remains incomplete.

Lock-refresh and other maintenance runs use a distinct profile and are ineligible as release checks. Generated locks are review inputs, not silently promoted changes.

Pin immutable artifact IDs and run attempts, validate downloaded digests, and recheck eligibility if the attempt changes. Keep distributions separate from XML/logs/inventories. Compare declared runner groups byte for byte. Retention must cover the release decision window; expiry does not authorize a hidden rebuild.

Avoid recursive integrity: the manifest hashes payloads, checksum files include the manifest, and the release result binds checksums and remote assets. Reject duplicate or changed membership, symlinks, and escaping archive paths before effects.

## Release authority and recovery

Draft preparation is the default. An explicitly selected automatic-publication policy may use the same procedure, but rollout must not silently introduce it. Keep channel separate from tag syntax/version, and preserve each mod's current policy until its owner selects migration.

Generate notes with pinned git-cliff and an exact release range. Review remains required. Retain any authorized edited body as a separate hashed input alongside the generated body; preserve published changelog entries. Do not substitute GitHub-generated notes implicitly.

Persist intent before GitHub draft creation or asset upload. Reconcile uncertain acknowledgements against existing drafts and hashes: reuse exact matches, stop on conflicts, and retain partial effects. Provider extraction must preserve the existing `provider-publications` keys, canonical intent digests, metadata, and IDs. No overwrite-on-retry or receipt reset shortcut is permitted.

Old re:form releases lack the common manifest. Define a tested legacy input profile and prove old-plan/receipt equivalence. A missing manifest in a new-format release must refuse, not silently downgrade. Trusted current tooling reads historical configuration as data.

Keep published-event and manual recovery routes, plus explicit selected dispatch when GitHub-token publication would not trigger providers. Duplicate routes reconcile one intent. [GitHub documents token-triggered event limits](https://docs.github.com/en/actions/concepts/security/github_token).

## Delivery stages

| Stage                  | Deliverable and exit                                                                                                                                     |
| ---------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Contracts              | Executable config/result schemas, task/target adapters, pin validation, and single/four-target fixtures                                                  |
| Extraction             | Shared selection/staging/notes/security/results, GitHub draft recovery, and provider transport/state; historical plans and receipt keys agree            |
| Workflow qualification | Four real entries, least-privilege jobs, failed-result retention, exact tooling, and hosted fixture checks; no provider-upload smoke test                |
| re:form pilot          | Separately selected rollout, complete hosted checks, manifest parity, and read-only replay of an existing release with original provider IDs             |
| Release readiness      | Retrievable unexpired evidence, documented notes/draft/recovery policy, and stage-only packaging matching checked inputs                                 |
| Consumer rollouts      | Owner-selected Compat, Styled, Cooking, and Moxy migrations; preserve target shapes/product gates; provider publication separately selected per platform |

Tooling can be ready for re:form's next release before that release is published. The actual draft, publication, and provider delivery complete separately selected live acceptance. Do not invent a product version or require other mods to release first. Modpacks, datapacks, resource packs, attestations, and a hosted service are not prerequisites.
