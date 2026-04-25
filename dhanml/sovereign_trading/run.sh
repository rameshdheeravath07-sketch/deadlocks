#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────
# SOVEREIGN TRADING SYSTEM — Quick Start
# ─────────────────────────────────────────────────────────────────
set -e

echo "════════════════════════════════════════════════"
echo "  SOVEREIGN TRADING SYSTEM v2.0"
echo "  DhanHQ | ML Ensemble | FinBERT | Black Swan"
echo "════════════════════════════════════════════════"

# Check Python
python3 -c "import sys; assert sys.version_info>=(3,10), 'Need Python 3.10+'"

# Install deps
if [ ! -f ".deps_installed" ]; then
  echo "[1/3] Installing dependencies…"
  pip install -r requirements.txt -q
  touch .deps_installed
fi

# Copy .env if missing
if [ ! -f ".env" ]; then
  echo "[2/3] Creating .env from example…"
  cp .env.example .env
  echo "      ✏  Edit .env with your Dhan credentials!"
fi

echo "[3/3] Starting Flask + SocketIO on :5000…"
python app.py
