# SpreadLab — The Trading Challenge

An **English-language Streamlit app** that teaches crypto spot–futures basis trading using public order-book snapshots, virtual capital and a simple challenge score.

## Features
- Binance or Bybit **public REST** spot and perpetual futures books (no API keys or accounts).
- A prominent **SIMULATED — NOT LIVE** warning when exchange endpoints are blocked or unavailable.
- BTC, ETH and SOL scanner, short and reverse basis comparison.
- Order-book ladders and depth-aware *immediate atomic two-leg paper trades*.
- Adjustable paper starting capital, financing/borrow assumptions, margin reserves and fees.
- Open-position ledger, paper close-out, CSV export and trader points.

## Launch locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy to Streamlit Community Cloud

Select repository `veridelisi/Trader`, branch `main`, main file `app.py`. No API secrets required. Use the **Refresh public data** button for new snapshots. Streamlit may cache a snapshot for up to ten seconds.

## Limitations

**Training only, no real orders or account connections.** Binance and Bybit endpoints can be restricted by hosting region or rate limits. Live connectivity has not been verified from the deployment server. Two book snapshots are not synchronized, so cross-market displayed prices are *not guaranteed executable*. Trade simulation optimistically assumes both legs execute instantly and atomically against displayed depth. It does not model queue priority, latency, one-sided hedging, live variation margin, liquidation or borrow availability.

**These are perpetual derivatives, not dated equity futures.** The scanner's annualization uses a *user-selected hypothetical horizon*, not contractual maturity. The perpetual funding assumption is not posted to P&L. Required capital is a simplified educational reserve rather than exchange-defined margin. Closing P&L is a quoted-price estimate. The score is a learning aid, not a performance audit. Data licensing and redistribution terms must be checked before broad redistribution.

Not financial advice. Never use this app for real-money trading decisions.
