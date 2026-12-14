#!/usr/bin/env bash
# Cross-platform bootstrap for the PHB mesh: Termux, Linux, macOS, Git Bash.
# Idempotent. Installs dependencies and links the sibling repos under $PHB_HOME.
set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
VORTEX_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PHB_HOME="${PHB_HOME:-$HOME/.phb}"
PHB_LIVE="${PHB_LIVE:-$HOME/phb_live}"
export PHB_HOME

say()  { printf '\033[1;36m[phb]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[phb]\033[0m %s\n' "$*"; }
FAILED=0
fail() { FAILED=1; warn "$*"; }

is_termux() {
  [ -n "${TERMUX_VERSION:-}" ] || [ -d /data/data/com.termux ] \
    || [ "${PREFIX:-}" = "/data/data/com.termux/files/usr" ]
}

os_name() {
  case "$(uname -s 2>/dev/null)" in
    Darwin) echo macOS ;;
    Linux) echo Linux ;;
    MINGW*|MSYS*|CYGWIN*) echo Windows ;;
    *) echo "${OSTYPE:-unknown}" ;;
  esac
}

install_hint() {
  case "$(os_name)" in
    macOS) echo "brew install $*" ;;
    Windows) echo "install $* (or use Git Bash with Python on PATH)" ;;
    *) if is_termux; then echo "pkg install $*"; else echo "sudo apt install $* (or your package manager)"; fi ;;
  esac
}

ensure_tool() {
  tool="$1"; shift
  command -v "$tool" >/dev/null 2>&1 && return 0
  if is_termux && command -v pkg >/dev/null 2>&1; then
    pkg install -y "$@" >/dev/null 2>&1 || true
  fi
  if command -v "$tool" >/dev/null 2>&1; then
    say "installed $tool"
    return 0
  fi
  warn "$tool missing: $(install_hint "$@")"
  return 1
}

# 1. Android-only service hygiene.
if is_termux; then
  if command -v termux-wake-lock >/dev/null 2>&1; then
    termux-wake-lock && say "wake lock acquired"
  else
    warn "termux-wake-lock missing: install the Termux:API app and 'pkg install termux-api'"
  fi
  warn "Disable 'Phantom process killer' in Developer options, or the OS will SIGKILL node processes."
else
  say "$(os_name) detected; skipping Android wake-lock and phantom-killer checks"
fi

# 2. Runtime tools.
ensure_tool python3 python || fail "python3 missing: $(install_hint python3)"
ensure_tool curl curl || true
ensure_tool ssh openssh || true

# 3. Unified filesystem tree.
mkdir -p "$PHB_HOME"/keys "$PHB_HOME"/state "$PHB_HOME"/logs \
         "$PHB_HOME"/bootstrap "$PHB_HOME"/vault

find_repo() {
  name="$1"
  for candidate in "$PHB_LIVE/$name" "$VORTEX_ROOT/../$name" "$VORTEX_ROOT/$name" \
                   "$HOME/$name" "$PHB_HOME/$name"; do
    if [ -d "$candidate" ]; then
      (cd "$candidate" && pwd)
      return 0
    fi
  done
  return 1
}

link_repo() {
  name="$1"; target="$2"
  src="$(find_repo "$name" 2>/dev/null || true)"
  if [ -n "$src" ]; then
    ln -sfn "$src" "$PHB_HOME/$target" \
      && say "linked $PHB_HOME/$target -> $src" \
      || warn "could not link $PHB_HOME/$target -> $src (enable symlinks or Developer Mode)"
  else
    warn "repo $name not found; set PHB_LIVE or clone it next to this checkout"
  fi
}

link_repo phb-godcode-vortex vortex
link_repo phb-ai-os api
link_repo god-code-phb-system-AI-system ai
link_repo phb-gcs-rootless_phone_system_0dayvoid sec

# 4. Seed bootstrap config from the vortex template.
if [ -f "$PHB_HOME/vortex/bootstrap/nodes.json" ] && [ ! -f "$PHB_HOME/bootstrap/nodes.json" ]; then
  cp "$PHB_HOME/vortex/bootstrap/nodes.json" "$PHB_HOME/bootstrap/nodes.json"
fi

# 5. Python dependencies in a venv, which avoids PEP 668 on proot Debian.
if is_termux && command -v pkg >/dev/null 2>&1; then
  pkg install -y libsodium libffi openssl clang make pkg-config >/dev/null 2>&1 \
    && say "installed Termux native deps" \
    || warn "Termux native deps incomplete: pkg install libsodium libffi openssl clang make pkg-config"
fi

VENV="$PHB_HOME/venv"
PYTHON_BIN="$(command -v python3 2>/dev/null || command -v python 2>/dev/null || true)"
PIP=""
if [ -n "$PYTHON_BIN" ]; then
  if [ ! -x "$VENV/bin/python" ] && [ ! -x "$VENV/Scripts/python.exe" ]; then
    "$PYTHON_BIN" -m venv "$VENV" >/dev/null 2>&1 || true
    if [ ! -x "$VENV/bin/python" ] && [ ! -x "$VENV/Scripts/python.exe" ]; then
      warn "venv creation failed; install the venv module ($(install_hint python3-venv))"
    fi
  fi
  if [ -x "$VENV/bin/python" ]; then
    PIP="$VENV/bin/pip"
  elif [ -x "$VENV/Scripts/python.exe" ]; then
    PIP="$VENV/Scripts/pip.exe"
  else
    PIP="$(command -v pip3 2>/dev/null || command -v pip 2>/dev/null || true)"
  fi
