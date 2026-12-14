#!/usr/bin/env bash
# Global Termux bootstrap for the PHB mesh (idempotent).
set -u

PREFIX="${PREFIX:-}"
PHB_HOME="${PHB_HOME:-$HOME/.phb}"
PHB_LIVE="${PHB_LIVE:-$HOME/phb_live}"
export PHB_HOME

say()  { printf '\033[1;36m[phb]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[phb]\033[0m %s\n' "$*"; }
FAILED=0
fail() { FAILED=1; warn "$*"; }

# 1. Keep the CPU awake so Android does not suspend the mesh.
if command -v termux-wake-lock >/dev/null 2>&1; then
  termux-wake-lock && say "wake lock acquired"
else
  warn "termux-wake-lock missing: install the Termux:API app and 'pkg install termux-api'"
fi

# 2. Android 12+ kills background children unless the phantom killer is disabled.
warn "Disable 'Phantom process killer' in Developer options, or the OS will SIGKILL node processes."

# 3. Tools the tunnel and geo fetcher need.
for tool in ssh curl; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    if command -v pkg >/dev/null 2>&1; then
      pkg install -y openssh curl >/dev/null 2>&1 || true
    fi
    command -v "$tool" >/dev/null 2>&1 && say "installed $tool" \
      || warn "$tool missing: pkg install openssh curl"
  fi
done
if ! command -v python3 >/dev/null 2>&1; then
  if command -v pkg >/dev/null 2>&1; then
    pkg install -y python >/dev/null 2>&1 || true
  fi
  command -v python3 >/dev/null 2>&1 && say "installed python" \
    || fail "python3 missing: pkg install python (Termux) or apt install python3"
fi
if ! command -v npm >/dev/null 2>&1; then
  if command -v pkg >/dev/null 2>&1; then
    pkg install -y nodejs-lts >/dev/null 2>&1 || true
  fi
  command -v npm >/dev/null 2>&1 && say "installed nodejs" \
    || fail "npm missing: pkg install nodejs-lts (needed for PM2)"
fi

# 4. Unified filesystem tree.
mkdir -p "$PHB_HOME"/{keys,state,logs,bootstrap,vault}

link() {
  local src="$1" dst="$2"
  if [ -d "$src" ]; then
    ln -sfn "$src" "$dst" && say "linked $dst -> $src" \
      || fail "could not link $dst -> $src"
  else
    fail "missing $src (clone the repo first)"
  fi
}
link "$PHB_LIVE/phb-godcode-vortex" "$PHB_HOME/vortex"
link "$PHB_LIVE/phb-ai-os" "$PHB_HOME/api"
link "$PHB_LIVE/god-code-phb-system-AI-system" "$PHB_HOME/ai"
link "$PHB_LIVE/phb-gcs-rootless_phone_system_0dayvoid" "$PHB_HOME/sec"

# 4. Seed bootstrap config from the vortex template.
if [ -f "$PHB_HOME/vortex/bootstrap/nodes.json" ] && [ ! -f "$PHB_HOME/bootstrap/nodes.json" ]; then
  cp "$PHB_HOME/vortex/bootstrap/nodes.json" "$PHB_HOME/bootstrap/nodes.json"
fi

# 5. Python dependencies in a venv, which avoids PEP 668 on proot Debian.
if [ -n "${TERMUX_VERSION:-}" ] || [ -d /data/data/com.termux ] || [ "${PREFIX:-}" = "/data/data/com.termux/files/usr" ]; then
  pkg install -y libsodium libffi openssl clang make pkg-config >/dev/null 2>&1 \
    && say "installed Termux native deps" \
    || warn "Termux native deps incomplete: pkg install libsodium libffi openssl clang make pkg-config"
fi
VENV="$PHB_HOME/venv"
PIP=""
if command -v python3 >/dev/null 2>&1; then
  if [ ! -x "$VENV/bin/python" ]; then
    python3 -m venv "$VENV" >/dev/null 2>&1 || true
    if [ ! -x "$VENV/bin/python" ] && command -v apt-get >/dev/null 2>&1; then
      apt-get update -qq >/dev/null 2>&1 || true
      apt-get install -y python3-venv >/dev/null 2>&1 || true
      python3 -m venv "$VENV" >/dev/null 2>&1 || true
    fi
    if [ ! -x "$VENV/bin/python" ]; then
      warn "venv creation failed; falling back to system pip"
    fi
  fi
  if [ -x "$VENV/bin/pip" ]; then
    PIP="$VENV/bin/pip"
  else
    PIP="$(command -v pip3 || command -v pip || true)"
  fi
fi

if [ -n "$PIP" ]; then
  "$PIP" install --upgrade pip >/dev/null 2>&1 || true
  for req in "$PHB_HOME/vortex" "$PHB_HOME/api" "$PHB_HOME/ai" "$PHB_HOME/sec"; do
    if [ -f "$req/requirements.txt" ]; then
      "$PIP" install -r "$req/requirements.txt" && say "installed $req/requirements.txt" \
        || fail "failed $req/requirements.txt"
    fi
  done
else
  fail "pip not found: run 'pkg install python' (Termux) or 'apt install python3-venv'"
fi

# 6. Country geo-block lists (RU and IR are blocked by the API ecosystem).
if [ -x "$PHB_HOME/sec/scripts/fetch_geoip.sh" ]; then
  bash "$PHB_HOME/sec/scripts/fetch_geoip.sh" RU IR || warn "geo list fetch failed (offline?)"
else
  warn "geo fetch script missing; run $PHB_HOME/sec/scripts/fetch_geoip.sh RU IR later"
fi

# 7. Process manager.
if ! command -v pm2 >/dev/null 2>&1; then
  if command -v npm >/dev/null 2>&1; then
    npm install -g pm2 >/dev/null 2>&1 || \
      npm install -g pm2 --prefix "$HOME/.npm-global" >/dev/null 2>&1 || true
    if [ -x "$HOME/.npm-global/bin/pm2" ] && ! command -v pm2 >/dev/null 2>&1; then
      export PATH="$HOME/.npm-global/bin:$PATH"
      warn "pm2 installed in $HOME/.npm-global/bin; add it to PATH in your shell"
    fi
  fi
fi
if command -v pm2 >/dev/null 2>&1; then
  say "pm2 ready"
  pm2 install pm2-logrotate >/dev/null 2>&1 || warn "pm2-logrotate install failed"
  pm2 set pm2-logrotate:max_size 5M >/dev/null 2>&1 || true
  pm2 set pm2-logrotate:retain 3 >/dev/null 2>&1 || true
else
  fail "pm2 missing: npm install -g pm2"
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
  warn "ipfs not installed; dead-drop backup disabled (pkg install ipfs)"
fi

if [ "$FAILED" -ne 0 ]; then
  warn "setup finished with failures; fix the warnings above"
  exit 1
fi

say "done. launch: $PM2_CMD start $PHB_HOME/ai/pm2-ecosystem.config.js"
if [ -x "$PHB_HOME/venv/bin/python" ]; then
  say "venv: $PHB_HOME/venv (PM2 will use it automatically)"
fi
if [ -d "$PHB_HOME/sec" ]; then
  PYTHONPATH="$PHB_HOME/sec" "${VENV}/bin/python" -m phbsec.environment 2>/dev/null \
    || python3 -c "import sys;print('python', sys.version.split()[0])" 2>/dev/null || true
fi
