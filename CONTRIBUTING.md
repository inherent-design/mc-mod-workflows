# Contributing

Start with the [workflow standard](docs/design.md) and [adoption stages](docs/adoption.md). The current repository checks are documented in [development](docs/development.md). Reusable mod workflows are not available yet.

## Make a change

Use a focused branch from `main`. Run `mise install`, make the change, then run `mise run check`. Format Markdown with `mise run format:markdown`; keep prose unwrapped. Update the document that owns the affected contract and check examples against implemented commands.

For behavior changes, test the meaningful failure boundary as well as success. Preserve identities, required metadata, confirmed partial effects, and uncertainty. Use local fixtures for publication tests unless a live operation is explicitly selected. Never use personal worlds, installed clients, or real provider uploads as an ordinary unit fixture.

Consumer source is review material until adoption is selected. Record which revision and actual target shape informed a change. A dirty checkout may supply observations, but it is not a reproducible released baseline. Preserve unrelated work and coordinate ownership before changing another repository.

## Submit

Use conventional commits such as `docs(design): define release result fields` or `fix(receipts): preserve an accepted provider ID`. Describe the concrete problem, resulting behavior, actual checks, and limitations. Workflow references use inspected full commit SHAs; tool versions belong in `mise.toml`. Do not add run trees, credentials, generated caches, or copied consumer artifacts to Git.

Contributions use [Apache-2.0](LICENSE). Preserve relevant copyright and third-party notices when adapting source. Report security issues through the private route in [SECURITY.md](SECURITY.md).
