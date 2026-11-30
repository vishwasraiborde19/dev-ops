# jenkins

Playbooks for the Jenkins server.

## Java 25 ([java.yml](java.yml))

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

Set the server's address in [inventories/lab/hosts.yaml](inventories/lab/hosts.yaml) first.

| Object | Value |
|---|---|
| Inventory `jenkins` | type *File*, repository `dev-ops`, path `infra-installers/semaphore/playbooks-library/jenkins/inventories/lab/hosts.yaml` |
| Template `Jenkins: Java 25` | app *Ansible*, playbook `infra-installers/semaphore/playbooks-library/jenkins/java.yml`, inventory `jenkins`, environment `default` |

Before the first run the Semaphore server must trust the VM and be able to log in with passwordless sudo:

```bash
# on the Semaphore server, after comparing the fingerprint with the VM's console
#   (ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub):
sudo -u semaphore sh -c 'ssh-keyscan -t ed25519 <jenkins-address> >> ~/.ssh/known_hosts'
sudo -u semaphore ssh vishwas@<jenkins-address> 'hostname && sudo -n true && echo ok'
```

Run the template once with `--check --diff` to preview (on a server without JDK 25 the checks of the installed
JDK are skipped), then without. To move Jenkins itself, run it again with the extra variable
`jenkins_run_on_java25=true` (CLI args `["-e", "jenkins_run_on_java25=true"]`, with argument override allowed on the
template).

Going back: delete `/etc/systemd/system/jenkins.service.d/z-java25.conf`, then
`sudo systemctl daemon-reload && sudo systemctl restart jenkins`. For builds, remove the managed block from
`~jenkins/.mavenrc`. The pinned defaults return to automatic with `sudo update-alternatives --auto java` (and
`javac`), which selects Java 25 again while it is installed.

## Settings

| Variable | Default | |
|---|---|---|
| `jenkins_user` | `jenkins` | whose Maven builds use JDK 25 |
| `jenkins_run_on_java25` | `false` | also run the Jenkins service on Java 25 |
| `jenkins_health_url` | `http://127.0.0.1:8080/login` | what "Jenkins is back" means; include the prefix if Jenkins has one |
| `jenkins_start_timeout` | `240` | seconds to wait after the restart |
| `target` | `jenkins` | host pattern |
