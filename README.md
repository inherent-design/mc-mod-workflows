# Minecraft mod workflows

Shared build and release procedures for Minecraft mods, with consistent artifact names, release metadata, and results. Each mod keeps its own targets, product checks, release decisions, and credentials.

## Status

This repository is bootstrapped. Documentation checks, Markdown formatting, workflow validation, and a hosted Check workflow are available. Reusable mod build, release, and provider workflows are planned; no mod has adopted them yet.

The design starts from re:form's exercised release procedure. Provider delivery is initially scoped to re:form. Modpacks remain with empack; datapacks and resource packs are deferred.

## Develop

Install Python 3.13 or newer and [mise](https://mise.jdx.dev/), then run from the repository root:

```sh
mise trust
mise install
mise run check
```

These checks inspect this repository. They do not build a mod, launch Minecraft, create a release, or contact a mod provider. [Development](docs/development.md) describes the individual commands and their limits.

## Read the design

- [Workflow standard](docs/design.md): build, qualification, release, artifact names, and recovery contracts.
- [Implementation and release readiness](docs/implementation.md): missing contracts and acceptance before adoption.
- [Adoption](docs/adoption.md): staged extraction and consumer review.
- [Verification](docs/verification.md): executed checks and remaining qualification.
- [Contributing](CONTRIBUTING.md) and [security reporting](SECURITY.md).

## License

An inherent.design project by inherent.design contributors, licensed under [Apache-2.0](LICENSE). [NOTICE](NOTICE) records reused source and third-party boundaries.
