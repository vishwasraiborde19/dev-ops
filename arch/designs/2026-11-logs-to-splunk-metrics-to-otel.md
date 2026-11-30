# Logs to Splunk, metrics to OpenTelemetry

- **Status:** Proposed
- **Author / date:** vishwas + Claude / 2026-11-30
- **Related:** [ADR 0004](../adr/0004-forward-cluster-metrics-to-a-central-prometheus.md), [ADR 0005](../adr/0005-apps-write-log-files-to-per-app-longhorn-volumes.md), [grafana-installer](https://github.com/vishwasraiborde19/dev-ops/tree/main/infra-installers/observability-monitoring/grafana-installer)

## 1. Summary

One OpenTelemetry Collector in the cluster takes in all telemetry from applications. It sends **logs to Splunk**
(192.168.1.31, HTTP Event Collector) and **metrics to the collector on the observability VM** (192.168.1.137),
which feeds Prometheus and Grafana. First application: learning-hub.

## 2. Context and problem (checked 2026-11-30)

| Item | State |
|---|---|
| Splunk | up: web :8000, HEC :8088 over HTTPS reports healthy |
| Observability VM | up at .137 (it had moved to .138); Grafana, Prometheus and OTLP :4318 answer |
| Cluster metrics | arriving again; about 8 days are missing (the cluster keeps only 1 day) |
| Application logs | stdout and a file on a Longhorn volume (ADR 0005); not searchable centrally |
| Application metrics | learning-hub exposes only `health` and `info` |

## 3. Goals and non-goals

- Goals: search any application pod's logs in Splunk; see application metrics (requests, errors, latency, JVM,
  database pool) in Grafana; no credentials in git or in applications.
- Non-goals (later): traces; moving cluster metrics away from kube-prometheus-stack (ADR 0004 stays); VM and
  node system logs; Splunk Observability Cloud.

## 4. Proposed design

```mermaid
flowchart LR
    subgraph K8S["Kubernetes proxmox01"]
        app["app pods<br/>JSON logs on stdout<br/>OTLP metrics"]
        col["OTel Collector (contrib)<br/>DaemonSet, namespace observability"]
        kp["kube-prometheus-stack<br/>(unchanged)"]
    end
    splunk[("Splunk .31<br/>HEC :8088, index k8s_logs")]
    vm["OTel Collector .137 :4318"]
    prom[("Prometheus .137")]
    graf["Grafana .137"]

    app -- "log files on the node" --> col
    app -- "OTLP" --> col
    col -- "logs, HTTPS + token" --> splunk
    col -- "metrics, OTLP/HTTP" --> vm --> prom --> graf
    kp -- "remote_write" --> prom
```

- **Collector:** the upstream Helm chart with the contrib image, pinned (same release as the VM, 0.165.0, if the
  chart supports it on Kubernetes 1.27). One pod per node: `filelog` (container logs), `otlp` (from apps),
  `k8sattributes` (namespace, pod, deployment), `memory_limiter`, `batch`, `splunk_hec`, `otlphttp`.
- **No loss on restart:** file offsets and the send queue are kept on the node (`file_storage`).
- **Scope:** logs from an allow-list of namespaces, first `learning-hub`, `infra-canary`, `platform`. System
  namespaces can be added once the daily volume is known.
- **Token:** Kubernetes Secret `splunk-hec`, created from stdin; Splunk's certificate (or its CA) in a ConfigMap
  so TLS is verified.
- **Applications (learning-hub first):**
  - `logging.structured.format.console: ecs` (configuration only), so Splunk gets fields, not text.
  - **Stop logging rejected input values.** Today a failed registration logs the rejected password at WARN
    (`DefaultHandlerExceptionResolver`, "rejected value [...]"). This must be fixed and tested **before** logs
    leave the pod.
  - Add the Micrometer OTLP registry and point it at the collector's Service through configuration.
- **Where it lives:** `infra-installers/kube/otel-collector/` (install script, values, README), following
  cluster-monitoring.

## 5. Quality attributes

| Attribute | Approach |
|---|---|
| Availability | apps never wait for Splunk or Grafana: the collector buffers and retries; if it is down, logs stay in node files until it returns (within rotation) |
| Capacity | per pod request 50m / 128Mi, limit 256Mi (control-plane nodes have 4 GB) |
| Security | HEC token limited to one index; TLS to Splunk; OTLP only inside the cluster; collector may only read pod metadata |
| Operability | the collector's own metrics go to Prometheus; alert when exports fail |

## 6. Alternatives considered

| Option | Why not |
|---|---|
| Apps send logs straight to Splunk (logback appender) | token in every app; logging depends on Splunk being up; only covers Java |
| Splunk Universal Forwarder on each node | a second agent next to the collector, and no help for metrics |
| Splunk's distribution of the collector | fine for Splunk, but metrics go to our own backend; one upstream collector matches the VM |
| Apps send metrics straight to the VM | VM address in every app; no Kubernetes labels |
| Prometheus scrapes `/actuator/prometheus` | works, but the requirement is metrics through OpenTelemetry |

## 7. Rollout and rollback

1. Reserve .137 for the observability VM so it cannot move again (address restored, remote write confirmed).
2. In Splunk: create index `k8s_logs` and an HEC token allowed only that index.
3. learning-hub: fix the password logging, then structured logs and OTLP metrics.
4. Install the collector with logs only for `learning-hub`; check the events in Splunk.
5. Turn on the metrics pipeline; check them in Grafana; add a dashboard and alerts (errors, restarts, no data).
6. Add namespaces. Later, drop the log volumes where Splunk makes them unnecessary (ADR 0005 follow-up).

Rollback: `helm uninstall` the collector and revert the application commit. Apps keep logging to stdout and file.

## 8. Risks and open questions

| Risk / question | Mitigation |
|---|---|
| Splunk licence limit (Free: 500 MB a day, no user logins or alerting) | confirm the licence; start with application namespaces and watch daily volume |
| Splunk uses a self-signed certificate | trust its certificate explicitly; do not switch verification off |
| Newer collector chart may need a newer Kubernetes than 1.27 | validate with a server dry run before installing |
| Sensitive data in other applications' logs | review each namespace before adding it |

## 9. Docs to update when built

[arch/README.md](../README.md) §2.4 and the systems table (Splunk is missing); an ADR for the collector as the
single telemetry path; learning-planner README and ARCHITECTURE.md; command-center catalog (Splunk).
