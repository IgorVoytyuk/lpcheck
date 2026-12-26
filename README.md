# Open Meteora LP Reality Check

Open data and an open, pre-registered method that answers one question **before** you enter:
*in which Meteora DLMM pools do expected fees exceed LVR (loss-versus-rebalancing) and costs?*

This is NOT a wallet PnL tracker (Meteora's portfolio page, Geeklad, Hawksight and others already do that, looking backwards at your own positions). This project is a pool-level, ex-ante screen with a public scoreboard: every hourly prediction is later compared with a paper outcome.

- `src/collect.py`, `collect2.py` – hourly snapshots from Meteora's public Data API (DLMM and DAMM v2). Read-only, no keys.
- `src/signals.py` – the fixed rule (range ±30%, hold 72 h, threshold 1% net, concentration factor C=1.1 measured from on-chain bin maps).
- `src/paper_twin.py` – paper journal: virtual $30 positions, closed after 72 h. No wallets, no transactions.
- `build_site.py` – writes `docs/index.html` and `docs/predictions.json`.
- `METHOD.md` – formulas, assumptions, known biases.

**Post:** [Does LP on Meteora earn money? (26 Dec 2026)](https://igorvoytyuk.github.io/lpcheck/lp-zero) 

Status: early. Zero closed paper positions at the time of writing; no conclusion should be drawn until 100+ are closed. A negative result ("no edge after LVR") is an acceptable outcome and will be published as is.

Not financial advice. MIT license.
