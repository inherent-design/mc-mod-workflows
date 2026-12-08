# Maintain dependencies and security

Renovate proposes dependency changes. Trivy reports vulnerabilities and source secrets. The shared workflows run those checks and retain results; each mod owns its supported game families, integration pins, advisory decisions, and release approval.

## Dependency updates

The shared [Renovate preset](../default.json) uses Monday before 9 a.m. in `America/Los_Angeles`, at most three open PRs, no automerge, and immutable GitHub Action references. JUnit updates are grouped. Java runtime major changes remain deliberate compatibility work. Ordinary build triggers are Main pushes, pull requests, and manual dispatch; `checks.pushBranches` can override the push selection without changing the declared release branch.

Reference an inspected release of this repository in the mod's `renovate.json` `extends` array, using Renovate's `github>inherent-design/mc-mod-workflows#<reviewed-tag>` preset syntax. Replace the tag placeholder before use. Keep game/loader bounds, held game-owned libraries, and binary-ID/hash update procedures in the mod's local rules. Do not independently automate opaque version IDs and their corresponding hashes.

The preset prevents independent Renovate changes to shared-workflow references. A tooling upgrade must change `mod-workflows.json`'s full SHA and regenerate wrappers together, then run `wrappers --check` and the affected caller checks. No atomic bot updater is supplied yet. Action and scanner updates in the shared repository remain reviewed PRs with its own tests.

Configuration does not enable the Renovate GitHub App. A repository owner must grant it access to the selected repositories and complete its onboarding. Verify that the Dependency Dashboard and update PRs appear; a valid file alone does not establish an active bot. No App installation or organization permission change is performed by these workflows.

## Scheduled security

Enable security and configure its scanner/policy/inventory owners in the mod configuration. Add `security.maintenance` to generate the scheduled/manual caller. For example, this fragment belongs inside an enabled `security` object:

```json
{
  "maintenance": {
    "schedule": "0 8 * * 3",
    "steps": [
      {
        "id": "dependency-inventory",
        "argv": ["bash", "./gradlew", "--no-daemon", ":core:securityDependencies"]
      }
    ]
  }
}
```

The example selects Wednesday at 08:00 UTC. Replace the command with the mod's existing inventory task; the output must satisfy its configured inventory paths. GitHub schedules run on the default branch. Manual dispatch provides an immediate check without waiting for a schedule. The shared path prepares fresh inventories on Linux, then scans those files and the caller's source. Dependency/tool caches may be reused; an earlier scan result cannot replace the new review. It does not run the full three-platform build or publish anything.

Build-time security consumes the checked Linux inventory. Release-time security rescans the staged inventory and source before release effects. Scheduled security is a maintenance result, not release-eligible build evidence. Each path uses the same configured policy and safe secret-summary projection.

The caller scanner configuration owns severity selection; put the prior threshold there when removing action or command-line flags. The classifier evaluates the findings the scanner actually reports. It cannot assess findings filtered out before that report.

Prefer exact, expiring advisory reviews for new exceptions. Keep unresolved findings visible with their owner and review expiry. An exception is a recorded assessment, not a repaired dependency. Preserve stricter existing thresholds and required-package checks during adoption; do not weaken a policy to obtain a green result. [The reference](reference.md#security-policy-and-maintenance) defines supported policy shapes and refusal behavior.

## Review a failure

Inspect the retained check result and policy report. Command failure, incomplete inventory, a new finding, expired review, source secrets, and unavailable provider visibility are different outcomes. Fix or review the actual cause; retain earlier results. Never reset a receipt, suppress a required relationship, or retry an uncertain remote creation to make a report pass. Product-native and gameplay checks remain with the mod owner.
