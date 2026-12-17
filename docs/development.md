# Development

## Setup

Use Python 3.13 or newer and mise. Review the checkout's instructions and unrelated changes, then install the pinned tools and run the repository checks:

```sh
mise trust
mise install
mise run check
```

Trust permits the inspected mise configuration to run; installation may download the pinned tools and Markdown plugin. The checker and regression suite use the Python standard library. Self-checks need no mod build, Java installation, provider token, or Minecraft instance.

## Commands

| Command                    | Effect                                                                       |
| -------------------------- | ---------------------------------------------------------------------------- |
| `mise run check`           | Run documentation, checker tests, and workflow syntax checks                 |
| `mise run check:docs`      | Check Markdown formatting and inline local link destinations/headings        |
| `mise run format:markdown` | Rewrite Markdown formatting                                                  |
| `mise run test`            | Run local contract, file/process, selection, and simulated recovery fixtures |
| `mise run check:ci`        | Validate workflow syntax with actionlint                                     |

Run `python3 tools/check_docs.py` to check local destinations without installing formatting tools. It reads repository Markdown and reports missing files, missing headings, or destinations outside the repository. It does not fetch external links or prove API examples, prose accuracy, rendered layout, or full CommonMark parsing.

The hosted Check workflow runs the same checks on Linux, Windows, and Intel macOS with Python 3.13. Local checks on another interpreter do not establish a separate Windows or macOS qualification. Reusable mod entries call the same Python implementation described in [the command reference](reference.md). Hosted fixture and consumer runs have their own recorded scope.

Use `python3 -m mc_mod_workflows --help` and a command's `--help` to inspect its inputs without loading a caller configuration. Operational JSON belongs on stdout; progress and project-command output go to stderr. Preserve command exits and partial results when revising help or diagnostics.

## Change boundaries

Trace a change through its schema, command, workflow, retained result, and consumer. Update the owning [contract](design.md) and implementation with meaningful positive and negative cases. For event handling, exercise the actual scheduled/manual source envelope as well as the local path, and verify that preparation cannot become release evidence. Use process/file fixtures for these boundaries; source inspection alone does not establish hosted behavior.

Use [adoption](adoption.md) for caller migration and upgrades. New consumer references are inspected data until their owner selects migration. A generated sample is not evidence that a product's release works.

## Release this tooling

1. Select an unused stable version in `VERSION` and `mc_mod_workflows/__init__.py`. Write the selected release's notes in `RELEASE_NOTES.md`; earlier published assets retain their original notes.
2. Run repository checks and the affected decision checks below. Commit and push the inspected Main source, then inspect all three hosted jobs. Linux retains the exact source archive and `tooling-check.json`.
3. Tag that successful commit with the matching `v<version>` and push the tag under release authorization. `tooling-release.yml` selects the eligible Main check and promotes its source archive without rebuilding it.
4. Verify the public source ZIP, manifest, and both checksum sets. Compare the source and checked artifact identities, inspect the release result, and record actual outcomes in [verification](verification.md).

Tooling publication does not adopt a new pin in callers or release their mods. Keep the operational `provider-publications` branch: its GitHub release receipts preserve partial uploads and uncertain outcomes. Inspect those receipts before resuming an interrupted promotion.

## Check decision models

For changes to release-source eligibility, upload-entry guards, or provider triggering, run `mise run check:proofs` in addition to the ordinary tests. Supply the [pinned](../proofs/toolchain.json) Bend and Lean executables through `BEND_BIN` and `LEAN_BIN`, or put them on `PATH`. Node is required to evaluate the compiled Bend model. These are development tools, not mod/runtime dependencies; the ordinary Python suite does not require their installation.

The command checks Bend laws through its kernel, checks the Lean theorems, compiles Bend to JavaScript, and compares its finite Boolean decisions against the actual Python gates with simulated services. It also requires refusal of a deliberately broken uncertain-upload guard and a deliberately wrong implementation adapter. Each attempt retains vectors, source hashes, tool versions, and a receipt under `build/proofs/`. Failures remain available. Inspect the receipt's scope; these checks do not certify Actions execution or remote durability.
