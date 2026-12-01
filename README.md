# dev-ops: the homelab

A home lab that runs a Kubernetes cluster, a private image registry, a CI server, monitoring and single sign-on on
a few dozen virtual machines, and the tools to build, deploy and look after all of it. This repo holds the
installers, playbooks, runbooks, the architecture records and a few small apps that run on or watch the lab.

**Start here, then go deeper:** this page explains the lab in plain words. The exact addresses, versions and open
problems are in [`arch/README.md`](arch/README.md); the reasons behind choices are in [`arch/adr`](arch/adr).

## The lab in one picture

```mermaid
flowchart LR
    you(["You<br/>laptop + browser"])
    gh[("GitHub<br/>source of truth")]

    subgraph BUILD["Build and deliver"]
        jen["Jenkins<br/>builds images"]
        reg[("Harbor / Docker Hub<br/>images")]
        sem["Semaphore<br/>runs Ansible playbooks"]
    end

    subgraph RUN["Run"]
        k8s["Kubernetes cluster<br/>3 control planes, 3 workers"]
        lh[("Longhorn<br/>volumes on nas-server")]
        kc["Keycloak<br/>sign-in (planned)"]
    end

    subgraph WATCH["Watch and operate"]
        obs["Prometheus + Grafana<br/>+ OTel collector"]
        cc["Control centre<br/>fleet, terminal, files, Proxmox"]
        agents{{"Worker agent<br/>on every VM"}}
    end

    pve["Proxmox hosts<br/>every VM lives here"]

    you -- "git push" --> gh
    gh --> jen --> reg --> k8s
    gh --> sem -- "SSH + Ansible" --> k8s & agents
    k8s --- lh
    k8s -- "metrics" --> obs
    you --> cc -- "commands, files" --> agents
    agents -- "register themselves" --> cc
    cc -- "read-only" --> pve
```

## What each part is for

| Part | In one line | Use it when |
|---|---|---|
| **Proxmox** (two hosts) | The hypervisors; every machine below is a VM on them | you need to see, start or stop a VM |
| **Kubernetes** | Runs the applications (platform servers, learning-hub, the canary) | you deploy an app |
| **Longhorn** | Gives apps persistent disks, stored on `nas-server` | an app needs to keep data |
| **Harbor** and Docker Hub | Where container images are kept | you publish or pull an image |
| **Jenkins** | Builds a project and ships its image; each project has a `Jenkinsfile` | you want a change built and deployed |
| **Semaphore** | A web page that runs the Ansible playbooks in this repo | you install, upgrade or fix a machine |
| **Prometheus, Grafana, OTel collector** | Metrics and dashboards (one VM, plus the cluster forwards to it) | you ask "is it healthy?" |
| **Keycloak** | Single sign-on, realm `lab` | wired in later; each tool still has its own login |
| **Worker agent** | A small service on every VM that lets the control centre and Claude Code run commands, read files and manage services | always on; you rarely touch it |
| **Control centre** | One web page for the whole fleet: shell, file browser, services, schedules, and the Proxmox view | you operate a VM without opening SSH |
| **Command center** | A catalog of every system with live health and "how do I use this" guides (runs on your laptop) | you forgot where something is or how to log in |

## The doors (where to click)

| Tool | Address |
|---|---|
| Control centre | http://192.168.1.137:8767/ui |
| Semaphore | http://192.168.1.42:3000 (project `dev-ops`) |
| Jenkins | http://192.168.1.200:8080 |
| Grafana | http://192.168.1.137:3000 |
| Longhorn | http://192.168.1.240 |
| Harbor | http://192.168.1.173 |
| Proxmox | https://192.168.1.30:8006 and https://192.168.1.40:8006 |

These move sometimes (the NAS and the control centre both did in November 2026). If a link is dead, the
[systems table](arch/README.md#systems) is kept current; the command center shows which ones answer right now.
Logins are never in this repo: the command center says *where* each one is stored.

## How a change travels

1. You edit code and **push to GitHub**. Everything the lab runs comes from there.
2. **Jenkins** builds the project, packages an image and pushes it to a registry.
3. The app's manifests (`k8s/` or `infra/` folders) are applied to the **Kubernetes** cluster, which pulls the
   image and starts it. Data goes to a Longhorn volume.
4. Prometheus collects its metrics and Grafana shows them.

Machines themselves change through **Semaphore**, never by hand: pick a template, press run. The same playbooks
rebuild a machine from scratch if one is lost. Templates are created from the repo by
`infra-installers/semaphore/bootstrap.py`, so the repo stays the source of truth.

## Everyday tasks

| I want to… | Do this |
|---|---|
| See if the lab is healthy | Command center home page (what is down), then Grafana |
| Run a command or read a log on a VM | Control centre → the machine → Shell or Files |
| Restart a service on a VM | Control centre → the machine → Services |
| See every VM, running or stopped | Control centre → Hypervisor |
| Add a new VM to the fleet | Run Semaphore *VM agents: install workers* (add its address to the inventory first); it appears in the control centre by itself |
| Install or upgrade the control centre and all agents | Semaphore *VM agents: install all* |
| Install or upgrade Jenkins | Semaphore *Jenkins: install / upgrade* (*Jenkins: plan* shows what it would do) |
| Add Kubernetes workers | Semaphore *Kubespray: add workers* |
| Deploy an app | Run its Jenkins job, or `kubectl apply -k` its `k8s/` folder from the installer VM |
| Look something up | [`commands/`](commands): `kubectl`, `helm` and Linux cheat sheets with lab specifics |

## Things to know before relying on it

This is a home lab, not a production service. Honest limits:

- **The control centre has no sign-in.** Anyone on the home network can run commands on every machine
  ([ADR 0010](arch/adr/0010-open-the-control-centre-ui-to-the-lab-network.md)). Do not expose it beyond the LAN.
- **No backups.** Longhorn keeps one copy of each volume, on `nas-server`. Losing that disk loses the data; this
  happened once already, in November 2026.
- **Kubernetes 1.27 is past end of life**, so it gets no security patches.
- **Logs to Splunk and metrics to OTel** are designed but not built
  ([design](arch/designs/2026-11-logs-to-splunk-metrics-to-otel.md)).
- **Secrets** live in a password manager or on the machine that needs them, never here. Some were shared in chat
  and still need replacing; the open-items list in [`arch`](arch/README.md#open-items) tracks them.

## What is in this repo

| Folder | What it is |
|---|---|
| [`arch/`](arch) | Start here for detail: systems table, diagrams, decisions (ADRs), designs, open items |
| [`infra-installers/`](infra-installers) | One-script installers (Semaphore, Keycloak, Grafana/Prometheus, Elastic/Kibana, NFS, Longhorn, cluster monitoring), the Semaphore playbook library (kubespray, MetalLB, Harbor, Jenkins, VM agents) and the Harbor runbook |
| [`command-center/`](command-center) | The catalog and health web app (Spring Boot, Java 25) |
| [`infra-canary/`](infra-canary) | A small app that proves delivery and storage work (image pull, volume), with an off-by-default fault console |
| [`commands/`](commands) | Command cheat sheets |

The VM worker agent and control centre are built in [ai-labs](https://github.com/vishwasraiborde19/ai-labs/tree/main/mcp-agents)
and installed by the playbooks here. The applications that run on the cluster live in their own repos
(`platform-cloud`, `day-ops`, `learning-planner`).

Each Java app is its own Maven project (Java 25): `cd <folder> && mvn package`.
