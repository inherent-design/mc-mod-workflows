# Minecraft mod workflows

This patch corrects the local-command test fixture on Windows. It preserves required OS variables while removing GitHub execution context, and retains both the earlier plan files and the follow-up command assertions.

The tooling's own checks now run on Linux, Windows, and Intel macOS before its checked source archive can be promoted. Configuration/result formats, reusable mod workflows, provider identities, and publication behavior are unchanged.

The published predecessor remains immutable. Native/GPU qualification stays with each mod, and provider delivery remains scoped to re:form.
