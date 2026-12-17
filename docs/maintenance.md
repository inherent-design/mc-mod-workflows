# Maintain dependencies and security

Use Renovate to propose dependency updates and Trivy to scan fresh dependency inventories and source secrets. Shared workflows retain the observations; each mod chooses its supported game families, integration pins, advisory decisions, and release approval.

## Dependency updates

The shared [Renovate preset](../default.json) limits ordinary proposals to Monday before 9 a.m. in `America/Los_Angeles`, with at most three open PRs and no automerge. GitHub Action references stay pinned to full digests. JUnit updates are grouped; Java runtime major changes remain deliberate compatibility work.

Reference an inspected release of this repository in the mod's `renovate.json` `extends` array, using Renovate's `github>inherent-design/mc-mod-workflows#<reviewed-tag>` preset syntax. Replace the tag placeholder before use. Keep game/loader bounds, held game-owned libraries, and binary-ID/hash update procedures in the mod's local rules. Do not independently automate opaque version IDs and their corresponding hashes.

The preset prevents independent Renovate changes to shared-workflow references. Upgrade the one full SHA in `mod-workflows.json`, regenerate wrappers from that exact tooling checkout, and run `wrappers --check` plus affected caller checks. [Adoption](adoption.md#upgrade-a-pin) describes that procedure. Action and scanner changes still need review and tests; a bot proposal is not compatibility evidence.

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

The example selects Wednesday at 08:00 UTC. Replace the command with the mod's existing inventory task; its output must satisfy the configured inventory paths. GitHub schedules use the default branch. Manual dispatch runs the same procedure without waiting for the next scheduled event.

The shared entry runs `check --profile security` on Linux, retaining the actual `schedule` or `workflow_dispatch` event, command exits, and fresh inventories without packaging the mod. It then scans those inventories and the caller's source. Dependency and tool caches may be reused; a previous scan result cannot replace the new review.

Successful maintenance does not qualify a release. Promotion requires successful Main **push** checks for the exact commit, the `release` profile, and its complete artifact set. Ordinary builds default to Main pushes, PRs, and manual dispatch; `checks.pushBranches` changes push selection without changing the eligible release branch. Build-time security reviews the checked Linux inventory, while release-time security rescans selected inventories and source before publication effects.

The caller scanner configuration owns severity selection; put the prior threshold there when removing action or command-line flags. The classifier evaluates the findings the scanner actually reports. It cannot assess findings filtered out before that report.

Prefer exact, expiring advisory reviews for new exceptions. Keep unresolved findings visible with their owner and review expiry. An exception is a recorded assessment, not a repaired dependency. Preserve stricter existing thresholds and required-package checks during adoption; do not weaken a policy to obtain a green result. [The reference](reference.md#security-policy-and-maintenance) defines supported policy shapes and refusal behavior.

## Review a failure

Start with the failed step, its actual command exit, and retained reports. Inventory preparation, result validation, scanner execution, and policy review are separate stages: an earlier failure establishes no clean scan or vulnerability finding. Command failure, incomplete inventory, a new finding, expired review, and source secrets need different corrections.

Fix or review the observed cause and retain the failed attempt. Unsupported source events refuse before project commands run. Publication recovery remains separate: inspect its durable receipt and reconcile an uncertain write before another upload. Product-native and gameplay checks stay with the mod owner.
