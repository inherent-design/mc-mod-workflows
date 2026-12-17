# Scheduled security and maintainer guidance

Scheduled security now retains its actual `schedule` source event after inventory preparation. The previous result schema rejected that event after the commands succeeded, preventing the scanner stage from running. Manual and local preparation keep their existing behavior. Unsupported source contexts refuse before project commands or attempt directories are created.

Maintenance remains ineligible for release promotion. Exact origin-branch push checks, the release profile, complete artifacts, immutable source/tooling identities, and fresh security review remain required. Publication and provider receipt formats, accepted IDs, partial effects, and uncertain-write recovery are unchanged.

The project guidance now follows caller adoption, maintenance, development, and delivery as distinct tasks. Command help describes actual effects and existing options. This repository also adopts its reviewed shared Renovate preset, retaining the Monday Los Angeles window, three open PRs, and no automerge.

Upgrade the one full tooling SHA and regenerate caller wrappers together. The format-1 check-result contract additionally admits `schedule`; strict downstream readers inspecting maintenance results must recognize it. [Adoption](docs/adoption.md), [maintenance](docs/maintenance.md), and [verification](docs/verification.md) describe the procedure, evidence, and limits. No mod/runtime release or provider upload is required to adopt this tooling patch.
