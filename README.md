# dev-ops

Day-to-day tooling for the homelab: the catalog and health UI, the delivery canary, and the VM agents.
The lab itself (Kubernetes, Harbor, Proxmox, installers, architecture records) is documented in the
[ai-labs](https://github.com/vishwasraiborde19/ai-labs) repo; this repo holds the apps that run on and watch it.

| Folder | What it is |
|---|---|
| `command-center/` | Catalog of lab services with live health, access instructions and a kinds registry (Spring Boot, Java 21). |
| `infra-canary/` | A small app that exercises delivery and storage (image pull, Longhorn volume) with an off-by-default chaos console. |
| `vm-management/` | Per-VM worker agent (`mcp-vm-worker-agent`) and the control centre (`mcp-vm-admin-agent`); see `vm-management/README.md`. |
| `k3s` | Placeholder from the initial commit. |

Each Java app is its own Maven project: `cd <folder> && mvn package`. Each folder's README has the details.

These folders were moved here from `ai-labs` (`command-center/`, `infra-canary/`, and `mcp-agents/vm/`, now `vm-management/`).
