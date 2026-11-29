# dev-ops

Day-to-day tooling for the homelab: the catalog and health UI, and the delivery canary.
The lab itself (Kubernetes, Harbor, Proxmox, installers, architecture records) is documented in the
[ai-labs](https://github.com/vishwasraiborde19/ai-labs) repo; this repo holds the apps that run on and watch it.

| Folder | What it is |
|---|---|
| `command-center/` | Catalog of lab services with live health, access instructions and a kinds registry (Spring Boot, Java 21). |
| `infra-canary/` | A small app that exercises delivery and storage (image pull, Longhorn volume) with an off-by-default chaos console. |
| `infra-installers/` | One-script installers for the lab (Semaphore, Keycloak, Grafana/Prometheus, Elastic/Kibana, NFS, Longhorn, cluster monitoring), the Semaphore playbooks library (kubespray, MetalLB, Harbor) and the Harbor runbook. |
| `commands/` | Cheat sheets: handy `kubectl`/`helm` and Linux commands, with the lab's Harbor, MetalLB, Longhorn, NFS and Proxmox specifics. |

Each Java app is its own Maven project: `cd <folder> && mvn package`. Each folder's README has the details.

`command-center/`, `infra-canary/` and `infra-installers/` (was `mcp-agents/tool-box/`) were moved here from `ai-labs`. The VM agents live in [ai-labs](https://github.com/vishwasraiborde19/ai-labs/tree/main/mcp-agents).
