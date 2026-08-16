#!/usr/bin/env bash
# run.sh -- sets up a venv (once) and starts the API. No Docker. No excuses.
set -e
cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  echo "[Contract IQ] Creating venv..."
  python3 -m venv .venv
fi

source .venv/bin/activate
pip install -q --upgrade pip
pip install -q -r requirements.txt

if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "[Contract IQ] Created .env from template. Edit it if you're not running Ollama on localhost:11434."
fi

echo "[Contract IQ] Starting API on http://localhost:8000 ..."
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
