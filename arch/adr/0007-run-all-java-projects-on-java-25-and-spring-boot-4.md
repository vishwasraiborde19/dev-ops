# 0007. Run all Java projects on Java 25 and Spring Boot 4

- **Status:** Accepted
- **Date:** 2026-11-30
- **Related:** the `pom.xml` files in ai-labs, day-ops, dev-ops, platform-cloud and learning-planner

## Context

The projects were split between Java 17 and Java 21 on Spring Boot 3.3 to 3.5. They share one lab and
are meant to share the platform-cloud SDKs, so differing versions block integration and multiply the
runtimes to keep patched.

## Decision

Every Java project targets **Java 25 (LTS)** on **Spring Boot 4.2.0** (platform-cloud: Spring Cloud
2026.0.0; MCP agents: Spring AI 2.1.0). JSON uses Jackson 3. Two things deliberately keep the old behaviour:

- Web apps set `spring.jackson.use-jackson2-defaults=true`, so API responses and request handling do not change.
- YAML files (agent configs, fleet, schedules, catalog, Kubernetes manifests) are still read and written
  with Jackson 2. Jackson 3 reads `yes`, `on`, `~` and `0644` as plain text, which would silently change
  what hand-edited files mean.

## Alternatives considered

| Option | Why not |
|---|---|
| Java 27 (newest release) | not a long-term support release; supported for six months |
| Java 25 on Spring Boot 3.5 | keeps a framework line that is leaving open-source support |
| Jackson 3 for YAML too | changes the meaning of existing files and manifests |

## Consequences

- **Good:** one JDK to install and patch; platform SDKs can be imported by any project.
- **Bad:** every machine that runs these jars needs Java 25; older runtimes refuse to start them. Two
  Jackson generations sit on the classpath of the apps that handle YAML.
- **Follow-ups:** install Java 25 on the lab VMs before deploying new jars; rebuild and push images; move
  YAML to Jackson 3 only with a check of existing files; `platform-config-server` still does not compile
  for a reason that predates this change.
