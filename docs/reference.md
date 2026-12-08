# Configuration and command reference

`mod-workflows.json` selects one mod's identity, existing version/target owners, checks, artifacts, security policy, and release policy. [Its schema](../schemas/mod-workflows.schema.json) rejects unsupported versions, unknown fields, duplicate JSON keys, unsafe paths, and incomplete enabled capabilities. `schemaVersion: 1` is the first format. Unsupported formats require an explicit migration; the tool never resets old receipts to fit a new schema.

## Run commands

Check out the tooling at the full commit in the caller's configuration. Put that checkout on `PYTHONPATH`, then run `python -m mc_mod_workflows --root <mod-checkout> <command>`. Use Python 3.13 or newer. No installation or third-party Python package is required.

| Command                                                                                 | Effect                                                                                                                                                                  |
| --------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `validate`                                                                              | Validate configuration and resolve the version and targets without running project code.                                                                                |
| `wrappers`                                                                              | Render build/release wrappers and enabled scheduled-security/provider wrappers from the single tooling pin. Review the resulting diff.                                  |
| `wrappers --check`                                                                      | Refuse wrappers that differ from the selected pin and entry-point contract.                                                                                             |
| `check --runner ubuntu-24.04`                                                           | Run that configured runner's commands once and retain distributions, diagnostics, and a check result.                                                                   |
| `check --runner ubuntu-24.04 --profile maintenance`                                     | Record maintenance checks that cannot qualify a release.                                                                                                                |
| `check --runner ubuntu-24.04 --profile security`                                        | Run only configured maintenance inventory commands; retain inventories and a result, without selecting JARs.                                                            |
| `security --report dependencies.json --secrets secrets.json --output build/review.json` | Review existing scanner reports using caller policy and retain a safe result; this command does not run the scanner.                                                    |
| `deliver-release --directory build/staged --security-report build/review.json`          | Deliver an already staged release after exact source/configuration and fresh same-attempt security validation.                                                          |
| `release v1.2.3 --stage-only`                                                           | Download exact eligible check artifacts, compare and stage them, and generate notes, a source archive, a release manifest, and checksums. No GitHub release is created. |
| `release v1.2.3`                                                                        | Perform staging, then create or reconcile the configured draft/publication using durable receipts.                                                                      |
| `providers v1.2.3 --mode plan`                                                          | Verify an existing published release and produce provider intents without provider writes.                                                                              |
| `providers v1.2.3 --mode preflight`                                                     | Check enabled provider permissions and exact metadata without creating versions.                                                                                        |
| `providers v1.2.3 --mode publish`                                                       | Reconcile existing IDs, then enter only admitted missing deliveries.                                                                                                    |
| `providers v1.2.3 --mode reconcile`                                                     | Reconcile previous attempts without entering a new upload.                                                                                                              |
| `providers v1.2.3 --mode verify`                                                        | Verify known deliveries, authenticated bytes, and separately observed public visibility.                                                                                |

`--config` selects a relative configuration path and precedes the command. `check`, `release`, and `providers` accept `--output <relative-path>` for a selected fresh result directory. Local attempts otherwise receive distinct local IDs, without inventing GitHub run identities. Outputs use fresh attempt directories beneath `build/`; an existing output is never silently cleared. Progress and project output go to stderr, while command stdout contains JSON. Failures return nonzero. Provider verification returns exit 2 for pending moderation/visibility, distinct from exit 1 failure and exit 0 completion. API acceptance does not prove public availability.

Live release delivery requires a fresh same-source security report from its own GitHub Actions attempt when security is enabled; use the release workflow. A locally reviewed file cannot impersonate that run. Stage-only commands make no release writes.

GitHub commands use `GH_TOKEN` or `GITHUB_TOKEN`. Provider operations use named `MODRINTH_TOKEN`, `CURSEFORGE_TOKEN`, and `CURSEFORGE_API_TOKEN` credentials. The last is the catalog read token, separate from the CurseForge author upload token. Never put tokens in configuration, arguments, or retained plans.

## Configuration owners

Paths are relative to the caller's root. Target adapters support an existing Minecraft matrix plus a TOML pin owner, a single target from properties, or a resolved target-data file. Each target has a stable key, game, loader, Java version, and resolved-facts digest. Only actually selected targets appear in the results.

Checks declare argument arrays and runner membership. They run directly as processes, without shell evaluation. Preserve the project's packaging/remapping, tests, and other gates in those commands. Artifact templates support `{prefix}`, `{version}`, `{key}`, `{game}`, and `{loader}`. Binary, sources, and POM roles must select distinct existing files. Shared source artifacts are not an implicit alias; the current adapter requires target-specific sources when that role is enabled.

Optional security consumes the retained Linux inventories rather than rebuilding them. Retained secret summaries omit matched values, raw code, and source metadata; findings still block qualification. Its `scannerConfig` points to the caller’s existing scanner settings, including severity selection; `policy` owns exact advisory classification. Release delivery rescans those inventories and the source during its own attempt. An exact provided-runtime policy can classify known host advisories while retaining them in the report. The default `provided-packages-v1` mode retains re:form's package/version classification and high/critical threshold. `exact-advisories-v1` matches an advisory ID, package, and exact version, requires an owner and ISO expiry, and blocks every unreviewed reported severity. Expiry is inclusive through that UTC date; expired reviews remain visible and block. This is not a whole-game security certification. See [maintenance](maintenance.md) for scheduling and dependency-update policy.

## Records and integrity

[Check results](../schemas/check-result.schema.json) retain the source/tooling commits, trust context, run attempt, configured commands, actual exit statuses, targets, hashes, observed Python/OS/available Java environments, diagnostics, and omissions. A missing Java observation is null, not an assumed compiler version. Local, dirty, maintenance, PR, incomplete, and failed results cannot qualify a release.

