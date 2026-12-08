# Minecraft mod workflows

Shared GitHub Actions and Python commands for checking Minecraft mods, preparing GitHub releases from checked files, and optionally delivering them to Modrinth and CurseForge. Each mod configures its existing targets, build commands, security policy, and release approval.

## Use in a mod

Start with [adoption](docs/adoption.md). Select an inspected [tooling release](https://github.com/inherent-design/mc-mod-workflows/releases), bind its full commit in `mod-workflows.json`, and generate the small workflow wrappers. The same commands run locally and in Actions; a mod does not need a copy of the shared release scripts.

Checks retain source identities, commands, results, and artifacts. Release preparation selects successful checks for the exact main commit, compares the configured outputs, and prepares a draft without rebuilding. Provider delivery is separate: enable neither platform, Modrinth only, CurseForge only, or both. Existing matching uploads are reused; uncertain writes require reconciliation.

Product-specific native, GPU, and gameplay checks remain with the mod. This project supports mod releases; modpacks remain with empack, and datapack/resource-pack support is deferred. [Verification](docs/verification.md) distinguishes exercised behavior from remaining live delivery and visibility checks.

## Documentation and development

- [Configure or upgrade a mod](docs/adoption.md).
- [Commands, configuration, and result formats](docs/reference.md).
- [Renovate and security maintenance](docs/maintenance.md).
- [Procedure and recovery guarantees](docs/design.md).
- [Develop and test the tooling](docs/development.md).
- [Report a security issue](SECURITY.md).

For repository checks, install Python 3.13 or newer and [mise](https://mise.jdx.dev/), then run from this checkout:

```sh
mise trust
mise install
mise run check
```

These self-checks do not build a mod, launch Minecraft, create a release, or upload provider files. See [contributing](CONTRIBUTING.md) before changing shared contracts.

## License

An inherent.design project, licensed under [Apache-2.0](LICENSE). [NOTICE](NOTICE) records adapted source and third-party boundaries.
