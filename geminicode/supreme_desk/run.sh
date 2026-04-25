#!/usr/bin/env bash
set -e
echo "════════════════════════════════════════════════════"
echo "  SUPREME DESK v2.0 — Quant Terminal Boot"
echo "════════════════════════════════════════════════════"

python3 -c "import sys; assert sys.version_info>=(3,10),'Python 3.10+ required'"

if [ ! -f ".deps_ok" ]; then
  echo "[1/3] Installing Python dependencies…"
  pip install -r requirements.txt -q && touch .deps_ok
fi

if [ ! -f ".env" ]; then
  echo "[2/3] Creating .env from template…"
  cp .env.example .env
  echo "      >> Edit .env with your DhanHQ credentials <<"
fi

echo "[3/3] Starting Supreme Desk on :5000…"
python app.py
