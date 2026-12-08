# Verification

## Current coverage

The bootstrap provides repository documentation checks and a Linux Check workflow. Initial source `3cc805e` passed the local checks and [hosted Check](https://github.com/inherent-design/mc-mod-workflows/actions/runs/47633611397). The [Check history](https://github.com/inherent-design/mc-mod-workflows/actions/workflows/check.yml) records later source-bound executions. Reusable mod workflows, configuration/result schemas, provider extraction, and consumer adoption remain unimplemented.

| Check                                | Observed result                                                     |
| ------------------------------------ | ------------------------------------------------------------------- |
| Markdown formatting and inline links | Pass; ten documents and 32 local links                              |
| Offline checker regression tests     | Nine passed on local Python 3.15.2 and hosted Python 3.13           |
| Workflow syntax                      | actionlint passed locally and in the hosted Check                   |
| Product or consumer execution        | Not selected; no mod build, native run, release, or provider upload |

The current checker verifies inline relative Markdown destinations and heading anchors without reading outside the repository. Regression fixtures cover valid links, missing paths/headings, duplicate heading slugs, excluded generated trees, and an escaping destination. It does not validate all CommonMark constructs, external websites, rendered layout, or the meaning of prose.

## Baseline evidence

re:form's public release [v0.6.2](https://github.com/inherent-design/reform/releases/tag/v0.6.2) is the exercised starting point. Product source `876351dc0862d9e6770e762e901b1434cc7d757d` and final maintenance source `3200a2103edbf363247d904a0c0c77f5aadecbd4` record its four-target checks, same-artifact GitHub promotion, and original provider-ID recovery. That is re:form's qualification, not execution of this repository's future shared workflows.

Metadata review sampled playground `d7a1c99`, cfgate/cfgate `836f4db`, empack `0b4462e`, and Create: Skyweave `f5f68721c3d6c9504b9b03fabc52d7f8a7795fb1`. Useful conventions were concise identity/indexing, clear documentation roles, pinned tasks, focused ignore rules, and explicit result/uncertainty semantics. Several local samples had uncommitted work; they were read-only observations and were not copied as released evidence. Create: Skyweave was inspected remotely; the local Skyweave mod is a different project.

Consumer release-shape review inspected Compat main `5ac38042` and Styled main `fd83613e`, with Moxy and Cookery Stock-Aid's active working material used only to identify future qualification needs. No consumer source, pin, artifact, or instance was changed.

## Release-readiness review

A later read-only review inspected re:form main `3200a210` and development source `da5b5b3a`, Compat `e41a1d3b`, Cooking: The Book `c7e1114a`, and the current workflow files in Styled `fd83613e` and Moxy `fffdc57d`. Styled and Moxy had unrelated work in progress; the observations describe those inspected files, not a new qualification of either product.

- re:form retains three-OS exact-source promotion, separate security inventories, drafts, and provider receipts. Its development workflow additionally retains failed XML and migration-process diagnostics. Common check/release manifests and result records are not emitted yet.
- Compat's selector pins immutable artifact IDs and checks run-attempt stability, useful controls to adopt in the shared implementation. Its release script creates a draft and then publishes it; re:form and Cooking leave a draft for inspection. That policy difference must be configured explicitly.
- Styled retains distributions and security inventories for three days and uses separate proof checks. Its inspected release script still names the old GitHub owner and requests GitHub-generated notes. Rollout must reconcile repository identity, retention, notes generation, and its product checks rather than copying those assumptions.
- Cooking uses one NeoForge product, three-OS comparison, and a draft release. Moxy currently checks two loader products with an optional lock-maintenance path, without a release workflow. Neither shape should inherit unrelated re:form inputs or native-rendering claims.

The review produced the [implementation and readiness plan](implementation.md). It did not run a mod build, migrate a consumer, modify CI triggers, upload a provider file, or publish a release. Shared workflow execution and live rollout remain unqualified.

An existing re:form main [Check run](https://github.com/inherent-design/reform/actions/runs/47623748810) at `3200a210`, attempt one, completed successfully in 5 minutes 52 seconds from run start to its final update. Reported job intervals were Linux 2 minutes 28 seconds, Windows 3 minutes 19 seconds, macOS 5 minutes 15 seconds, docs sixteen seconds, and the following security scan thirty seconds. This is one historical baseline, not a timing promise for the larger development branch or the unimplemented shared workflows.

## Future acceptance

Shared workflow implementation needs schema/configuration negative cases, exact-source and artifact selection, remapping/packaging controls, receipt migration and conflict controls, secret boundaries, and meaningful partial/unknown recovery tests. Real acceptance must identify the source, tooling revision, artifact hashes, commands, actual provider IDs where selected, and qualification limits.

Simulated uploads do not establish live permissions or moderation. Sample configs do not establish adoption. A build pass does not establish native/GPU behavior. [Adoption](adoption.md) defines the staged rollout.
