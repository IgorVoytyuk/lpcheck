# Method

**Expected net per hour** = LP_share · C · fee_1h / TVL − EFF · σ² / 8
- fee_1h: pool fees in the last hour (Data API); TVL: pool liquidity; averaged over up to 168 h of history (min 24 snapshots).
- LP_share = 0.9 (our fee share assumption), C = 1.1: how much more concentrated our ±30% position is than the pool's median liquidity (measured from bin maps of 46 pools; median C for ±30% was 1.4 before a correction to 1.1 for the realised range).
- σ²: variance of hourly log price returns. The LVR term σ²/8 is the standard continuous-time LVR rate for a constant-product pool; EFF scales it for a concentrated range of ±30%.
- Net over 72 h = hourly net · 72 − costs (gas $0.10 + 0.1% slippage each way on $30).
- Entry if net ≥ 1%.

**Safety filters:** TVL ≥ $50k, verified token, ≥1000 holders, age ≥ 7 days, TVL not down > 50% in 24 h.

**Paper journal:** virtual $30 per position, ±30% range, closed after 72 h; fees accrue only while price is inside the range; value by constant-product (v3) formula. One open position per pool.

**Known biases (all inflate results):**
1. Survivorship: pools are selected by current activity.
2. Short TVL history: current TVL used where history is missing.
3. Paper fills: no queue, no competition from other LPs entering after us, no priority fees.
4. Concentration factor C is estimated, not observed per pool in real time.
5. Meme pools can dominate the average; report medians too.

**Rule discipline:** parameters are frozen; changes are listed in the repo history with a date. Any parameter change resets the out-of-sample count.
