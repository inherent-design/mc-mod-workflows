# Minecraft mod workflows

This patch runs dependency and secret scans from the checked caller repository. Relative ignore files and other scanner configuration references keep the same meaning as local scans.

A shared composite action installs pinned Trivy, reuses its database cache, and writes scanner reports outside the caller source. The existing ownership review and sanitized secret-summary gate remain required. Configuration/result formats and provider identities are unchanged.

The previous releases remain immutable. Native/GPU qualification stays with each mod, and provider delivery remains scoped to re:form.
