# Security Policy

## Reporting a vulnerability

Please do not open a public issue for a suspected vulnerability. Use GitHub
private vulnerability reporting:

https://github.com/jvoidial/phb-godcode-vortex/security/advisories/new

Include the affected transport, endpoint, or CLI command, reproduction steps,
and the impact. We aim to acknowledge reports within 3 business days.

## Network endpoints

Peer, mesh, Ollama, OpenAI-compatible, and VOIDAI worker URLs must be absolute
`http` or `https` URLs. The client and transport reject other schemes before
opening a connection. Prefer HTTPS for endpoints outside a trusted local
network.

## Secrets

No credentials belong in this repository. Use environment variables or GitHub
Actions secrets. If a credential is committed, revoke or rotate it first, then
remove it from the working tree.

## Azure deployment

The Azure workflows use GitHub OIDC federation. No Azure client secret is
stored. Run `scripts/azure_oidc_bootstrap.sh` to create the federated
credentials.
