# 0009. Let VM agents trust admin addresses instead of tokens

- **Status:** Accepted ("for now")
- **Date:** 2026-11-30
- **Related:** [design](../designs/2026-11-vm-agent-self-registration.md)

## Context

The worker agent gives a shell on its machine. It used per-client tokens, which meant manual work for every
machine. The agents are to be installed on all lab machines, including Kubernetes nodes, and to register
themselves.

## Decision

Workers installed by the lab playbook run with `AGENT_AUTH=network`: **no token or password**. They accept
requests only from loopback and from the admin addresses given at install. The control centre accepts
registrations from the lab subnet. Token mode remains and is the installer's default.

## Consequences

- No credentials to create, store or rotate.
- Control of the admin VM, or of its address, is control of every machine. Any user or job on that VM can call
  the workers.
- Traffic is plain HTTP and unauthenticated: this relies on the LAN being trusted and the admin address reserved.
- Revisit before anything outside the home lab depends on these machines: sign-in on the control centre, then
  tokens or mutual TLS.
