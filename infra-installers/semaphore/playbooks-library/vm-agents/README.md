# vm-agents

Installs the [MCP VM agents](https://github.com/vishwasraiborde19/ai-labs/tree/main/mcp-agents) on every lab
machine: one control centre, and a worker agent everywhere that registers itself with it. Design:
[VM agents register themselves](../../../../arch/designs/2026-11-vm-agent-self-registration.md).

> **The workers have no tokens or passwords** (`vm_agent_auth: network`,
> [ADR 0009](../../../../arch/adr/0009-let-vm-agents-trust-admin-addresses-instead-of-tokens.md)). Whoever can use an
> address in `vm_agent_admin_allow`, including any user or job on the control-centre machine, has a shell on every
> machine listed here. Reserve that address in DHCP and limit who logs in there.

| File | Does |
|---|---|
| `admin.yml` | builds and runs the control centre on the `vm_admin` host (systemd, port 8767) |
| `install.yml` | installs or upgrades the worker on `agents` (systemd, port 8765) and waits for it to register |
| `inventories/lab/` | the machines, and the settings in `group_vars/all/vm-agents.yml` |

Both install what is on GitHub (`vm_agents_repo`, branch `vm_agents_version`), so push `ai-labs` first. A second run
changes nothing.

## Before the first run

For each machine, on the Semaphore server:

1. The `semaphore` user's SSH key is authorised for `vishwas` (or set `ansible_user` for that host).
2. The machine's host key is trusted, after comparing its fingerprint on the machine's console.
3. `vishwas` has passwordless sudo. The playbook stops on a host where it does not.

## Run (Semaphore project `dev-ops`, view *VM agents*)

1. *VM agents: ping*
2. *VM agents: install control centre*
3. *VM agents: plan*, then *VM agents: install workers* with CLI args `["--limit=observability"]`.
4. Open the control centre: `ssh -L 8767:127.0.0.1:8767 vishwas@<vm_admin address>`, then
   `http://127.0.0.1:8767/ui`. The host appears in group `registered`.
5. Run *install workers* for the rest: `--limit=service_vms` first, `--limit=kubernetes` last.

A control centre already running on your own computer uses the same port: stop it before opening the tunnel.

## Changing the control centre's address

Change the `vm_admin` host in the inventory and run both playbooks: workers only accept the addresses in
`vm_agent_admin_allow`. If the new address is **already** in that list, one machine can be pointed there directly,
from an allowed address or the machine itself:

```bash
curl -X POST 'http://<machine>:8765/api/admin?ip=<control centre>'
curl 'http://<machine>:8765/api/admin'     # which control centre, and the last registration
```

## Back to tokens

Run *install workers* with extra var `vm_agent_auth=token`, then create a token on the machine and add it in the
control centre. To remove an agent: `bash ~/.cache/mcp-vm-worker-agent-src/uninstall.sh`, then delete the host in
the control centre (a running agent registers again within a minute).
