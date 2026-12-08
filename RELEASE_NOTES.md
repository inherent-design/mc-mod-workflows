# Minecraft mod workflows

Configure shared checks, GitHub release preparation, and optional Modrinth/CurseForge delivery through one tooling pin and generated wrappers. Existing checked files are promoted without rebuilding, with original receipt identities and uncertain effects preserved.

This release adds inventory-only scheduled/manual security, configurable push branches, exact advisory reviews with UTC expiry, optional required-package checks, a shared Renovate preset, and explicit provider selection for mods. Existing stricter caller policies remain intact; scanner configuration owns severity filtering.

Disabled capabilities refuse stale shared-generated wrappers. Invalid security policies refuse before inventory work. Failed provider-workflow dispatch retains the already published GitHub release in its diagnostic and terminal record.

[Adoption](docs/adoption.md) explains clean replacement and upgrades. [Verification](docs/verification.md) separates local/hosted coverage, finite Bend/Lean checks, and remaining live provider limits. Native qualification and release approval remain with each mod.
