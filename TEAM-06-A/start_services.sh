#!/bin/bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

open_terminal() {
  local title="$1"
  local command="$2"
  local wrapped_command="${command}; echo; exec bash"

  if command -v gnome-terminal >/dev/null 2>&1; then
    gnome-terminal --title="$title" -- bash -lc "$wrapped_command"
  elif command -v x-terminal-emulator >/dev/null 2>&1; then
    x-terminal-emulator -T "$title" -e bash -lc "$wrapped_command"
  elif command -v xfce4-terminal >/dev/null 2>&1; then
    xfce4-terminal --title="$title" --command="bash -lc '$wrapped_command'"
  elif command -v konsole >/dev/null 2>&1; then
    konsole --new-tab -p tabtitle="$title" -e bash -lc "$wrapped_command"
  elif command -v xterm >/dev/null 2>&1; then
    xterm -T "$title" -e bash -lc "$wrapped_command"
  else
    echo "Nessun terminale supportato trovato (gnome-terminal/x-terminal-emulator/xfce4-terminal/konsole/xterm)."
    exit 1
  fi
}

open_terminal "MongoDB" "sudo systemctl start mongod.service"
open_terminal "Backend" "cd \"$BACKEND_DIR\" && source venv/bin/activate && python3 app.py"
open_terminal "Frontend" "cd \"$FRONTEND_DIR\" && npm run dev"
