# Does LP on Meteora earn money? Method and first numbers (26 Dec 2026)

**Prior work.** That AMM liquidity provision often ends near zero or negative is already shown for Uniswap v3: a Bancor study (sponsored, large pools) found 49.5% of LPs at a loss; ETH Zurich (Heimbach et al.) found profit is possible but depends on volatility. This is not a discovery, it is a check on Solana.

**What is new** (I searched on 26 Dec 2026 and found no such publication for Meteora): a public paper test of a Meteora pool-selection rule, with the rule frozen in advance (sha256 in `RULE_FROZEN.md`), a success criterion written before the data, and a control group.

## Method
- A collector snapshots Meteora pools (DLMM and DAMM v2) from the public Data API.
- The selection rule is frozen; it may not change during the test.
- Paper positions account for pool fees and rebalancing loss (LVR ~ sigma^2/8).
- "Makes sense" criterion: at least 100 closed positions, net positive overall and separately in "sideways" and "down" price regimes, and better than the control group.

## Results as of 26 Dec
- 4 of the 100 required positions are closed. No conclusion either way yet.
- A 75-day backtest over 59 pools showed a profit in 56 pools, but it is inflated: it uses current TVL, not TVL at the time. Using TVL at the time gave absurd results (up to 360% per day on fresh memecoins). The metric is unusable and I discarded it.
- Funding-rate arbitrage (spot + short perp) over 2 years: BTC 3.2-5.2% a year, ETH 2.1-3.6%, SOL about 0. Comparable to stablecoin yield (3.5-5%), not better.

## Limits
Short window, few closed positions, LVR approximated, SOL market in one regime. I will update the numbers on 15 Jan.

## Next
Test the niche of small tokenized-stock pools (TVL $30-130k). Checkpoints 5 Jan and 15 Jan; I publish in any outcome.

Live scoreboard: [index](index.html). Code and method: [repo](https://github.com/IgorVoytyuk/lpcheck).
Sources: arXiv 2111.09192; arXiv 2205.08904; arXiv 2208.06046 (LVR); docs.meteora.ag.
