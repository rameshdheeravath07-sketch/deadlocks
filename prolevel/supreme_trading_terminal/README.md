# SUPREME TRADING TERMINAL v3.0

Bloomberg-grade, multi-process AI trading terminal powered by:
- **DhanHQ v2.0** WebSocket (string exchange constants)
- **8-model Ensemble AI** in a separate OS Process (zero TimeoutErrors)
- **Pure NumPy 32-feature** hot path (zero DataFrames)
- **Black-Scholes Greeks** (Delta, Theta, Gamma, Vega)
- **FinBERT** Geopolitical + News Sentiment
- **Isolation Forest** Black Swan detector
- **Bloomberg Terminal** aesthetic UI

## Quick Start

```bash
# 1. Set credentials
cp .env.sample .env
# Edit .env with your DhanHQ client_id and access_token

# 2. Install dependencies
bash setup.sh

# 3. Run the terminal
python app.py

# OR simulate without credentials
python simulator.py
```

## Architecture

```
MainProcess (Flask + SocketIO)
   |
   |--- DhanFeedThread         : Dhan v2.0 WebSocket -> RingBuffer -> features
   |--- NewsThread             : FinBERT sentiment engine (60s polling)
   |--- BrainConsumerThread    : drains out_queue -> Greeks -> emits to UI
   |--- SectorPulseThread      : 5-second sector aggregation
   |
   +--- brain_in_queue  (mp.Queue, maxsize=2000)
   |
BrainProcess (separate OS Process – NO GIL)
   |--- XGBoost
   |--- Random Forest
   |--- LightGBM
   |--- LSTM-GRU Hybrid
   |--- Transformer-Lite
   |--- CNN-LSTM
   |--- DQN Agent
   |--- Prophet
   +--- Isolation Forest (Black Swan)
   |
   +--- brain_out_queue (mp.Queue)
```

## Directory Structure

```
supreme_trading_terminal/
├── app.py                 # Flask / SocketIO main process
├── config.py              # All config + credentials via .env
├── simulator.py           # Synthetic tick generator (no credentials needed)
├── setup.sh               # One-shot installer
├── requirements.txt
├── .env.sample
├── brain/
│   └── supreme_brain.py   # 8-model ensemble (runs in separate Process)
├── features/
│   └── feature_engine.py  # 32 pure-NumPy features, RingBuffer
├── greeks/
│   └── black_scholes.py   # BS Greeks, Theta-decay targets
├── feeds/
│   ├── dhan_feed.py       # DhanHQ v2.0 WebSocket integration
│   └── news_engine.py     # FinBERT news sentiment
└── templates/
    └── index.html         # Bloomberg Terminal UI
```

## Key Design Decisions

| Decision | Rationale |
|---|---|
| Separate OS Process for Brain | Prevents GIL + avoids Flask thread TimeoutErrors during ML inference |
| mp.Queue for IPC | Safe cross-process communication; bounded to prevent OOM |
| Pure NumPy features | Zero heap allocation on hot WebSocket path |
| ujson | 3-5x faster than stdlib json for real-time SocketIO payloads |
| Abramowitz B-S approximation | No SciPy dependency; max error < 7.5e-8 |
| String exchange constants | DhanHQ v2.0 requirement: "NSE_EQ", "NSE_FNO", "MCX_FO" |

## Notes for GitHub Codespaces

- Use `mp.set_start_method("spawn", force=True)` (already configured in app.py)
- FinBERT first download ~430 MB; cached in ~/.cache/huggingface after first run
- For GPU: PyTorch auto-detects CUDA; no code changes needed
- Port 5000 is automatically forwarded by Codespaces
