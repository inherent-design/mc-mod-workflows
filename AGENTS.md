# Repository instructions

## Source and contract ownership

Build a shared procedure for Minecraft mod checks and delivery. Follow [the workflow standard](docs/design.md) and keep implemented contracts separate from rollout evidence. README owns discovery, development owns maintainer commands, adoption owns caller cutover, the reference owns inputs/results, and verification owns tested observations. Personal intents and one current task checkpoint belong in Moment, outside this repository.

Keep the main checkout at `~/production/mc/mc-mod-workflows/main`. Place new task worktrees beside `main` under `~/production/mc/mc-mod-workflows/`, using descriptive names. Preserve active work and recovery references, and verify completion before pruning finished branches or checkouts.

Prefer re:form's proven conventions unless an inspected consumer has a better fit. Consumer source is read-only until its migration is selected. Preserve native/GPU/security checks and one authoritative target source; a successful build is not native qualification. Modpacks remain with empack; datapack and resource-pack release support is deferred.

## Effects and recovery

Promote checked files without rebuilding. Preserve published assets, source identities, original receipts, partial effects, and uncertain outcomes. Never reset a receipt, remove required metadata, or repeat an uncertain upload to obtain success. Provider publication is optional per mod and per platform; enable it only when the owner selects delivery. Scope secrets to selected jobs and keep them out of plans, logs, artifacts, PR builds, and source.

Keep source events, check profiles, and release eligibility distinct. Validate the source/result envelope before running project commands, then validate actual outcomes before retaining the result. Scheduled/manual maintenance never substitutes for an exact successful origin-branch push and complete release-profile artifacts.

## Writing and interface

Use short connected paragraphs, complete sentences, sentence case, and Oxford commas. Keep Markdown prose unwrapped and repository links relative. Explain the actual task and effects before implementation detail. Versions belong in pins, contracts, compatibility, and attributable historical evidence.

Name commands and feedback for their actual effects. Keep declared, prepared, staged, uploaded, published, verified, pending, held, failed, and unknown outcomes distinct. Derive diagnostics from structured facts, retain confirmed partial writes, and put progress on stderr so stdout remains usable JSON. Preserve IDs, result fields, codes, and exit meanings when editing copy.

Finish each selected document's rewrite, source/task assessment, and revision before advancing. Update the owning fact instead of creating another release diary. Follow the selected consistency and writing guidance without importing another project's identity, authority, or unrelated product policy.

## Qualification and delivery

Run `mise run format:markdown` after Markdown edits and `mise run check` before submitting. Keep the existing source attribution on adapted tooling. For changes to the modeled release or upload guards, also run `mise run check:proofs` with the pinned local Bend/Lean tools and Node, and retain the stated model/implementation limits. Commit focused changes with `type(scope): summary`. Do not publish success-returning placeholder actions or claim consumer acceptance from sample configurations.

Follow [tooling release](docs/development.md#release-this-tooling): align version/notes, qualify the exact Main commit on all declared hosts, and promote its checked archive. Keep `provider-publications` when pruning branches. A tooling release does not authorize caller upgrades, product publication, or personal-instance changes.
