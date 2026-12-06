# Verification

## Current coverage

The bootstrap provides repository documentation checks and a Linux Check workflow. Initial source `3cc805e` passed the local checks and [hosted Check](https://github.com/inherent-design/mc-mod-workflows/actions/runs/47633611397). The [Check history](https://github.com/inherent-design/mc-mod-workflows/actions/workflows/check.yml) records later source-bound executions. Reusable mod workflows, configuration/result schemas, provider extraction, and consumer adoption remain unimplemented.

| Check                                | Observed result                                                     |
| ------------------------------------ | ------------------------------------------------------------------- |
| Markdown formatting and inline links | Pass; nine documents and 25 local links                             |
| Offline checker regression tests     | Nine passed on local Python 3.15.2 and hosted Python 3.13           |
| Workflow syntax                      | actionlint passed locally and in the hosted Check                   |
| Product or consumer execution        | Not selected; no mod build, native run, release, or provider upload |

The current checker verifies inline relative Markdown destinations and heading anchors without reading outside the repository. Regression fixtures cover valid links, missing paths/headings, duplicate heading slugs, excluded generated trees, and an escaping destination. It does not validate all CommonMark constructs, external websites, rendered layout, or the meaning of prose.

## Baseline evidence

re:form's public release [v0.6.2](https://github.com/inherent-design/reform/releases/tag/v0.6.2) is the exercised starting point. Product source `876351dc0862d9e6770e762e901b1434cc7d757d` and final maintenance source `3200a2103edbf363247d904a0c0c77f5aadecbd4` record its four-target checks, same-artifact GitHub promotion, and original provider-ID recovery. That is re:form's qualification, not execution of this repository's future shared workflows.

Metadata review sampled playground `d7a1c99`, cfgate/cfgate `836f4db`, empack `0b4462e`, and Create: Skyweave `f5f68721c3d6c9504b9b03fabc52d7f8a7795fb1`. Useful conventions were concise identity/indexing, clear documentation roles, pinned tasks, focused ignore rules, and explicit result/uncertainty semantics. Several local samples had uncommitted work; they were read-only observations and were not copied as released evidence. Create: Skyweave was inspected remotely; the local Skyweave mod is a different project.

Consumer release-shape review inspected Compat main `5ac38042` and Styled main `fd83613e`, with Moxy and Cookery Stock-Aid's active working material used only to identify future qualification needs. No consumer source, pin, artifact, or instance was changed.

## Future acceptance

Shared workflow implementation needs schema/configuration negative cases, exact-source and artifact selection, remapping/packaging controls, receipt migration and conflict controls, secret boundaries, and meaningful partial/unknown recovery tests. Real acceptance must identify the source, tooling revision, artifact hashes, commands, actual provider IDs where selected, and qualification limits.

Simulated uploads do not establish live permissions or moderation. Sample configs do not establish adoption. A build pass does not establish native/GPU behavior. [Adoption](adoption.md) defines the staged rollout.
