# Repository instructions

Build a shared procedure for Minecraft mods. Follow the current contracts in [design](docs/design.md) and keep implemented behavior separate from unqualified rollout claims. The README owns discovery, development owns commands, adoption owns rollout, and verification owns tested observations. Personal intents and checkpoints belong in Moment, outside this repository.

Keep the main checkout at `~/production/mc/mc-mod-workflows/main`. Place new task worktrees beside `main` under `~/production/mc/mc-mod-workflows/`, using descriptive names. Preserve active work and recovery references, and verify completion before pruning finished branches or checkouts.

Prefer re:form's proven conventions unless an inspected consumer has a better fit. Review consumer source read-only until its migration is selected. Preserve product-specific native/GPU/security checks and one authoritative target source. A successful build is not native qualification. Modpacks, datapacks, and resource packs are outside the initial implementation.

Promote checked files without rebuilding. Preserve published assets, source identities, original receipts, partial effects, and uncertain outcomes. Never reset a receipt, remove required metadata, or repeat an uncertain upload to obtain success. Provider publication is optional per mod and per platform; enable it only when the owner selects delivery. Scope secrets to selected jobs and keep them out of plans, logs, artifacts, PR builds, and source.

Keep Markdown prose unwrapped, use relative repository links, and describe effects in plain language. Keep versions for pins, contracts, compatibility, and historical observations. Update the owner of a fact instead of creating another release diary. Follow the project documentation rewrite guidance supplied with the task; do not import another project's identity or unrelated operating rules.

Run `mise run format:markdown` after Markdown edits and `mise run check` before submitting. Keep the existing source attribution on adapted tooling. For changes to the modeled release or upload guards, also run `mise run check:proofs` with the pinned local Bend/Lean tools and Node, and retain the stated model/implementation limits. Commit focused changes with `type(scope): summary`. Do not publish success-returning placeholder actions or claim consumer acceptance from sample configurations.
