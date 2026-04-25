#!/usr/bin/env bash
set -e
echo "[SETUP] Installing Python dependencies..."
pip install -r requirements.txt

echo "[SETUP] Downloading FinBERT model (first run only)..."
python -c "from transformers import pipeline; pipeline('text-classification', model='ProsusAI/finbert')" 2>&1 | tail -5

echo ""
echo "=========================================================="
echo " SETUP COMPLETE"
echo " 1. Edit .env with your DhanHQ credentials"
echo " 2. Run: python app.py"
echo " 3. Or simulate: python simulator.py (no credentials needed)"
echo "=========================================================="
