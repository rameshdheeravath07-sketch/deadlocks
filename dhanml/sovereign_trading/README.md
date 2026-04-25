# SOVEREIGN Trading System v2.0

> A production-grade, memory-optimised quantitative trading dashboard
> for Indian FnO markets, powered by DhanHQ v2.0, ML ensemble, FinBERT,
> and Black Swan risk management.

## Architecture

```
sovereign_trading/
├── app.py            ← Flask + SocketIO server + broadcast loop
├── config.py         ← Typed configuration (dotenv)
├── dhan_engine.py    ← DhanHQ v2.0 WebSocket + REST (string constants)
├── ml_engine.py      ← Sovereign Ensemble: XGB + LGB + LSTM-GRU + TFT
├── news_engine.py    ← FinBERT + RSS + categorisation
├── risk_engine.py    ← Isolation Forest + 3σ Black Swan detector
├── templates/
│   └── dashboard.html ← Dark, high-density terminal UI
├── requirements.txt
├── .env.example
├── run.sh
└── .devcontainer/
    └── devcontainer.json ← GitHub Codespaces config
```

## Quick Start

### GitHub Codespaces
1. Open in Codespaces — dependencies auto-install via `devcontainer.json`
2. Edit `.env` with your DhanHQ credentials
3. `python app.py` or `bash run.sh`
4. Open port 5000 in Codespaces preview

### Local
```bash
python build_sovereign_app.py   # generate project
cd sovereign_trading
cp .env.example .env            # fill in credentials
pip install -r requirements.txt
python app.py
```

## DhanHQ v2.0 Compliance

| Requirement | Implementation |
|---|---|
| Exchange constants | `"NSE_EQ"`, `"NSE_FNO"`, `"BSE_EQ"` (string literals) |
| WebSocket version | `version="v2"` |
| Feed mode | `marketfeed.Full` |
| API client | `dhanhq(client_id, access_token)` |

## ML Ensemble

| Model | Role | Features |
|---|---|---|
| XGBoost | Tabular momentum | 32 technical indicators |
| LightGBM | Tabular trend | 32 technical indicators |
| LSTM-GRU | 1m/5m sequences | 10 × 30-bar sequences |
| Transformer-Lite | Non-linear patterns | Chronos-inspired attention |
| Optuna | Weight tuner | Minimises ensemble log-loss |

## Dashboard Symbols

| Symbol | Meaning |
|---|---|
| `[^]` | Bullish signal |
| `[v]` | Bearish signal |
| `[<>]` | Neutral / Uncertain |
| `[—]` | Frozen (Black Swan active) |

## Risk Levels

| Level | Colour | Action |
|---|---|---|
| NORMAL | 🟢 GREEN | All signals active |
| WATCH | 🟡 YELLOW | Elevated monitoring |
| BLACK_SWAN | 🟠 ORANGE | Buy signals frozen |
| FREEZE | 🔴 RED ALERT | All buy signals blocked |
