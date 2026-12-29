# SpreadLab — The Trading Challenge

An English-language Streamlit paper-trading app for crypto spot/futures basis, virtual capital, order-book depth and challenges.

## Features

- Public Binance or Bybit spot and perpetual futures order books (API keys not required).
- Honest offline fallback: clearly labeled **SIMULATED — NOT LIVE**.
- Spot/futures scanner for BTC, ETH and SOL.
- Depth-aware two-legged virtual orders with a capital reservation.
- Cash, positions, estimated closing P&L, downloadable CSV and challenge score.
- Funding and borrowing assumptions, fees and margin parameters.
- Optional Bybit dated futures discovery when listed.

## Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy

Open [Streamlit Community Cloud](https://share.streamlit.io/), select GitHub repository `veridelisi/Trader`, branch `main`, main file `app.py`. No secrets required.

## Caveats

This is an educational **paper trading simulator**, not a broker. It sends no actual orders. REST book snapshots on the spot and futures legs are not synchronized. No queue priority, order latency, partial hedges or exchange liquidation engine is simulated. Perpetual contracts do not expire; funding varies and an annualized basis is **not a guaranteed arbitrage return**. Funding is an assumption in the model, not automatically realized cash flow. Required capital is a simplified teaching convention, not official exchange margin. Regional API blocks/rate limits may trigger an explicitly labeled synthetic fallback. Check data redistribution terms before public use.

Not investment advice; do not use the app to trade real money.
