# Development

## Setup

Use Python 3.13 or newer and mise. `mise.toml` pins dprint and actionlint. From the repository root:

```sh
mise trust
mise install
mise run check
```

Trust permits the inspected local mise configuration to run. Installing tools may download the pinned executables and Markdown plugin. The Python checker and regression tests use only the standard library. No mod build, Java installation, provider token, or Minecraft instance is required.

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

## Change boundaries

Implement the next contract in [design](design.md), with meaningful positive and negative cases. Keep config, generated facts, receipts, and human summaries separate. Do not implement consumer-specific paths in shared code or copy another project's release diary into this repository.

Use [adoption](adoption.md) for the rollout order. New consumer references are inspected data until their owner selects migration. A generated sample is not evidence that a product's release works.
