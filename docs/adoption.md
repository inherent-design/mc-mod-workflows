# Adoption

Re:form is the selected pilot; other consumer migrations remain owner-selected. Follow the contracts in [design](design.md) and qualify each rollout. Project/meta filename assumptions may change with the selected rollout; immutable published assets do not.

Follow [implementation and release readiness](implementation.md#delivery-stages) for the required exits. Prepare re:form first; other consumer releases are not a prerequisite for its pilot. A provider upload or a new product version is not a workflow smoke test.

## Order

1. Complete the shared configuration, filenames, task/result schemas, and upgrade contract against inspected mod shapes.
2. Extract re:form's working implementation, preserving old plans and receipts. Compare generated selections and meaningful metadata before changing publication wiring.
3. Adopt the shared entry points in re:form at a pinned tooling revision. Exercise provider delivery only during a selected release or safe exact-match verification.
4. Qualify the single-target and alternative multi-target consumer shapes, then their selected rollouts. Keep provider delivery disabled outside re:form.
5. Maintain one operating guide and explicit upgrades of each consumer's tooling pin.

## Planned review material

| Project                         | Review focus                                                                                            | Adoption boundary                                       |
| ------------------------------- | ------------------------------------------------------------------------------------------------------- | ------------------------------------------------------- |
| re:form                         | Proven four-target packaging, exact-source release selection, security, receipts, and provider recovery | Baseline and first shared-workflow adopter              |
| Skyweave: Compatibility Patches | Single NeoForge target, release notes, shared sources, and required native/owner checks                 | Check and GitHub release support                        |
| Lootr: Styled                   | Four targets, alternate names/staging, immutable artifacts, and native UI qualification                 | Check and GitHub release support                        |
| Moxy                            | Fabric/NeoForge renderer, platform packaging, GPU qualification, and current product readiness          | Review first; a shared build must not certify rendering |
| Cooking: The Book               | Single-target packaging, owned preferences/workflow tests, and recipe/interaction qualification         | Review first; preserve its owner and native checks      |

Find the actual maintained branch/worktree and dirty state before relying on a checkout. Review or sample configuration does not establish acceptance. Coordinate filename changes with consumers that reference them. Do not change an installed instance or provider project as a side effect of source adoption.

Targets must resolve before project checks. If an existing build embeds them in executable build code, extract one data owner consumed by both the build and workflow rather than adding a second handwritten matrix.

## Configure a mod

Create `mod-workflows.json` from the [configuration schema and command reference](reference.md), binding the mod's existing target, version, task, and security owners. Select an inspected full commit from a published tooling release. Check out that commit separately from the mod, then validate and generate its wrappers:

```sh
PYTHONPATH="/path/to/tooling" python3 -m mc_mod_workflows --root "/path/to/mod" validate
PYTHONPATH="/path/to/tooling" python3 -m mc_mod_workflows --root "/path/to/mod" wrappers
PYTHONPATH="/path/to/tooling" python3 -m mc_mod_workflows --root "/path/to/mod" wrappers --check
```

Replace both example paths with your checkout paths. Validation reads configuration; wrapper generation writes the caller's workflow files. Review those files before committing. These commands do not build the mod or publish anything. Bind Windows commands to the native build wrapper rather than assuming `bash` selects a configured Windows environment. Start with providers disabled unless their rollout is selected.

## Per-project checklist

- Identify the authoritative target/pin source and exact installable/remapped outputs.
- Bind common tasks and record the current required checks, including product-specific native/GPU gates.
- Generate the release manifest from inspected files, not handwritten copies of target facts.
- Compare old/new asset selection, notes/channel, and meaningful metadata. Preserve historic receipt keys and IDs.
- Add a full-SHA shared-workflow reference, with only selected capabilities and secrets.
- Run required and affected checks; report omissions and failure/recovery outcomes.
- Update filename assumptions, download references, locks, and metadata in the relevant owner-selected repositories.
- Exercise the selected real release path and hand off exact identities. Do not manufacture a product release for a dry run.
