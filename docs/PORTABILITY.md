# Portability and platform support

The mesh runs rootless. No feature requires `su`, and this project does not root
devices or ship privilege-escalation code.

## Roles

- **Node**: signs pages, runs the mesh listener, serves the API.
- **Client**: reads state or pushes a signed envelope; no daemon required.

## Matrix

| Platform | Node | Client | Notes |
|---|---|---|---|
| Android + Termux (rootless) | yes | yes | full stack; sqlite-vec needs proot |
| Android + proot Debian | yes | yes | venv avoids PEP 668 |
| Android rooted | yes | yes | same code; root optional |
| Linux aarch64 / x86_64 | yes | yes | reference environment |
| macOS (Apple Silicon / Intel) | yes | yes | `python3 -m ...` |
| iOS / iPadOS | no | yes (PWA) | no background daemons or sockets |
| Windows | yes (WSL) | yes | native Python client works |

## Apple / iOS

Apple does not allow background daemons or long-lived sockets. The supported
path is:

1. Run the node on a relay (Linux VM, Android phone, or Mac).
2. Open the tunnel URL in Safari.
3. Share -> Add to Home Screen. The PWA caches the shell and shows live state.

The iOS device is an observer/client, not a node. It can still push a signed
envelope produced for it, but it cannot maintain the mesh.

## Portable client

```bash
python -m phbclient --url http://127.0.0.1:7070 health
python -m phbclient --url https://<tunnel> state
python -m phbclient --url https://<tunnel> watch --interval 5
```

Standard library only; works on any Python 3.10+.

## Privilege policy

`phbsec.environment` and `phbsec.capabilities` detect root, Termux, proot, iOS,
arch, and tools. They never execute `su`, never change system state, and never
escalate privileges. Set `PHB_ROOT=1` to report an already-rooted shell.