[Release manifests](../schemas/release-manifest.schema.json) hash distribution payloads and the source archive. Both checksum files include that manifest; the manifest does not hash itself. Generated and selected notes have separate hashes. An explicitly supplied reviewed notes file is preserved alongside the generated notes. `git-cliff` runs without executable hooks, for the exact checked-out release tag and the caller's configuration.

For exact local reproduction of the Linux-hosted source ZIP, invoke staging with `TZ=UTC`, for example, `TZ=UTC python -m mc_mod_workflows --root <caller> release v1.2.3 --stage-only`. Replace the caller path and tag with the selected clean source. Git's ZIP DOS timestamps inherit the process time zone; identical file contents can otherwise produce different archive bytes. Keep the published archive and checksums unchanged.

[Release results](../schemas/release-result.schema.json) and [provider results](../schemas/provider-result.schema.json) identify the attempted operation and effects. GitHub release and provider receipts live in distinct paths on the caller's `provider-publications` branch. Updates use compare-and-swap plus read-back. Keep this branch: Actions artifact expiry must not erase write history.

## Recover an interrupted operation

Rerun the same selected operation and tag with unchanged source, metadata, and files. The release path reuses an exact existing draft and assets. Provider reconciliation reuses original IDs and verifies the original intent. A changed intent or conflicting asset stops the operation; it does not overwrite or weaken metadata.

If a write may have entered but no matching remote object can be established, the operation remains held. Inspect its durable receipt and provider/GitHub state before taking a separately reviewed recovery action. Absence after an uncertain request is not permission to repeat creation. Successful targets survive another target's failure. If GitHub publication succeeds but provider-workflow dispatch is unconfirmed, the terminal failure and retained result keep the published release ID and URL. Inspect Actions before dispatching again; do not repeat publication to repair dispatch.

Historical re:form tags are admitted only by the caller's explicit `legacyTags` list. Their old planner, keys, canonical digests, and provider IDs are preserved. A new-format tag without its common manifest refuses rather than falling back. The old source-specific pre-entry recovery function remains available as reviewed source, not a generic reset command.

## Security policy and maintenance

Set `security.policyFormat` explicitly when adopting a policy. Exact-advisory policy files retain `schemaVersion: 1` and `providedRuntime` rows with `id`, `package`, `version`, `owner`, and `expires`; `reference` and `reason` are optional nonempty text. Duplicate or malformed rows refuse during configuration validation, before inventory commands execute. Empty exact policies block every reported finding; they do not fall back to the high/critical threshold. Existing package-mode rows use `package`, `versions`, and `reason` instead. Do not convert exact reviews into package-wide exceptions.

Optional `security.requiredPackages` reads an existing integration owner rather than copying pins. Its shape is `{"format":"maven-pins-v1","file":"gradle/integrations.json"}`. That file is an object of pin rows with `project`, `versionId`, and optional `group` (default `maven.modrinth`). Every resolved package/version pair must appear in the report's `Packages`, including integrations with no reported vulnerabilities. Empty, malformed, wrong-target, or incomplete inventories refuse.

Optional `security.maintenance` contains a nonempty `steps` array of `{id, argv}` commands and an optional five-field `schedule`. The generated `security-scan.yml` calls the shared `security.yml`. `check --runner ubuntu-24.04 --profile security` runs only those inventory commands, copies the configured inventories, and retains a common check result with profile `security`. It builds no distribution files and cannot qualify release promotion. Failed commands and missing inventories fail the record; the scanner does not turn their absence into a clean scan.

## Optional mod provider delivery

Use `providers: {"enabled":false}` for GitHub-only projects. No provider page, project ID, credential, or provider wrapper is needed. Enabled projects use `profile: "mod-v1"`, with `platforms` containing `modrinth`, `curseforge`, or both. Each selected platform supplies its `projectId`; disabled platforms have no entry. `environment` is one of `client_only`, `server_only`, `client_and_server`, or `client_or_server_prefers_both`.

`dependencies` is an explicit array, including an empty array when there are none. Each row has `targets` (actual target keys or `["*"]`), `type` (`required` or `optional`), and identities for exactly the enabled platforms. Modrinth uses its project ID; CurseForge uses `{projectId, slug}`. Unknown targets, duplicate/overlapping relationships, and missing mappings refuse. A rejected relationship is never removed to make an upload succeed.

`trigger` defaults to `manual`. Set it to `published` only when GitHub publication should select provider delivery. The same setting controls published-event wrappers and the explicit dispatch needed after GitHub-token publication. Manual delivery can select an enabled platform and target independently. Generated callers pass only enabled-platform credentials; the shared entry declares them optional. Accepted IDs and public availability remain separate outcomes.

Provider planning reads the common manifest and original target/version data without executing historical code. It verifies the complete release asset selection, checksums, notes, source identity, package roles, and installable metadata before proposing uploads. Reviewed publication settings have their own source revision, separate from the original release revision. A page added later can therefore receive an unchanged GitHub release. Changed content or conflicting receipt intent refuses.

The historical `reform-v2` profile retains its original source-bound configuration, exact keys, and recovery witnesses. It is not a template for new mods. New-profile planner and recovery tests use simulated remote services; actual upload permissions, provider-specific metadata acceptance, moderation, and visibility require a separately selected live delivery.

Generated workflows carry an ownership marker. If a disabled capability leaves a shared-generated wrapper behind, both rendering and checking refuse before modifying other wrappers. Review and remove the named stale file, then render again. Unrelated caller-authored workflows are not deleted automatically.
