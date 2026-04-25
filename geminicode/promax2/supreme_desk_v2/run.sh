#!/usr/bin/env bash
set -e
echo "============================================================"
echo "  SUPREME DESK v2.0 Boot"
echo "============================================================"
python3 -c "import sys; assert sys.version_info>=(3,10)"
[ ! -f ".deps_ok" ] && pip install -r requirements.txt -q && touch .deps_ok
[ ! -f ".env" ] && cp .env.example .env && echo ">> Edit .env with DhanHQ credentials <<"
echo "Starting on :5000..."
python app.py
