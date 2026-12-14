#!/usr/bin/env bash
# Global Termux bootstrap for the PHB mesh (idempotent).
set -u

PREFIX="${PREFIX:-/data/data/com.termux/files/usr}"
PHB_HOME="${PHB_HOME:-$HOME/.phb}"
PHB_LIVE="${PHB_LIVE:-$HOME/phb_live}"
export PHB_HOME

say()  { printf '\033[1;36m[phb]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[phb]\033[0m %s\n' "$*"; }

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
if ! command -v npm >/dev/null 2>&1; then
  warn "npm missing: pkg install nodejs-lts (needed for PM2)"
fi

# 4. Unified filesystem tree.
mkdir -p "$PHB_HOME"/{keys,state,logs,bootstrap,vault}

link() {
  local src="$1" dst="$2"
  if [ -d "$src" ]; then
    ln -sfn "$src" "$dst" && say "linked $dst -> $src"
  else
    warn "missing $src (skipped)"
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
VENV="$PHB_HOME/venv"
PIP=""
if command -v python3 >/dev/null 2>&1; then
  if [ ! -x "$VENV/bin/python" ]; then
    python3 -m venv "$VENV" >/dev/null 2>&1 || warn "venv creation failed; falling back to system pip"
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
        || warn "failed $req/requirements.txt (optional deps may be missing)"
    fi
  done
else
  warn "pip not found: run 'pkg install python' (Termux) or 'apt install python3-venv'"
fi

# 6. Country geo-block lists (RU and IR are blocked by the API ecosystem).
if [ -x "$PHB_HOME/sec/scripts/fetch_geoip.sh" ]; then
  bash "$PHB_HOME/sec/scripts/fetch_geoip.sh" RU IR || warn "geo list fetch failed (offline?)"
else
  warn "geo fetch script missing; run $PHB_HOME/sec/scripts/fetch_geoip.sh RU IR later"
fi

# 7. Process manager.
if command -v npm >/dev/null 2>&1 && ! command -v pm2 >/dev/null 2>&1; then
  npm install -g pm2 >/dev/null 2>&1 && say "installed pm2" || warn "pm2 install failed"
fi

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

say "done. launch: pm2 start $PHB_HOME/ai/pm2-ecosystem.config.js"
if [ -x "$PHB_HOME/venv/bin/python" ]; then
  say "venv: $PHB_HOME/venv (PM2 will use it automatically)"
fi
if [ -d "$PHB_HOME/sec" ]; then
  PYTHONPATH="$PHB_HOME/sec" "${VENV}/bin/python" -m phbsec.environment 2>/dev/null \
    || python3 -c "import sys;print('python', sys.version.split()[0])" 2>/dev/null || true
fi
