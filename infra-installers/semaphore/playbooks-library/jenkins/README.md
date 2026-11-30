# jenkins

Playbooks for the Jenkins server.

## Install, upgrade or repair ([install.yml](install.yml))

Jenkins LTS (version pinned in [jenkins.yml](inventories/lab/group_vars/all/jenkins.yml)) on Java 25, running
as the systemd service `jenkins.service` (enabled at boot), with the plugins listed in the same file and the tools
the pipelines call: git, Maven, Docker, kubectl.

| Situation | Semaphore template | Sets |
|---|---|---|
| See what would happen | `Jenkins: plan (changes nothing)` | `--check --diff` |
| Empty server, or raise the version | `Jenkins: install / upgrade` | |
| "A package install never finished" | `Jenkins: finish interrupted install` | `jenkins_finish_dpkg=true` |
| Broken after a plugin update; **keep jobs and credentials** | `Jenkins: RESET plugins (keeps jobs)` | `jenkins_reset=plugins` |
| Start from nothing | `Jenkins: RESET home (starts empty)` | `jenkins_reset=home` |

To repair and finish an interrupted install in one run, add CLI args `["-e", "jenkins_finish_dpkg=true"]` to the
RESET plugins template.

**Nothing is deleted.** Before the version or plugins change, Jenkins is stopped and `JENKINS_HOME` is archived
to `/var/backups/jenkins/` (root only, because it contains the secret keys; workspaces, caches and logs are left
out). Reset plugins also moves the plugins folder there; reset home renames the home to
`/var/lib/jenkins.old-<time>`. Remove old copies by hand when you no longer need them.

* A reset is one-off: do not put `jenkins_reset` in the inventory.
* Missing plugins are added; installed ones are not upgraded (use *Manage Jenkins -> Plugins*, or reset plugins).
* After a plugin reset, only the listed plugins and their dependencies are there. If a job needs another one
  (not Blue Ocean, which is no longer developed), add it to `jenkins_plugins` and run again. Do this before
  saving that job's configuration, or Jenkins drops the settings it does not understand.
* `jenkins` joins the `docker` group, which is root-equivalent on that server
  (`jenkins_install_docker: false` to skip Docker).

### First setup (empty home)

1. On the server: `sudo cat /var/lib/jenkins/secrets/initialAdminPassword`, then open `http://<server>:8080`.
2. In the setup wizard the plugins are already there: choose *Select plugins to install* -> *None*, then create
   your admin user.
3. Add the credentials the pipelines use (*Manage Jenkins -> Credentials*), with these IDs:
   `144a2a6e-2625-4e8a-879a-8be974d9ca2b` (GitHub, username + token) and `kubeconfig-learning-hub`
   (*Secret file*, see learning-planner's README).
4. Create *Pipeline* jobs with *Pipeline script from SCM*, branch `*/main`, and the Jenkinsfile's path.

## Java 25 only ([java.yml](java.yml))

For a server whose Jenkins version and plugins should stay as they are.

The Java projects target Java 25 ([ADR 0007](../../../../arch/adr/0007-run-all-java-projects-on-java-25-and-spring-boot-4.md)),
so their Jenkins builds need JDK 25.

| Step | When |
|---|---|
| Pin the current default `java` and `javac`, then install `openjdk-25-jdk-headless`; the defaults do not move | every run |
| `~jenkins/.mavenrc` sets `JAVA_HOME` to JDK 25, so `mvn` in any job builds with it | every run |
| Check `javac` and, as the `jenkins` user, `mvn -version` | every run |
| Move the Jenkins service to Java 25 (systemd drop-in `z-java25.conf`), restart, wait; back to the old Java if it does not answer | only with `jenkins_run_on_java25: true` |

`.mavenrc` applies to **every** Maven job of that user, and wins over a `JAVA_HOME` set by the job. A job that
must stay on an older JDK sets `MAVEN_SKIP_RC=true` in its environment.

Building with Java 25 does **not** need Jenkins itself on Java 25. Moving the service is optional, needs Jenkins
**LTS 2.541.1 or newer** ([Jenkins: upgrade to Java 25](https://www.jenkins.io/doc/book/platform-information/upgrade-java-to-25/);
the playbook checks and refuses otherwise) and interrupts running builds. Back up `JENKINS_HOME` first.

## Semaphore

Project `dev-ops`, inventory `jenkins`, view *Jenkins*, all created by
[`bootstrap.py`](../README.md#setting-up-semaphore). The server's address is in
[inventories/lab/hosts.yaml](inventories/lab/hosts.yaml).

Before the first run the Semaphore server must trust the VM and be able to log in with passwordless sudo:

```bash
# on the Semaphore server, after comparing the fingerprint with the VM's console
#   (ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub):
sudo -u semaphore sh -c 'ssh-keyscan -t ed25519 <jenkins-address> >> ~/.ssh/known_hosts'
sudo -u semaphore ssh vishwas@<jenkins-address> 'hostname && sudo -n true && echo ok'
```

`Jenkins: Java 25 only` installs the JDK. To also move the Jenkins service, run it with CLI args
`["-e", "jenkins_run_on_java25=true"]`.

Going back: delete `/etc/systemd/system/jenkins.service.d/z-java25.conf`, then
`sudo systemctl daemon-reload && sudo systemctl restart jenkins`. For builds, remove the managed block from
`~jenkins/.mavenrc`. The pinned defaults return to automatic with `sudo update-alternatives --auto java` (and
`javac`), which selects Java 25 again while it is installed.

## Settings

`install.yml` lists its variables at the top of the file. `java.yml`:

| Variable | Default | |
|---|---|---|
| `jenkins_user` | `jenkins` | whose Maven builds use JDK 25 |
| `jenkins_run_on_java25` | `false` | also run the Jenkins service on Java 25 |
| `jenkins_health_url` | `http://127.0.0.1:8080/login` | what "Jenkins is back" means; include the prefix if Jenkins has one |
| `jenkins_start_timeout` | `240` | seconds to wait after the restart |
| `target` | `jenkins` | host pattern |
