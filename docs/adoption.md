# Configure or upgrade a mod

Use the shared workflows to replace copied check, release, and provider orchestration. Keep the mod's target definitions, build commands, runtime behavior, and product-specific qualification. Source adoption does not install files, publish a mod, or change a provider page.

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

Select an inspected full commit from a [published tooling release](https://github.com/inherent-design/mc-mod-workflows/releases). Check it out separately from the mod. Create `mod-workflows.json` using the [schema and reference](reference.md); start with providers disabled unless delivery is selected.

Run these commands from the tooling checkout, replacing both paths:

```sh
export PYTHONPATH="/path/to/tooling"
python3 -m mc_mod_workflows --root "/path/to/mod" validate
python3 -m mc_mod_workflows --root "/path/to/mod" wrappers
python3 -m mc_mod_workflows --root "/path/to/mod" wrappers --check
```

Validation resolves configuration without running project commands. Rendering writes the mod's workflow wrappers; inspect their diff before committing. Running from the tooling checkout avoids importing a stale package from another current directory. Commands do not publish anything at this stage.

Bind Windows commands through the native Windows wrapper. Select Main pushes, PRs, and manual checks by default; use `checks.pushBranches` for a deliberate override. Keep the eligible release branch explicit. Configure the optional inventory-only security schedule through the shared entry, not a copied scanner workflow. When provider delivery is selected, compare the existing organization secret names with the [credential roles](reference.md#run-commands). Use explicit `providers.secretNames` bindings where needed, regenerate wrappers, and inspect the binding diff. Keep upload and catalog-read credentials separate.

## Qualify the change

Run the configured local check and security commands, then compare selected payloads and metadata with the prior procedure. Exercise meaningful refusals, including wrong source/tag, missing inventory, conflicting artifact, and disabled capability. Keep exact advisory policies and scanner severity thresholds; do not broaden exemptions to make adoption pass.

A local check lacks hosted run identity and cannot qualify release promotion. A cold hosted check also needs every declared dependency. For a private candidate, provision an explicitly reviewed input lane or retain that limitation; do not publish it, substitute a public version, or weaken its digests for a workflow test.

Retire replaced orchestration and duplicate tests once the shared owner covers their contracts. Retain mod-specific native, formal, security, and domain tests. Update filenames in the selected consumer's metadata and download references together. Preserve published names, old assets, and the `provider-publications` receipt branch.

Use a real, separately selected release for live acceptance. Do not create a product version or provider upload merely to smoke-test workflows. [Verification](verification.md) records the current synthetic, pilot, and consumer coverage.

## Upgrade a pin

Review the source and migration notes between the old and selected commits. Update the one `tooling.sha`, render wrappers from that exact checkout, and run `wrappers --check` plus affected caller checks. Commit the pin and generated wrappers together. Renovate deliberately does not update those references independently.

When disabling a capability, review and remove its named shared-generated wrapper. Rendering refuses a stale managed file before changing other wrappers; it never deletes caller-authored workflows automatically. Keep old receipts and original release data usable across upgrades.
