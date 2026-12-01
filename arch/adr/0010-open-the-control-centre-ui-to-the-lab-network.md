# 0010. Open the control centre UI to the lab network without sign-in

- **Status:** Accepted ("for now")
- **Date:** 2026-12-01
- **Related:** [ADR 0009](0009-let-vm-agents-trust-admin-addresses-instead-of-tokens.md), [design](../designs/2026-11-vm-agent-self-registration.md)

## Context

The control centre has no sign-in, so it answered only its own machine and was opened through an SSH tunnel. The
owner wants to open it directly by address from any device in the lab.

## Decision

The control centre gets `vmadmin.ui.allow` (empty by default). The lab sets it to its own subnet: **anyone there can
use the UI without signing in.** Requests must name the control centre by address or host name, so a web page cannot
reach it by pointing its own name at that address.

## Alternatives considered

| Option | Why not |
|---|---|
| Keep the SSH tunnel | an extra step on every use |
| Only the owner's computer | its address would need reserving, and no other device could be used |
| Password sign-in | more to build; over plain HTTP the password could be intercepted |

## Consequences

- Every device on the lab network (phones, guests, anything compromised) can run commands on every machine.
- So can every Kubernetes pod, which reaches the network from a node address. The worker allow list of ADR 0009 and
  the firewall guard on the control centre's machine do not stop this: callers go through the UI.
- The audit log records only the caller's address.
- Revisit before anything outside the home lab depends on these machines: sign-in, then narrow the list.
