# Minecraft mod workflows

Shared build and release procedures for Minecraft mods, with consistent artifact names, release metadata, and results. Each mod keeps its own targets, product checks, release decisions, and credentials.

## Status

Reusable mod checks, GitHub release preparation, and optional provider delivery share locally callable Python tooling and versioned configuration/results. Use an inspected commit from the [published tooling](https://github.com/inherent-design/mc-mod-workflows/releases) as the configuration pin. See [verification](docs/verification.md) for source-bound qualification and adoption coverage.

The design starts from re:form's exercised release procedure. Provider publishing is a separate, optional workflow: enable neither platform, Modrinth, CurseForge, or both. Modpacks remain with empack; datapacks and resource packs are deferred.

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
- [Implementation and release readiness](docs/implementation.md): implementation boundaries and acceptance before adoption.
- [Configuration and commands](docs/reference.md): schemas, local commands, records, and recovery.
- [Adoption](docs/adoption.md): staged extraction and consumer review.
- [Maintenance](docs/maintenance.md): Renovate, Trivy, schedules, and explicit upgrades.
- [Verification](docs/verification.md): executed checks and remaining qualification.
- [Contributing](CONTRIBUTING.md) and [security reporting](SECURITY.md).

## License

An inherent.design project by inherent.design contributors, licensed under [Apache-2.0](LICENSE). [NOTICE](NOTICE) records reused source and third-party boundaries.