fi

if [ -n "$PIP" ]; then
  "$PIP" install --upgrade pip >/dev/null 2>&1 || true
  for repo in vortex api ai sec; do
    req="$PHB_HOME/$repo/requirements.txt"
    if [ -f "$req" ]; then
      "$PIP" install -r "$req" && say "installed $req" \
        || fail "failed $req"
    fi
  done
else
  fail "pip not found: $(install_hint python3 python3-venv)"
fi

# 6. Country geo-block lists (RU and IR are blocked by the API ecosystem).
if [ -x "$PHB_HOME/sec/scripts/fetch_geoip.sh" ]; then
  bash "$PHB_HOME/sec/scripts/fetch_geoip.sh" RU IR || warn "geo list fetch failed (offline?)"
else
  warn "geo fetch script missing; run $PHB_HOME/sec/scripts/fetch_geoip.sh RU IR later"
fi

# 7. Process manager. Optional for engine-only use.
if ! command -v pm2 >/dev/null 2>&1 && command -v npm >/dev/null 2>&1; then
  npm install -g pm2 >/dev/null 2>&1 || \
    npm install -g pm2 --prefix "$HOME/.npm-global" >/dev/null 2>&1 || true
  if [ -x "$HOME/.npm-global/bin/pm2" ] && ! command -v pm2 >/dev/null 2>&1; then
    export PATH="$HOME/.npm-global/bin:$PATH"
    warn "pm2 installed in $HOME/.npm-global/bin; add it to PATH in your shell"
  fi
fi
if command -v pm2 >/dev/null 2>&1; then
  say "pm2 ready"
  pm2 install pm2-logrotate >/dev/null 2>&1 || warn "pm2-logrotate install failed"
  pm2 set pm2-logrotate:max_size 5M >/dev/null 2>&1 || true
  pm2 set pm2-logrotate:retain 3 >/dev/null 2>&1 || true
else
  warn "pm2 missing; install it with 'npm install -g pm2' for the supervised full stack"
fi
PM2_CMD="$(command -v pm2 2>/dev/null || echo pm2)"

# 8. Optional cloud backends.
if [ ! -x "$PHB_HOME/bin/cloudflared" ] && ! command -v cloudflared >/dev/null 2>&1; then
  say "cloudflared not installed; the tunnel downloads it on first start"
fi
if [ -z "${SUPABASE_URL:-}" ] || { [ -z "${SUPABASE_SERVICE_ROLE_KEY:-}" ] && [ -z "${SUPABASE_SECRET_KEY:-}" ]; }; then
  warn "Supabase mirror disabled; export SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY to enable"
else
  say "Supabase mirror configured"
fi
if [ -z "${GROQ_API_KEY:-}" ] && [ -z "${PHB_LLM_BASE_URL:-}" ] && [ -z "${VOIDAI_WORKER_KEY:-}" ]; then
  warn "no remote LLM configured; engine uses llama.cpp, Ollama, or the template"
fi
if command -v ipfs >/dev/null 2>&1; then
  say "ipfs found; dead-drop backup available"
else
  warn "ipfs not installed; dead-drop backup disabled"
fi

if [ "$FAILED" -ne 0 ]; then
  warn "setup finished with failures; fix the warnings above"
  exit 1
fi

say "done."
if [ -x "$PHB_HOME/venv/bin/python" ]; then
  say "venv: $PHB_HOME/venv"
  say "activate: source $PHB_HOME/venv/bin/activate"
  say "or: PHB_PYTHON=$PHB_HOME/venv/bin/python $PHB_HOME/vortex/scripts/phb node"
elif [ -x "$PHB_HOME/venv/Scripts/python.exe" ]; then
  say "venv: $PHB_HOME/venv (Windows layout)"
fi
say "engine:  $PHB_HOME/vortex/scripts/phb engine"
say "node:    $PHB_HOME/vortex/scripts/phb node"
say "doctor:  $PHB_HOME/vortex/scripts/phb doctor"
if [ -f "$PHB_HOME/ai/pm2-ecosystem.config.js" ]; then
  say "full stack: $PM2_CMD start $PHB_HOME/ai/pm2-ecosystem.config.js"
else
  warn "pm2 ecosystem file not found at $PHB_HOME/ai/pm2-ecosystem.config.js; start the engine manually"
fi
if [ -d "$PHB_HOME/sec" ]; then
  PYTHONPATH="$PHB_HOME/sec" "$PYTHON_BIN" -m phbsec.environment 2>/dev/null \
    || "$PYTHON_BIN" -c "import sys;print('python', sys.version.split()[0])" 2>/dev/null || true
fi
