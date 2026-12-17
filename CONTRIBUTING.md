# Contributing

Trace the affected task through the [workflow standard](docs/design.md), [code owners](docs/implementation.md), and [development commands](docs/development.md). Preserve the caller's native checks, security policy, and exact release inputs while changing the shared owner of the problem.

## Make and check a change

Start from current `main` and inspect unrelated changes before editing. Use a focused branch or adjacent worktree when isolation is useful; [repository instructions](AGENTS.md) give its placement. Install tools with `mise install`, format Markdown with `mise run format:markdown`, and run `mise run check`. Changes to modeled release/upload guards also need the [decision checks](docs/development.md#check-decision-models).

Reproduce a bug before the correction where practical, then exercise the corrected path and relevant refusals. Test real command/result boundaries, including hosted source events when affected; do not weaken assertions to obtain a pass. Publication fixtures use simulated services unless a live operation is explicitly selected. Personal worlds, installed clients, and real provider uploads are outside ordinary tests.

Consumer code is review material until its owner selects adoption. Record the source revision and actual target shape informing a change. Preserve unrelated work, and coordinate ownership before editing another repository. A dirty checkout may inform design but is not a reproducible release baseline.

## Submit

Use Conventional Commits, such as `fix(receipts): retain published release after dispatch failure`. Describe the problem, resulting behavior, actual checks, and limits. Review the combined source/docs/schema diff and keep full-SHA pins and generated wrappers coherent. Tool versions stay in their owning configuration; credentials, run trees, caches, and consumer artifacts stay out of Git.

Contributions use [Apache-2.0](LICENSE). Preserve source notices and attribution. Report vulnerabilities through [security reporting](SECURITY.md).
