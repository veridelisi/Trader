# SpreadLab — SSF Trading Challenge

An English-language, fully offline Streamlit training game based on the user's **Borsa İstanbul single-stock futures (SSF)** presentation.

## Start

```bash
pip install -r requirements.txt
streamlit run app.py
```

Deploy on Streamlit Community Cloud using repo `veridelisi/Trader`, branch `main`, main file `app.py`. **No API keys, accounts, live-feed subscriptions or environment secrets are required.**

## Gameplay

- Eight simulated BIST shares, with spot and M1/M2 futures bid/ask, annualized basis and reverse rate screening.
- Six-level **synthetic** order books and user-selected futures quote, direction and contract size.
- Market advances step by step; limit fills are triggered when the simulated opposite price crosses the limit.
- Futures fill is followed by separate user-controlled spot hedge with order-book depth and VWAP.
- Virtual starting capital (1m/10m/100m TRY), configurable notional reserve, fees, repo, share borrowing cost and slippage buffer.
- Portfolio ledger, event history, CSV download, player score and learning hints.

## Example conventions

The reference exercise starts on 22 Dec 2026. Expiries are 31 Dec 2026 (M1) and 29 Jan 2027 (M2). Settlement-to-settlement horizons are respectively **12** and **40** calendar days. Contract multiplier: **100 shares**. All examples are training conventions and not authoritative live contract specifications.

## Safety and realism

**All data are synthetic.** No Binance/Bybit or BIST API calls are needed. No brokerage orders occur. This is not an exchange trading system. Execution is modeled as atomic all-or-nothing once a futures price crosses the limit; the fill and hedge steps are simplified. No queue priority, partial fills, transaction taxes, floating variation margin, corporate actions or actual stock borrow are modeled. An educational capital reserve is not official exchange margin. Hypothetical cash-and-carry outcome is credited at hedge completion for gameplay, although real positions settle over time. Returns are not guaranteed or suitable for financial decisions.
