# Implementation

Use this map to change the existing owner of a workflow fact. Reusable Actions call the Python package with separate caller and pinned tooling checkouts. Generated wrappers declare caller triggers and inputs; they do not carry another implementation.

## Public entry points

| Entry           | Responsibility                                                                                    | Credentials                                  |
| --------------- | ------------------------------------------------------------------------------------------------- | -------------------------------------------- |
| `build.yml`     | Run configured checks, retain distributions and diagnostics, and scan the Linux inventory         | Read-only; no publishing tokens              |
| `security.yml`  | Prepare fresh inventories and scan dependencies/source without packaging                          | Read-only; no publishing tokens              |
| `release.yml`   | Select exact checks, stage files, scan, and prepare/reconcile the configured draft or publication | Writes only for selected release effects     |
| `providers.yml` | Plan, preflight, publish, reconcile, or verify existing release files                             | Only enabled provider and receipt operations |

`check.yml` tests this repository; `tooling-release.yml` promotes this project's checked source archive. Neither is a mod-build placeholder. The [reference](reference.md) defines the locally callable equivalents.

## Code and data owners

| Owner                                                    | Responsibility                                                                 |
| -------------------------------------------------------- | ------------------------------------------------------------------------------ |
| `schemas/`, `contracts.py`, `project.py`                 | Configuration/result validation, target adapters, and source inputs            |
| `__main__.py`                                            | Command help, argument dispatch, JSON/exit reporting, and effect orchestration |
| `wrappers.py`                                            | Caller triggers, literal pinned workflow references, and managed-file checks   |
| `checking.py`                                            | Commands, inventories, diagnostics, and check results                          |
| `security.py`, `actions/security-scan`                   | Policy review and sanitized summaries; scanner execution from caller context   |
| `releasing.py`, `github_release.py`                      | Exact check selection, archive staging, notes, and durable GitHub delivery     |
| `mod_providers.py`, `provider_commands.py`, `providers/` | Provider planning, transport, receipts, reconciliation, and verification       |
| `default.json`                                           | Shared Renovate defaults                                                       |
| `proofs/`, `tools/check_proofs.py`                       | Scoped decision laws and implementation conformance checks                     |

Configuration references the mod's existing version, target, dependency, and security owners. Validate formats, paths, identities, and the source envelope before invoking project commands; validate actual outcomes again before retaining the final result. Historical release configuration is inspected data, not permission to execute that release's scripts.

## Execution identity and permissions

Reusable workflows execute in the caller context. Keep caller and tooling directories separate, record both revisions, and require the literal reusable-workflow reference and tooling checkout to match `tooling.sha`. Mutable `main` is not a publication-code pin.

Pass only named credentials to jobs that need them. PR/build jobs do not receive provider tokens. Each lane has one concurrency owner; publication and receipt operations must not cancel entered writes. Product-native qualification remains an independent mod obligation.

## Result boundaries

[Check](../schemas/check-result.schema.json), [release-manifest](../schemas/release-manifest.schema.json), [release-result](../schemas/release-result.schema.json), and [provider-result](../schemas/provider-result.schema.json) schemas define machine records. Retain actual per-step outcomes, omissions, and source events. Local results have no invented GitHub run IDs; scheduled security results remain distinct from release-qualified push checks. Cancellation may prevent a terminal record, so missing evidence stays incomplete.

Human diagnostics use those same observed effects. Logs go to stderr, and successful command stdout contains JSON. If GitHub publication succeeds but provider dispatch is unconfirmed, the failure retains the published release identity; dispatch failure does not undo publication.

## Delivery stages

Qualify adoption through configuration validation, actual caller commands, hosted artifact checks, and stage-only comparison before a selected live release. Each establishes a different boundary; none requires manufacturing a mod release or waiting for unrelated consumers. [Adoption](adoption.md) owns the procedure, while [verification](verification.md) records completed observations.

The `re-form-v2` provider profile preserves original plans, receipt keys, and source-bound recovery for historical releases. New mods use `mod-v1`. A new-format release missing its common manifest refuses instead of silently downgrading to a historical profile.
