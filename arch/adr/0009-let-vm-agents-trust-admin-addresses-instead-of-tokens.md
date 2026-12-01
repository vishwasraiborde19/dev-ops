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
requests only from the admin addresses given at install, not from their own machine. On the control centre's
machine a firewall rule lets only root and the control centre's user connect to the agent ports. The control centre
accepts registrations from the lab subnet. Token mode remains and is the installer's default.

## Consequences

- No credentials to create, store or rotate.
- Control of the admin VM's root or control-centre account, or of its address, is control of every machine. That VM
  can be shared with other services only because of the firewall rule.
- Traffic is plain HTTP and unauthenticated: this relies on the LAN being trusted and the admin address reserved.
- Revisit before anything outside the home lab depends on these machines: sign-in on the control centre, then
  tokens or mutual TLS.
