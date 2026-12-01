#!/usr/bin/env python3
"""
Create or update one Semaphore project for the whole playbooks library: key, repository, inventories,
variable groups, views and task templates. Idempotent: objects are matched by name, so re-running
updates them in place (e.g. after playbooks move, or when switching the repository from a local path
to GitHub). Run it from a checkout of dev-ops.

    export SEMAPHORE_URL=http://<semaphore>:3000
    read -rs SEMAPHORE_TOKEN && export SEMAPHORE_TOKEN      # admin API token, not echoed
    python3 bootstrap.py --dry-run                          # what would change
    python3 bootstrap.py                                    # create / update

    --project NAME      Semaphore project (default: dev-ops)
    --repo URL          git URL, or a local path on the Semaphore server with the dev-ops layout
                        (default: https://github.com/vishwasraiborde19/dev-ops.git)
    --branch NAME       git branch (default: main)
    --dry-run           show what would change
    --list              show the projects on the server and their templates, change nothing
    --delete-project NAME_OR_ID
                        delete an old project, after the target project is set up (repeatable).
                        A backup is saved first. Task history and Key Store secrets are NOT in it.
    --backup-dir DIR    where those backups go (default: ~/semaphore-backups)

Kubernetes clusters are the folders in ../kubernetes/inventories: each gets an inventory and the
Kubernetes templates (clusters other than proxmox01 with the name in brackets).

The token is an API token of a Semaphore admin (user menu -> API tokens). Python standard library only.
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = "infra-installers/semaphore/playbooks-library"
LIBRARY = Path(__file__).resolve().parent.parent
PRIMARY_CLUSTER = "proxmox01"
VIEWS = ["Jenkins", "Registry", "Kubespray", "Kubernetes", "Linux", "VM agents"]


def clusters():
    return sorted(p.parent.name for p in (LIBRARY / "kubernetes/inventories").glob("*/hosts.yaml"))


def catalog():
    """Everything the project should contain. Paths are relative to the repository root."""
    inventories = {
        "jenkins": f"{ROOT}/jenkins/inventories/lab/hosts.yaml",
        "registry": f"{ROOT}/registry/inventories/lab/hosts.yaml",
        "vm-agents": f"{ROOT}/vm-agents/inventories/lab/hosts.yaml",
    }
    environments = {"default": {"json": "{}", "env": "{}"}}
    jenkins = f"{ROOT}/jenkins"
    ping = f"{ROOT}/kubernetes/ping.yml"
    ks = f"{ROOT}/kubernetes/kubespray/kubespray.sh"
    agents = f"{ROOT}/vm-agents"
    # name, app, playbook, arguments, view, variable group, inventory, description
    templates = [
        ("Jenkins: ping", "ansible", ping, [], "Jenkins", "default", "jenkins",
         "SSH, sudo, OS and uptime of the Jenkins server. Changes nothing."),
        ("Jenkins: plan (changes nothing)", "ansible", f"{jenkins}/install.yml", ["--check", "--diff"],
         "Jenkins", "default", "jenkins", "What install / upgrade would do."),
        ("Jenkins: install / upgrade", "ansible", f"{jenkins}/install.yml", [], "Jenkins", "default", "jenkins",
         "Pinned Jenkins LTS on Java 25, plugins, build tools, systemd service. Keeps jobs; backs up first."),
        ("Jenkins: finish interrupted install", "ansible", f"{jenkins}/install.yml",
         ["-e", "jenkins_finish_dpkg=true"], "Jenkins", "default", "jenkins",
         "As install / upgrade, completing a half-finished package install (dpkg --configure -a) first."),
        ("Jenkins: RESET plugins (keeps jobs)", "ansible", f"{jenkins}/install.yml",
         ["-e", "jenkins_reset=plugins"], "Jenkins", "default", "jenkins",
         "Repair after a bad plugin update: moves the plugins folder aside and installs the standard set."),
        ("Jenkins: RESET home (starts empty)", "ansible", f"{jenkins}/install.yml",
         ["-e", "jenkins_reset=home"], "Jenkins", "default", "jenkins",
         "Moves JENKINS_HOME (jobs, credentials, users) aside and starts a blank Jenkins."),
        ("Jenkins: Java 25 only", "ansible", f"{jenkins}/java.yml", [], "Jenkins", "default", "jenkins",
         "JDK 25 for Maven builds, without touching the Jenkins version or plugins."),
        ("Registry: ping", "ansible", ping, [], "Registry", "default", "registry",
         "SSH, sudo, OS and uptime of the registry server. Changes nothing."),
        ("Registry: Harbor install / converge", "ansible", f"{ROOT}/registry/harbor.yml", [], "Registry",
         "default", "registry", "Docker Engine and Harbor on the registry VM. Idempotent."),
        ("VM agents: ping", "ansible", ping, [], "VM agents", "default", "vm-agents",
         "SSH, sudo, OS and uptime of every machine in the agent inventory. Changes nothing."),
        ("VM agents: install all (control centre + workers)", "ansible", f"{agents}/site.yml", [], "VM agents",
         "default", "vm-agents", "The control centre first, then workers on every machine. CLI args --limit=<hosts>."),
        ("VM agents: install control centre", "ansible", f"{agents}/admin.yml", [], "VM agents", "default",
         "vm-agents", "Build and run mcp-vm-admin-agent on the vm_admin host. Run before the workers."),
        ("VM agents: plan (changes nothing)", "ansible", f"{agents}/install.yml", ["--check", "--diff"],
         "VM agents", "default", "vm-agents", "What install workers would do on each machine."),
        ("VM agents: install workers", "ansible", f"{agents}/install.yml", [], "VM agents", "default", "vm-agents",
         "mcp-vm-worker-agent without tokens, registering with the control centre. CLI args --limit=<hosts>."),
    ]
    for c in clusters():
        inventories[c] = f"{ROOT}/kubernetes/inventories/{c}/hosts.yaml"
        env = f"kubespray-{c}"
        environments[env] = {"json": "{}", "env": json.dumps({"INVENTORY": c})}
        suffix = "" if c == PRIMARY_CLUSTER else f" [{c}]"
        lib = f"{ROOT}/kubernetes"
        for name, app, playbook, args, view, group, description in [
            ("Linux: ping", "ansible", ping, [], "Linux", "default",
             "SSH, sudo, OS and uptime of every node. Changes nothing."),
            ("Linux: static IP", "ansible", f"{lib}/static-ip.yml", [], "Linux", "default",
             "Pin each node's inventory IP in netplan, one node at a time. Run with --check first."),
            ("K8s: MetalLB", "ansible", f"{lib}/metallb.yml", [], "Kubernetes", "default",
             "Install/upgrade MetalLB and apply address pools + L2 advertisements. Idempotent."),
            ("K8s: Longhorn prerequisites", "ansible", f"{lib}/longhorn-prereqs.yml", [], "Kubernetes", "default",
             "open-iscsi, nfs-common, cryptsetup and iscsid on every node, for Longhorn. Idempotent; run after adding nodes."),
            ("Kubespray: preflight", "bash", ks, ["preflight"], "Kubespray", env,
             "SSH, sudo, OS and kubelet version on every node with kubespray's pinned Ansible. Changes nothing."),
            ("Kubespray: deploy / converge", "bash", ks, ["cluster"], "Kubespray", env,
             "cluster.yml: deploy the cluster or converge it to the inventory. Idempotent, takes 20-40 min."),
            ("Kubespray: add workers", "bash", ks, ["scale"], "Kubespray", env,
             "scale.yml: add the new nodes to hosts.yaml first, then run with CLI args --limit=<new nodes>."),
            ("Kubespray: upgrade", "bash", ks, ["upgrade"], "Kubespray", env,
             "upgrade-cluster.yml: rolling upgrade to kube_version in kubespray-vars.yml."),
            ("Kubespray: remove node", "bash", ks, ["remove-node"], "Kubespray", env,
             "remove-node.yml: run with CLI args -e node=<name>."),
            (f"Kubespray: RESET {c} (destroys cluster)", "bash", ks, ["reset", f"--confirm-reset={c}"],
             "Kubespray", env, "reset.yml: removes Kubernetes and etcd from every node. There is no undo."),
        ]:
            # the RESET name already says which cluster
            full = name if c in name else name + suffix
            templates.append((full, app, playbook, args, view, group, c, description))
    return {"views": VIEWS, "inventories": inventories, "environments": environments, "templates": templates}


class Api:
    def __init__(self, url, token, dry):
        self.url, self.token, self.dry = url.rstrip("/") + "/api", token, dry

    def call(self, method, path, body=None):
        if self.dry:
            if method != "GET":
                print(f"   (dry-run) {method} {path}")
                return {"id": 0}
            if path.startswith("/project/0/"):      # a project that would only now be created is empty
                return []
        req = urllib.request.Request(self.url + path, method=method,
                                     data=None if body is None else json.dumps(body).encode(),
                                     headers={"Authorization": "Bearer " + self.token,
                                              "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                text = r.read().decode()
                return json.loads(text) if text else {}
        except urllib.error.HTTPError as e:
            sys.exit(f"{method} {path}: HTTP {e.code} {e.read().decode()[:300]}")
        except urllib.error.URLError as e:
            sys.exit(f"{method} {path}: cannot reach {self.url} ({e.reason})")

    def upsert(self, kind, path, name, body, key="name", compare=None):
        """Create {kind} named name under path, or update it when its fields differ."""
        existing = next((o for o in self.call("GET", path) or [] if o.get(key) == name), None)
        if existing is None:
            created = self.call("POST", path, body)
            print(f"+ {kind:11} {name}")
            return created.get("id", 0) if isinstance(created, dict) else 0
        fields = compare or [k for k in body if k not in ("project_id",)]
        if any(existing.get(k) != body.get(k) for k in fields):
            self.call("PUT", f"{path}/{existing['id']}", {**body, "id": existing["id"]})
            print(f"~ {kind:11} {name}")
        else:
            print(f"= {kind:11} {name}")
        return existing["id"]


def setup(api, project, repo, branch):
    cat = catalog()
    pid = next((p["id"] for p in api.call("GET", "/projects") if p["name"] == project), None)
    if pid is None:
        pid = api.call("POST", "/projects", {"name": project, "alert": False, "max_parallel_tasks": 1}).get("id", 0)
        print(f"+ project     {project}")
    else:
        print(f"= project     {project} (id {pid})")
    P = f"/project/{pid}"

    key_id = api.upsert("key", f"{P}/keys", "none", {"name": "none", "type": "none", "project_id": pid},
                        compare=["type"])
    repo_id = api.upsert("repository", f"{P}/repositories", "dev-ops",
                         {"name": "dev-ops", "project_id": pid, "git_url": repo, "git_branch": branch,
                          "ssh_key_id": key_id})
    inventory_ids = {
        name: api.upsert("inventory", f"{P}/inventory", name,
                         {"name": name, "project_id": pid, "type": "file", "repository_id": repo_id,
                          "inventory": path, "ssh_key_id": key_id, "become_key_id": None})
        for name, path in cat["inventories"].items()}
    env_ids = {n: api.upsert("variables", f"{P}/environment", n, {"name": n, "project_id": pid, **e},
                             compare=["json", "env"])
               for n, e in cat["environments"].items()}
    view_ids = {}
    for pos, title in enumerate(cat["views"]):
        view_ids[title] = api.upsert("view", f"{P}/views", title, {"title": title, "project_id": pid,
                                                                   "position": pos}, key="title")

    for name, app, playbook, args, view, env, inventory, desc in cat["templates"]:
        api.upsert("template", f"{P}/templates", name, {
            "name": name, "project_id": pid, "app": app, "playbook": playbook, "type": "",
            "inventory_id": inventory_ids[inventory], "repository_id": repo_id, "environment_id": env_ids[env],
            "arguments": json.dumps(args) if args else None, "allow_override_args_in_task": True,
            "description": desc, "view_id": view_ids[view],
        }, compare=["app", "playbook", "inventory_id", "repository_id", "environment_id", "arguments",
                    "allow_override_args_in_task", "description", "view_id"])
    return pid


def show(api):
    for p in api.call("GET", "/projects"):
        templates = api.call("GET", f"/project/{p['id']}/templates") or []
        print(f"{p['name']} (id {p['id']}), {len(templates)} templates")
        for t in sorted(templates, key=lambda t: t["name"]):
            print(f"    {t['name']}  ->  {t['playbook']}")


def find_old(api, wanted, target):
    """The projects to delete. Fails before anything is changed when a name is unclear or is the target."""
    projects = api.call("GET", "/projects")
    chosen = {}
    for w in wanted:
        hits = [p for p in projects if p["name"] == w] or [p for p in projects if str(p["id"]) == w]
        if not hits:
            sys.exit(f"--delete-project {w}: no such project (see --list)")
        if len(hits) > 1:
            sys.exit(f"--delete-project {w}: several projects have this name; use the id: "
                     + ", ".join(str(p["id"]) for p in hits))
        if hits[0]["name"] == target:
            sys.exit(f"--delete-project {w}: that is the project being set up")
        chosen[hits[0]["id"]] = hits[0]
    return list(chosen.values())


def delete(api, project, backup_dir):
    pid, name = project["id"], project["name"]
    busy = [t for t in api.call("GET", f"/project/{pid}/tasks") or []
            if t.get("status") in ("waiting", "starting", "running", "waiting_confirmation", "stopping")]
    if busy:
        sys.exit(f"project {name}: task {busy[0]['id']} is {busy[0]['status']}; delete it when nothing runs")
    if api.dry:
        print(f"   (dry-run) back up and delete project {name} (id {pid})")
        return
    backup = api.call("GET", f"/project/{pid}/backup")
    backup_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    safe = "".join(c if c.isalnum() or c in "-_." else "_" for c in name)
    file = backup_dir / f"{safe}-{pid}-{time.strftime('%Y%m%dT%H%M%S')}.json"
    # variable groups can hold sensitive values: owner only
    with os.fdopen(os.open(file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f:
        json.dump(backup, f, indent=2)
    api.call("DELETE", f"/project/{pid}")
    print(f"- project     {name} (id {pid}); backup: {file}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default="dev-ops")
    ap.add_argument("--repo", default="https://github.com/vishwasraiborde19/dev-ops.git")
    ap.add_argument("--branch", default="main")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--delete-project", action="append", default=[], metavar="NAME_OR_ID")
    ap.add_argument("--backup-dir", type=Path, default=Path.home() / "semaphore-backups")
    a = ap.parse_args()
    url, token = os.environ.get("SEMAPHORE_URL"), os.environ.get("SEMAPHORE_TOKEN")
    if not url or not token:
        sys.exit("Set SEMAPHORE_URL and SEMAPHORE_TOKEN")
    api = Api(url, token, a.dry_run)
    if a.list:
        show(api)
        return
    old = find_old(api, a.delete_project, a.project)
    pid = setup(api, a.project, a.repo, a.branch)
    for project in old:
        delete(api, project, a.backup_dir)
    print(f"\nDone: {url.rstrip('/')}/project/{pid}/templates")


if __name__ == "__main__":
    main()
