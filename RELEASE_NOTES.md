# Windows tool setup

Shared checks now use mise-action 5.6.2 and mise 2026.12.10. The former setup action required an external `unzip` executable on Windows; a cold re:form runner lacked it and stopped before executing project commands. The selected action extracts the Windows archive with the system's PowerShell archive support instead. No caller setup script or additional Windows package is required.

The action upgrade also verifies downloaded tool inputs and masks exported environment values. Its action runtime is Node 24. A failing environment export now fails setup, and the action's GitHub token is available during tool installation rather than to caller environment declarations. Self-hosted runners must support these requirements. Release preparation disables the mise cache; the tooling's own three-host checks also exercise uncached setup.

Upgrade the one tooling SHA and regenerate wrappers. Caller command arguments, native Windows invocation, security policies, check-result formats, scheduled maintenance, release eligibility, and publication receipts are unchanged. [Verification](docs/verification.md) distinguishes the original setup failure from tested caller outcomes.
