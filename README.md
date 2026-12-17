# Minecraft mod workflows

Check Minecraft mods, prepare GitHub releases from checked files, and optionally deliver them to Modrinth and CurseForge. The shared GitHub Actions and Python commands use each mod's declared targets, build commands, security policy, and release approval.

## Use in a mod

Start with [adoption](docs/adoption.md): identify the mod's existing build and delivery owners, select an inspected [tooling release](https://github.com/inherent-design/mc-mod-workflows/releases), and bind its full commit in `mod-workflows.json`. Generate the thin workflow wrappers and check their diff. Local commands and Actions use the same implementation.

Choose the procedure needed for the task:

| Task                                         | Result                                                                                                         |
| -------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| Check a source revision                      | Retain actual commands, results, inventories, and canonical artifacts                                          |
| Run scheduled or manual security maintenance | Prepare fresh inventories and scan them with the caller's policy, without packaging the mod                    |
| Prepare a GitHub release                     | Select successful Main push checks for the exact commit, compare outputs, and stage a draft without rebuilding |
| Deliver an existing public release           | Upload inspected files to either provider or both, retaining identities and uncertain outcomes                 |

Providers start disabled. Enable Modrinth, CurseForge, or both only when delivery is selected. Matching uploads are reused; an uncertain write requires reconciliation before another upload. Product-specific native, GPU, and gameplay qualification stays with the mod. Modpacks remain with empack; datapack and resource-pack support is deferred. [Verification](docs/verification.md) records the exercised boundaries and remaining limits.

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
