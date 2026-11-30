# Design docs

Write one before building a new system, integration or significant change; agree it, then build.
Template: `.claude/skills/architecture-docs/references/design-doc-template.md`.
Name: `YYYY-MM-<topic>.md`. When built, update [arch/README.md](../README.md) and turn lasting decisions
into [ADRs](../adr).

| Design | Status | Related |
|---|---|---|
| [2026-11 VM agents register themselves](2026-11-vm-agent-self-registration.md) | Agreed, in progress | [ADR 0009](../adr/0009-let-vm-agents-trust-admin-addresses-instead-of-tokens.md) |
| [2026-11 Logs to Splunk, metrics to OpenTelemetry](2026-11-logs-to-splunk-metrics-to-otel.md) | Proposed | [ADR 0004](../adr/0004-forward-cluster-metrics-to-a-central-prometheus.md), [ADR 0005](../adr/0005-apps-write-log-files-to-per-app-longhorn-volumes.md) |
| [2026-11 Cluster pulls images from Harbor](2026-11-cluster-pulls-from-harbor.md) | Agreed, in progress | [ADR 0001](../adr/0001-run-harbor-over-plain-http-on-a-dedicated-vm.md) |
