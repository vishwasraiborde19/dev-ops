# commands

Cheat sheets of commands worth keeping at hand. Copy, replace the `UPPERCASE` placeholders, run.

| File | Covers |
|---|---|
| [kubernetes.md](kubernetes.md) | `kubectl` (look around, filter, apply, workloads, debug, networking, storage, secrets, RBAC, nodes, clean-up), `helm`, node-level `crictl`/`kubelet`, and the lab specifics: Harbor pulls over HTTP, MetalLB, Longhorn and NFS, monitoring. |
| [linux.md](linux.md) | System info, files, search and text, permissions, processes, systemd and logs, disks and LVM, networking, SSH, apt, cron, troubleshooting recipes, Docker, the Proxmox host, NFS. |

Conventions in both files:

- `UPPERCASE` words are values you fill in; `NS` is a namespace, `NODE` a node name.
- **(changes)** marks a command that modifies state, **(destructive)** one that deletes data or can't be undone.
  Commands without a mark only read.
- Secrets are always placeholders. Take real values from your password manager and never paste them into chat,
  tickets or this repo.
- Lab addresses and the reasons behind them live in [`arch/README.md`](../arch/README.md); the installers and
  runbooks are in [`infra-installers/`](../infra-installers/).

To add a command, put it in the section it belongs to, with a short comment saying what it does and, if it
changes something, the mark above.
