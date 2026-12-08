# Contributing

Read the [procedure](docs/design.md), [code owners](docs/implementation.md), and [development commands](docs/development.md) before changing a shared contract.

## Make and check a change

Use a focused branch from `main`. Run `mise install`, make the change, format Markdown with `mise run format:markdown`, and run `mise run check`. Keep prose unwrapped and update the document that owns the affected behavior. Changes to modeled release/upload guards also require the [decision checks](docs/development.md#check-decision-models).

Test meaningful success and failure boundaries. Preserve source identities, required metadata, confirmed partial effects, and uncertainty. Use simulated services for publication tests unless a live operation is explicitly selected. Ordinary fixtures must not use personal worlds, installed clients, or real provider uploads.

Consumer code is review material until its owner selects adoption. Record the source revision and actual target shape informing a change. Preserve unrelated work, and coordinate ownership before editing another repository. A dirty checkout may inform design but is not a reproducible release baseline.

## Submit

Use conventional commits, such as `fix(receipts): retain published release after dispatch failure`. Describe the problem, resulting behavior, checks, and limits. Keep full-SHA workflow pins and generated wrappers coherent. Tool versions belong in their owning configuration. Do not commit credentials, run trees, generated caches, or consumer artifacts.

Contributions use [Apache-2.0](LICENSE). Preserve source notices and attribution. Report vulnerabilities through [security reporting](SECURITY.md).
