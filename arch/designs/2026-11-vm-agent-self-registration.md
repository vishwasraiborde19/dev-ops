# VM agents register themselves

- **Status:** Agreed, in progress (built, not deployed)
- **Author / date:** vishwas + Claude / 2026-11-30
- **Related:** [ADR 0009](../adr/0009-let-vm-agents-trust-admin-addresses-instead-of-tokens.md), [mcp-agents](https://github.com/vishwasraiborde19/ai-labs/tree/main/mcp-agents), [vm-agents playbooks](https://github.com/vishwasraiborde19/dev-ops/tree/main/infra-installers/semaphore/playbooks-library/vm-agents)

## 1. Summary

Every lab machine runs the worker agent and **registers itself** with one control centre on a lab VM. No tokens:
a worker answers only the admin addresses listed at install. Semaphore installs both.

## 2. Context and problem

Adding a machine meant installing the worker, creating a token and pasting it into the control centre by hand. A
fleet kept on one machine was lost, and address changes broke entries.

## 3. Goals and non-goals

- Goals: no manual steps per machine; the fleet fills and repairs itself; one playbook for all machines.
- Non-goals: network scanning for the admin; TLS between admin and workers; sign-in on the control centre.

## 4. Proposed design

```mermaid
sequenceDiagram
    participant S as Semaphore
    participant W as worker agent (each VM) :8765
    participant A as control centre (lab VM) :8767
    S->>A: install, accept registrations from the lab subnet
    S->>W: install, AGENT_AUTH=network, admin allow list, admin URL
    loop every 60 s
        W->>A: POST /register {name, port, scheme}
        A->>A: add the host, or follow it to a new address
    end
    A->>W: REST / MCP, no token (source address checked)
    Note over W: POST /api/admin?ip=… changes the admin it registers with
```

| Part | Behaviour |
|---|---|
| Worker `AGENT_AUTH` | `token` (default, as before) or `network`: no token or password; only `AGENT_ADMIN_ALLOW` may call, not even the machine itself. `/health` stays open |
| Worker `/api/admin` | `GET` shows the admin and the last registration; `POST ?ip=` or `{"url": …}` changes it. The new admin must be inside the allow list |
| Admin `POST /register` | accepted only from `vmadmin.registration.allow` (empty = off). The address is taken from the connection, not the body |
| Merge rules | same address: nothing changes. Hand-added hosts are never altered. A registered host moves only when its old address is not online |
| UI | answers the admin machine and the networks in `vmadmin.ui.allow`, without sign-in; the lab opens it to its subnet ([ADR 0010](../adr/0010-open-the-control-centre-ui-to-the-lab-network.md)) |

## 5. Quality attributes

| Attribute | Approach |
|---|---|
| Security | see ADR 0009. Browser requests from other sites and unknown host names are refused in `network` mode |
| Availability | workers keep running if the admin is down and register again within a minute of its return |
| Operability | `GET /api/admin` and the audit logs say why a registration failed; the playbook is idempotent |

## 6. Alternatives considered

| Option | Why not |
|---|---|
| Tokens issued automatically at registration | keeps authentication, but the requirement is to remove it for now |
| Open to every LAN device | any phone or compromised device would control every machine |
| Admin on the laptop | its address changes and it sleeps |
| Subnet scan to find workers | noisy, and does not tell the admin which machines are meant to be managed |

## 7. Rollout and rollback

1. Push `ai-labs` and `dev-ops` (Semaphore pulls from GitHub); run `bootstrap.py`.
2. Make sure Semaphore's key and host keys are trusted for each machine, with passwordless sudo.
3. *VM agents: install admin*, then *VM agents: plan*, then *install workers* with `--limit` on one machine.
4. Check it appears in the control centre, then run for the rest; Kubernetes nodes last.

Rollback: run install workers with `-e vm_agent_auth=token`, create tokens, or `uninstall.sh` on a machine.

## 8. Risks and open questions

| Risk | Mitigation |
|---|---|
| Root or the control centre's user on the admin VM can control every machine | restrict those logins; revisit when sign-in exists |
| The control centre shares the observability VM with Grafana and others, which send from the same trusted address | `vm-agent-guard` firewall rule: only root and the control centre's user connect to the agent ports from that VM |
| Any LAN device or cluster pod can open the control centre | accepted for now (ADR 0010); set `vm_admin_ui_allow: []` to close it |
| Another LAN device takes a trusted address | reserve the admin's address in DHCP |
| Deleting a registered host: it returns within a minute | stop or uninstall that worker first |

## 9. Docs to update when built

[arch/README.md](../README.md) (systems, MCP agents diagram), command-center catalog (admin address).
