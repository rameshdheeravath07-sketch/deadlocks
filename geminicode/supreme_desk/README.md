# SUPREME DESK v2.0 — Quant Trading Terminal

> High-performance Flask + SocketIO terminal for NSE 500 & FnO.
> DhanHQ v2.0 | 8-Model Ensemble | Dual Exit Engine | Macro Gatekeepers

## Architecture

```
supreme_desk/
├── app.py            ← Flask + SocketIO + 2s push loop
├── brain.py          ← 8-model ensemble + FinBERT + Optuna
├── exit_logic.py     ← Theta-adjusted intraday + swing exits
├── macro_engine.py   ← Brent / GIFT Nifty / USD-INR gate
├── dhan_engine.py    ← DhanHQ v2.0 WebSocket + REST
├── risk_engine.py    ← Isolation Forest + 3σ Black Swan
├── news_engine.py    ← RSS + NewsAPI + FinBERT sentiment
├── config.py         ← Typed config via dotenv
├── templates/dashboard.html
├── requirements.txt | .env.example | run.sh
└── .devcontainer/devcontainer.json
```

## Models in Brain

| # | Model | Target | Features |
|---|---|---|---|
| 1 | XGBoost | Intraday 30-min | 32 NumPy features |
| 2 | Random Forest | Intraday 30-min | 32 NumPy features |
| 3 | LightGBM | Intraday 30-min | 32 NumPy features |
| 4 | LSTM-GRU Hybrid | Sequence pattern | 10 × 30-bar seq |
| 5 | Transformer-Lite | Non-linear cross | 10 × 30-bar seq |
| 6 | CNN-LSTM | Local pattern | 10 × 30-bar seq |
| 7 | RL Agent (DQN) | Policy learning | 32 NumPy features |
| 8 | Prophet | Seasonal 8-day | Daily close array |
| + | FinBERT | Sentiment tilt | News headlines |

## Exit Logic

### Intraday (Theta-Adjusted)
| Time | Theta Factor | Mode |
|---|---|---|
| Before 2:30 PM | 1.0 | Full targets |
| 2:30–3:00 PM | 0.70 | Moderate tighten |
| 3:00–3:20 PM | 0.45 | Aggressive tighten |
| 3:20–3:30 PM | 0.20 | Scalp only |
| After 3:30 PM | 0.00 | No new signals |

- T1 = entry ± 0.8 × ATR × θ (Quick Scalp)
- T2 = entry ± 1.8 × ATR × θ (Trend Ride)
- SL = entry ∓ 1.5 × ATR (Hard Exit, no theta)

### Weekly Swing
- Target Low:  +4% / -4%
- Target High: +6% / -6%
- Trailing Stop: 20-EMA or LTP ± 3% (whichever is tighter)
- Expected Exit: 7 trading days from entry

## Macro Gates (all must pass for BUY)
1. Brent Crude < 90 $/bbl
2. USD/INR < 84.5
3. GIFT Nifty premium > -0.5%
4. Nifty 50-bar ROC >= 0

## Quick Start
```bash
python build_supreme_desk.py
cd supreme_desk
cp .env.example .env   # add Dhan credentials
pip install -r requirements.txt
python app.py
# http://localhost:5000
```
