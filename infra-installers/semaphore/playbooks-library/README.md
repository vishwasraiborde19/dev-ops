# playbooks-library

Reusable playbooks and scripts for [Semaphore UI](../semaphore-installer/), one folder per topic.

| Folder | What's in it |
|---|---|
| [kubernetes/](kubernetes/) | kubespray runner (deploy, scale, upgrade, reset) with a pinned version and its own Ansible, MetalLB, node static IPs, node checks, and the `proxmox01` inventory. |
| [registry/](registry/) | Harbor container registry on its own VM (Docker Engine, pinned online installer, plain HTTP, health and hostname checks), with its `lab` inventory. |
| [jenkins/](jenkins/) | Jenkins LTS on Java 25 with a standard set of plugins and build tools (install, upgrade, repair), with its `lab` inventory. |
| [vm-agents/](vm-agents/) | The MCP control centre and a self-registering worker agent on every lab machine, with its `lab` inventory. |
| [semaphore/](semaphore/bootstrap.py) | `bootstrap.py`: creates or updates the Semaphore project `dev-ops` with every inventory and template of this library. |

## Setting up Semaphore

One Semaphore project, `dev-ops`, holds the whole library. Run the script from a checkout, on any machine that
reaches Semaphore (Python 3, no packages). Run it again after adding or moving a playbook or inventory.

```bash
cd infra-installers/semaphore/playbooks-library
export SEMAPHORE_URL=http://<semaphore>:3000
read -rs SEMAPHORE_TOKEN && export SEMAPHORE_TOKEN   # admin API token (user menu -> API tokens), not echoed
python3 semaphore/bootstrap.py --dry-run
python3 semaphore/bootstrap.py
```

It matches objects by name, so a second run changes nothing. It does not remove templates it no longer knows.

**Removing old projects** (for example `proxmox01`, once `dev-ops` works):

```bash
python3 semaphore/bootstrap.py --list                              # projects and their templates
python3 semaphore/bootstrap.py --delete-project proxmox01          # repeat the option for more
```

Each is backed up to `~/semaphore-backups/` first. **The backup has no task history and no Key Store secrets**:
if an old project holds an SSH key or password you cannot recreate, save it before deleting. The `dev-ops`
project uses the `semaphore` user's own key on the server (Key Store entry `none`).

## Adding a topic

Create a folder next to `kubernetes/` (for example `databases/`, `monitoring/`, `linux/`) and keep it
self-contained:

```
<topic>/
├── README.md            what it does, variables, the Semaphore templates to create
├── inventories/<env>/   hosts.yaml + group_vars/ (or reuse ../kubernetes/inventories/<env>)
└── <playbook>.yml
```

Add its inventory and templates to the catalogue in [semaphore/bootstrap.py](semaphore/bootstrap.py).
In Semaphore, a template's playbook path is relative to the repository root, e.g.
`infra-installers/semaphore/playbooks-library/<topic>/<playbook>.yml`.

## Conventions

* **Settings come from the inventory** (`group_vars/`, `host_vars/`) or extra vars, never from edits
  to the playbook. List every variable and its default in a comment at the top of the playbook.
* **Idempotent**: a second run reports no changes. Mark read-only commands `changed_when: false` and
  `check_mode: false`, so a run with `--check --diff` is a real preview.
* **Targets are parameters**: `hosts: "{{ target | default('all') }}"` lets one template serve any
  group; use `serial` for anything that restarts or re-networks hosts.
* **Destructive actions need an explicit confirmation** argument or variable that names what gets
  destroyed (see `kubespray.sh reset --confirm-reset=<inventory>`).
* **No secrets in the repository**: SSH keys stay on the Semaphore server or in its Key Store;
  passwords and tokens go in Semaphore secret variables.
* **Tool versions are pinned** where it matters (kubespray, MetalLB). Bump them deliberately.

## Testing

```bash
ansible-playbook -i <topic>/inventories/<env>/hosts.yaml --syntax-check <topic>/<playbook>.yml
ansible-playbook -i <topic>/inventories/<env>/hosts.yaml <topic>/<playbook>.yml --check --diff
```
