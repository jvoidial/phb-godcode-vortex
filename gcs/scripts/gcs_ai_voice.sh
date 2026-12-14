#!/usr/bin/env bash
# Voice command loop. Requires the Termux:API app for speech on Android.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")/../.." && pwd)"
LOG_FILE="$ROOT/gcs/logs/gcs_ai_voice.log"
COMMAND_FILE="$ROOT/gcs/scripts/phb_command.txt"

mkdir -p "$(dirname "$LOG_FILE")"

log() {
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

speak() {
  if command -v termux-tts-speak >/dev/null 2>&1; then
    termux-tts-speak "$1"
  else
    echo "[voice] $1"
  fi
}

interpret() {
  input="$(echo "$1" | tr '[:upper:]' '[:lower:]')"
  cmd=""

  if echo "$input" | grep -qE 'immortal|immortality|live forever'; then
    cmd="IMMORTALITY_ON"
  elif echo "$input" | grep -qE 'heal|repair|fix'; then
    cmd="HEAL_START"
  elif echo "$input" | grep -qE 'portal|open gate|other world|travel'; then
    cmd="PORTAL_OPEN"
  elif echo "$input" | grep -qE 'exit|shutdown|quit'; then
    log "User requested exit."
    speak "Goodbye, immortal one."
    exit 0
  else
    log "Unknown request: $input"
    speak "I did not understand. Try again."
    return
  fi

  echo "$cmd" > "$COMMAND_FILE"
  log "Recognized intent: $cmd"
  speak "Running $cmd now."
}

if ! command -v termux-speech-to-text >/dev/null 2>&1; then
  echo "termux-speech-to-text is required. Install Termux:API and 'pkg install termux-api'." >&2
  exit 1
fi

log "GCS AI Voice Interface Activated."

while true; do
  speak "Speak your command."
  input=$(termux-speech-to-text)
  interpret "$input"
  sleep 2
done
