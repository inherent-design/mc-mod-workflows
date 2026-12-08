# Implementation

The Python package owns the shared behavior. Reusable Actions entries call it with a caller checkout and a separate, pinned tooling checkout. Generated caller wrappers contain configuration and triggers, not a second implementation.

## Public entry points

| Entry           | Responsibility                                                                                    | Credentials                                  |
| --------------- | ------------------------------------------------------------------------------------------------- | -------------------------------------------- |
| `build.yml`     | Run configured checks, retain distributions and diagnostics, and scan the Linux inventory         | Read-only; no publishing tokens              |
| `security.yml`  | Prepare fresh inventories and scan dependencies/source without packaging                          | Read-only; no publishing tokens              |
| `release.yml`   | Select exact checks, stage files, scan, and prepare/reconcile the configured draft or publication | Writes only for selected release effects     |
| `providers.yml` | Plan, preflight, publish, reconcile, or verify existing release files                             | Only enabled provider and receipt operations |

`check.yml` tests this repository; `tooling-release.yml` promotes this project's checked source archive. Neither is a mod-build placeholder. The [reference](reference.md) defines the locally callable equivalents.

## Code and data owners

| Owner                                                    | Responsibility                                                               |
| -------------------------------------------------------- | ---------------------------------------------------------------------------- |
| `schemas/`, `contracts.py`, `project.py`                 | Configuration/result validation, target adapters, and source inputs          |
| `wrappers.py`                                            | Caller triggers, literal pinned workflow references, and managed-file checks |
| `checking.py`                                            | Commands, inventories, diagnostics, and check results                        |
| `security.py`, `actions/security-scan`                   | Policy review and sanitized summaries; scanner execution from caller context |
| `releasing.py`, `github_release.py`                      | Exact check selection, archive staging, notes, and durable GitHub delivery   |
| `mod_providers.py`, `provider_commands.py`, `providers/` | Provider planning, transport, receipts, reconciliation, and verification     |
| `default.json`                                           | Shared Renovate defaults                                                     |
| `proofs/`, `tools/check_proofs.py`                       | Scoped decision laws and implementation conformance checks                   |

Configuration references the mod's existing version, target, dependency, and security owners. Validators reject unsupported formats, unknown fields, conflicting identities, and escaping paths before work. Historical release scripts are data, not executable inputs to release preparation.

## Execution identity and permissions

Reusable workflows execute in the caller context. Keep caller and tooling directories separate, record both revisions, and require the literal reusable-workflow reference and tooling checkout to match `tooling.sha`. Mutable `main` is not a publication-code pin.

Pass only named credentials to jobs that need them. PR/build jobs do not receive provider tokens. Each lane has one concurrency owner; publication and receipt operations must not cancel entered writes. Product-native qualification remains an independent mod obligation.

## Result boundaries

[Check](../schemas/check-result.schema.json), [release-manifest](../schemas/release-manifest.schema.json), [release-result](../schemas/release-result.schema.json), and [provider-result](../schemas/provider-result.schema.json) schemas define machine records. Commands retain actual per-step outcomes and omissions. Local results have no invented GitHub run IDs. Cancellation may prevent a terminal record; missing evidence remains incomplete.

Human diagnostics use those same observed effects. Logs go to stderr, and successful command stdout contains JSON. If GitHub publication succeeds but provider dispatch is unconfirmed, the failure retains the published release identity; dispatch failure does not undo publication.

## Delivery stages

Adoption progresses through configuration validation, actual caller checks, hosted artifact qualification, stage-only comparison, and a selected live release. Each establishes a different boundary. Tooling can be ready before a mod is released, and other consumers do not need to release first. See [adoption](adoption.md) for the procedure and [verification](verification.md) for completed observations.

The `reform-v2` provider profile preserves original plans, receipt keys, and source-bound recovery for historical releases. New mods use `mod-v1`. A new-format release missing its common manifest refuses instead of silently downgrading to a historical profile.
