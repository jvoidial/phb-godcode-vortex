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
| macOS (Apple Silicon / Intel) | yes | yes | Terminal.app; `python3 -m ...` or `./scripts/phb` |
| Windows 10/11 | yes | yes | PowerShell, cmd, or Git Bash; `scripts\phb.cmd` |
| iOS / iPadOS | no | yes (PWA) | no background daemons or sockets |

The Ubuntu, macOS, and Windows runners in `.github/workflows/ci.yml` install
PyNaCl and run the full test suite on Python 3.10 and 3.12. Shell syntax checks
run on the Unix runners. The Windows runner uses the native Python client, node,
engine, and launcher.

## macOS desktop

Open Terminal.app or iTerm2 and run:

```bash
brew install python
git clone https://github.com/jvoidial/phb-godcode-vortex.git
cd phb-godcode-vortex
python3 -m pip install -r requirements.txt
./scripts/phb test
./scripts/phb engine
```

Apple Silicon and Intel both work. PyNaCl publishes universal2 wheels, so no
compiler is needed. The tunnel script downloads the Darwin build of
`cloudflared`; the mesh itself uses only Python sockets.

## Windows desktop

Install Python 3.10+ from python.org (tick "Add python.exe to PATH"), then in
PowerShell:

```powershell
git clone https://github.com/jvoidial/phb-godcode-vortex.git
cd phb-godcode-vortex
py -m pip install -r requirements.txt
py -m unittest discover -s tests -v
py scripts\phb.py engine
```

`scripts\phb.cmd` is a convenience wrapper for cmd and PowerShell:

```powershell
.\scripts\phb.cmd engine
.\scripts\phb.cmd node
```

Windows Firewall may ask for permission the first time the mesh node binds a
port; the default bind address is `127.0.0.1`. Git Bash can run the shell
scripts as well, but the Python modules are the supported path.

## Launcher

`scripts/phb` (POSIX) and `scripts/phb.cmd` (Windows) resolve the repository
root and forward to the same Python modules. Set `PHB_PYTHON` to choose an
interpreter, such as the setup venv, without activating it:

```bash
PHB_PYTHON=~/.phb/venv/bin/python ./scripts/phb node
```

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
