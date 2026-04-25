# SUPREME DESK v2.0

## Critical Fixes vs v1

| Problem in v1 | Fix in v2 |
|---|---|
| TimeoutErrors on 200+ stocks | SupremeBrain in separate `mp.Process` |
| Flask thread freezes during ML | Brain uses ThreadPoolExecutor internally |
| Full 200-stock JSON push every 2s | Delta-only SocketIO — only changed signal emitted |
| yfinance delisting errors | Native Brent (MCX_FO) + USDINR (CDS_FO) via DhanHQ |
| All stocks inferred at same rate | 3-tier PriorityScheduler (T1:5s T2:30s T3:120s) |
| No Greeks shown | Black-Scholes Delta/Theta/Gamma/Vega on every signal |
| No geo alert popup | FinBERT RED ALERT persistent modal (score < -0.6 + geo keywords) |
| No news rally feature | FinBERT pin to top + NEWS RALLY amber tag (score > 0.7) |
| No sector tab | Live 8-sector heatmap with [^]/[v] indicators |

## Architecture

```
MainProcess (Flask + SocketIO)
  DhanFeedThread     <- DhanHQ v2.0: NSE_EQ, NSE_FNO, MCX_FO, CDS_FO
  PriorityScheduler  <- 3-tier dispatch (fixes 200+ lag)
  BrainConsumerThread<- drains out_q -> Greeks -> delta SocketIO push
  SectorPulseThread  <- 5s aggregation
  NewsEngineThread   <- FinBERT + geo/rally callbacks
  MacroEngineThread  <- gate evaluator

  brain_in_q (mp.Queue maxsize=4000)

BrainProcess (separate OS process)
  ThreadPoolExecutor (parallel 8-model inference)
    XGBoost, RF, LightGBM  <- 32-feature flat vector
    LSTM-GRU, Transformer, CNN-LSTM <- 30x10 sequence
    DQN Agent               <- 32-feature -> P(BUY)
    Prophet                 <- 8-day direction
    Isolation Forest        <- black swan per symbol

  brain_out_q (mp.Queue)
```

## Quick Start

```bash
python build_supreme_desk_v2.py
cd supreme_desk_v2
cp .env.example .env   # add DHAN_CLIENT_ID + DHAN_ACCESS_TOKEN
bash run.sh
# open http://localhost:5000
```
