# Configure or upgrade a mod

Adopt the shared commands and generated wrappers while retaining the mod's existing target definitions, build commands, security policy, and product-specific qualification. The result is one reviewed tooling pin and one procedure used locally and in Actions. Installation and product publication remain separate owner-selected operations.

## Identify the existing owners

Before editing, locate the maintained checkout and record its source revision and unrelated changes. Identify these inputs:

| Input               | What to preserve                                                                            |
| ------------------- | ------------------------------------------------------------------------------------------- |
| Version and targets | Existing version property, stable target keys, game/loader/Java facts, and dependency pins  |
| Packaging           | Installable/remapped binaries, source JARs, optional POMs, and exact output paths           |
| Required checks     | Build, tests, docs, native/GPU/formal checks, and their actual acceptance boundaries        |
| Security            | Inventory tasks, caller-relative scanner configuration, thresholds, and reviewed exceptions |
| Release policy      | Main branch, draft/publication approval, channel, notes, and retained receipts              |
| Provider delivery   | Disabled, one platform, or both; enabled project IDs and complete dependency relationships  |

Use one target owner consumed by both build and workflow. If target facts exist only inside executable build logic, extract that data rather than creating a second handwritten matrix. Shared source JARs may map to distinct canonical output names; declare the actual input instead of inventing a source target.

## Configure and generate wrappers

Select a [published tooling release](https://github.com/inherent-design/mc-mod-workflows/releases), inspect its source, and check out its full commit separately from the mod. Bind that commit in `mod-workflows.json` using the [configuration reference](reference.md). Start with providers disabled unless their delivery is selected.

Run these commands from the tooling checkout, replacing both paths:

```sh
export PYTHONPATH="/path/to/tooling"
python3 -m mc_mod_workflows --root "/path/to/mod" validate
python3 -m mc_mod_workflows --root "/path/to/mod" wrappers
python3 -m mc_mod_workflows --root "/path/to/mod" wrappers --check
```

Validation checks configuration and resolves targets without running the mod's commands. Rendering writes the selected wrappers; comparison verifies them without writing. Run from the tooling checkout to avoid importing a stale package from another current directory, and inspect the generated diff before committing.

Bind Windows commands through the native Windows wrapper. Select Main pushes, PRs, and manual checks by default; use `checks.pushBranches` for a deliberate override. Keep the eligible release branch explicit. Configure the optional inventory-only security schedule through the shared entry, not a copied scanner workflow. When provider delivery is selected, compare the existing organization secret names with the [credential roles](reference.md#run-commands). Use explicit `providers.secretNames` bindings where needed, regenerate wrappers, and inspect the binding diff. Keep upload and catalog-read credentials separate.

## Qualify the change

Run the configured local check and security commands. Compare canonical payloads and metadata with the prior procedure, then exercise relevant wrong-source/tag, missing-inventory, conflicting-artifact, and disabled-capability refusals. Keep exact advisory policies and scanner severity thresholds; a new tooling pin must not silently broaden exemptions.

For scheduled security, qualify both its real scheduled event and the manual entry. Local inventory execution establishes the command and policy path; it does not establish that an Actions event, permissions, or hosted result envelope works. Both maintenance entries retain fresh inventories without JARs and remain ineligible for release promotion. [Maintenance](maintenance.md#scheduled-security) explains those boundaries.

A local check lacks hosted run identity and cannot qualify release promotion. A cold hosted check also needs every declared dependency. For a private candidate, provision an explicitly reviewed input lane or retain that limitation; do not publish it, substitute a public version, or weaken its digests for a workflow test.

Once shared contracts cover the replaced orchestration, remove the copied helpers and their duplicate tests. Keep mod-specific native, formal, security, and domain checks. Update staged filenames, metadata, and consumer download references together while preserving published names/assets and the `provider-publications` receipt branch.

Use a real, separately selected release for live acceptance. Do not create a product version or provider upload merely to smoke-test workflows. [Verification](verification.md) records the current synthetic, pilot, and consumer coverage.

## Upgrade a pin

Review the source and migration notes between the selected commits. Update the one `tooling.sha`, render wrappers from that exact checkout, and run `wrappers --check` plus affected caller checks. Commit the pin and wrappers together. Renovate deliberately does not upgrade those references independently; a valid preset and a newer tag do not constitute adoption.

Hosted tool setup uses Node 24 for mise-action and pins mise 2026.12.10. Windows extraction uses the system PowerShell archive module, without a caller-installed `unzip`. The action makes its token available during installation, not to caller environment declarations, and refuses failed environment exports. Review these requirements for self-hosted runners and environment-dependent tool setup; do not add a caller bootstrap fork to retain an obsolete action.

When disabling a capability, review and remove its named shared-generated wrapper. Rendering refuses a stale managed file before changing other wrappers; it never deletes caller-authored workflows automatically. Keep old receipts and original release data usable across upgrades.
