# Configuration and command reference

`mod-workflows.json` selects one mod's identity, existing version/target owners, checks, artifacts, security policy, and release policy. [Its schema](../schemas/mod-workflows.schema.json) rejects unsupported versions, unknown fields, duplicate JSON keys, unsafe paths, and incomplete enabled capabilities. `schemaVersion: 1` is the first format. Unsupported formats require an explicit migration; the tool never resets old receipts to fit a new schema.

## Run commands

Check out the tooling at the full commit in the caller's configuration. Put that checkout on `PYTHONPATH`, then run `python -m mc_mod_workflows --root <mod-checkout> <command>`. Python must support `tomllib`. No installation or third-party Python package is required.

| Command                                             | Effect                                                                                                                                                                  |
| --------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `validate`                                          | Validate configuration and resolve the version and targets without running project code.                                                                                |
| `wrappers`                                          | Render the caller's build, release, and optional provider workflow wrappers from the single tooling pin. Review the resulting diff.                                     |
| `wrappers --check`                                  | Refuse wrappers that differ from the selected pin and entry-point contract.                                                                                             |
| `check --runner ubuntu-24.04`                       | Run that configured runner's commands once and retain distributions, diagnostics, and a check result.                                                                   |
| `check --runner ubuntu-24.04 --profile maintenance` | Record maintenance checks that cannot qualify a release.                                                                                                                |
| `release v1.2.3 --stage-only`                       | Download exact eligible check artifacts, compare and stage them, and generate notes, a source archive, a release manifest, and checksums. No GitHub release is created. |
| `release v1.2.3`                                    | Perform staging, then create or reconcile the configured draft/publication using durable receipts.                                                                      |
| `providers v1.2.3 --mode plan`                      | Verify an existing published release and produce provider intents without provider writes.                                                                              |
| `providers v1.2.3 --mode preflight`                 | Check enabled provider permissions and exact metadata without creating versions.                                                                                        |
| `providers v1.2.3 --mode publish`                   | Reconcile existing IDs, then enter only admitted missing deliveries.                                                                                                    |
| `providers v1.2.3 --mode reconcile`                 | Reconcile previous attempts without entering a new upload.                                                                                                              |
| `providers v1.2.3 --mode verify`                    | Verify known deliveries, authenticated bytes, and separately observed public visibility.                                                                                |

`--config` selects a relative configuration path and precedes the command. `check`, `release`, and `providers` accept `--output <relative-path>` for a selected fresh result directory. Local attempts otherwise receive distinct local IDs, without inventing GitHub run identities. Outputs use fresh attempt directories beneath `build/`; an existing output is never silently cleared. Progress and project output go to stderr, while command stdout contains JSON. Failures return nonzero. A pending moderation/visibility result is distinct from failure and from public availability.

GitHub commands use `GH_TOKEN` or `GITHUB_TOKEN`. Provider operations use named `MODRINTH_TOKEN`, `CURSEFORGE_TOKEN`, and `CURSEFORGE_API_TOKEN` credentials. The last is the catalog read token, separate from the CurseForge author upload token. Never put tokens in configuration, arguments, or retained plans.

## Configuration owners

Paths are relative to the caller's root. Target adapters support an existing Minecraft matrix plus a TOML pin owner, a single target from properties, or a resolved target-data file. Each target has a stable key, game, loader, Java version, and resolved-facts digest. Only actually selected targets appear in the results.

Checks declare argument arrays and runner membership. They run directly as processes, without shell evaluation. Preserve the project's packaging/remapping, tests, and other gates in those commands. Artifact templates support `{prefix}`, `{version}`, `{key}`, `{game}`, and `{loader}`. Binary, sources, and POM roles must select distinct existing files. Shared source artifacts are not an implicit alias; the current adapter requires target-specific sources when that role is enabled.

Optional security consumes the retained Linux inventories rather than rebuilding them. Retained secret summaries omit matched values, raw code, and source metadata; findings still block qualification. Its `scannerConfig` points to the caller’s existing scanner settings; `policy` owns exact advisory classification. Release delivery rescans those inventories and the source during its own attempt. An exact provided-runtime policy can classify known host advisories while retaining them in the report. Other high/critical findings and detected secrets block qualification. This is not a whole-game security certification. Provider delivery is initially qualified only for the re:form profile; disabled providers require neither project IDs nor credentials.

## Records and integrity

[Check results](../schemas/check-result.schema.json) retain the source/tooling commits, trust context, run attempt, configured commands, actual exit statuses, targets, hashes, observed Python/OS/available Java environments, diagnostics, and omissions. A missing Java observation is null, not an assumed compiler version. Local, dirty, maintenance, PR, incomplete, and failed results cannot qualify a release.

[Release manifests](../schemas/release-manifest.schema.json) hash distribution payloads and the source archive. Both checksum files include that manifest; the manifest does not hash itself. Generated and selected notes have separate hashes. An explicitly supplied reviewed notes file is preserved alongside the generated notes. `git-cliff` runs without executable hooks, for the exact checked-out release tag and the caller's configuration.

[Release results](../schemas/release-result.schema.json) and [provider results](../schemas/provider-result.schema.json) identify the attempted operation and effects. GitHub release and provider receipts live in distinct paths on the caller's `provider-publications` branch. Updates use compare-and-swap plus read-back. Keep this branch: Actions artifact expiry must not erase write history.

## Recover an interrupted operation

Rerun the same selected operation and tag with unchanged source, metadata, and files. The release path reuses an exact existing draft and assets. Provider reconciliation reuses original IDs and verifies the original intent. A changed intent or conflicting asset stops the operation; it does not overwrite or weaken metadata.

If a write may have entered but no matching remote object can be established, the operation remains held. Inspect its durable receipt and provider/GitHub state before taking a separately reviewed recovery action. Absence after an uncertain request is not permission to repeat creation. Successful targets survive another target's failure.

Historical re:form tags are admitted only by the caller's explicit `legacyTags` list. Their old planner, keys, canonical digests, and provider IDs are preserved. A new-format tag without its common manifest refuses rather than falling back. The old source-specific pre-entry recovery function remains available as reviewed source, not a generic reset command.
