import streamlit as st
import pandas as pd
from engine import annual_basis, carry, trade, required_capital, projected, closeout
from market import books

st.set_page_config(page_title="SpreadLab | Trading Challenge",page_icon="📈",layout="wide")
st.markdown("""<style>.block-container{max-width:1400px;padding-top:1.4rem}
[data-testid="stMetric"]{background:#f4f7fb;padding:12px;border-radius:9px}
h1{color:#163251}</style>""",unsafe_allow_html=True)
st.title("📈 SpreadLab — The Trading Challenge")
st.caption("Public order-book snapshots • Virtual capital • Two-leg spot/futures paper trades • English interface")
if "cash" not in st.session_state:
    st.session_state.cash=100000.
    st.session_state.initial=100000.
    st.session_state.positions=[]
    st.session_state.closed_pnl=0.
    st.session_state.score=0
if "refresh" not in st.session_state: st.session_state.refresh=0

SYMS={"BTCUSDT":95000.,"ETHUSDT":3400.,"SOLUSDT":180.}
with st.sidebar:
    st.header("⚙️ Market & challenge")
    provider=st.selectbox("Data source",["Binance","Bybit","Simulated"])
    symbol=st.selectbox("Asset pair",list(SYMS))
    st.caption("Spot and perpetual futures; no account or API key required.")
    initial=st.selectbox("Starting virtual capital (USDT)",[1000,10000,100000,1000000],index=2)
    if st.button("Reset paper account",use_container_width=True):
        st.session_state.cash=float(initial)
        st.session_state.initial=float(initial)
        st.session_state.positions=[]
        st.session_state.closed_pnl=0.
        st.session_state.score=0
        st.rerun()
    st.divider()
    repo=st.number_input("Annual funding / cash rate (%)",0.,200.,8.,.5)
    borrow=st.number_input("Annual spot borrow rate (%)",0.,200.,3.,.5)
    funding=st.number_input("Perpetual funding assumption (% / year)",-200.,200.,0.,.5)
    horizon=st.slider("Scenario horizon (days)",1,180,30)
    margin=st.slider("Futures capital reserve (%)",5,100,20,5)
    fee=st.number_input("Fee (bps per leg)",0.,100.,5.,1.)
    st.caption("Funding is only an assumption and is not debited or credited in the cash account.")

@st.cache_data(ttl=10,show_spinner=False)
def snapshot(p,s,refresh):
    return books(p,s,SYMS[s])

if st.button("🔄 Refresh public data"):
    st.session_state.refresh+=1
spot,future,error=snapshot(provider,symbol,st.session_state.refresh)
synthetic="SIMULATED" in spot.source
if synthetic:
    st.warning("⚠️ SIMULATED ORDER BOOK — NOT LIVE. "+error)
else:
    st.success(f"Public REST snapshots loaded: {spot.source}. Data is not synchronized or guaranteed to be real-time.")
st.caption("Perpetuals have no expiry. The annualized basis below is an illustrative fixed-horizon comparison, NOT a locked-in arbitrage yield.")
short_yield=annual_basis(spot.ask,future.bid,horizon)
long_yield=annual_basis(spot.bid,future.ask,horizon)
a,b,c,d=st.columns(4)
a.metric("Free capital",f"{st.session_state.cash:,.2f} USDT")
b.metric("Spot bid / ask",f"{spot.bid:,.2f} / {spot.ask:,.2f}")
c.metric("Perpetual bid / ask",f"{future.bid:,.2f} / {future.ask:,.2f}")
d.metric("Short basis (annualized)",f"{short_yield:.2f}%")
tabs=st.tabs(["📊 Basis scanner","📖 Order book & challenge","💰 Capital & portfolio","🏆 Scoreboard"])
with tabs[0]:
    st.subheader("Spot–futures opportunity scanner")
    rows=[]
    for s in SYMS:
        sb,fb,e=snapshot(provider,s,st.session_state.refresh)
        sr=annual_basis(sb.ask,fb.bid,horizon)
        lr=annual_basis(sb.bid,fb.ask,horizon)
        decision="SHORT candidate" if sr>repo else "LONG candidate" if lr<repo-borrow else "WAIT"
        rows.append({"Symbol":s,"Spot bid":sb.bid,"Spot ask":sb.ask,"Futures bid":fb.bid,"Futures ask":fb.ask,
                     "Short basis %":round(sr,2),"Long reverse %":round(lr,2),"Signal":decision,
                     "Data status":"SIMULATED" if "SIMULATED" in sb.source else "PUBLIC SNAPSHOT"})
    st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
    left,right=st.columns(2)
    left.metric("Short: minimum illustrative break-even future",f"{carry(spot.ask,repo,horizon):,.4f}")
    right.metric("Long: maximum illustrative break-even future",f"{carry(spot.bid,repo-borrow,horizon):,.4f}")
    st.info("Signals are educational, not executable recommendations. Spread, basis, financing, funding and borrow availability may change immediately.")
with tabs[1]:
    st.subheader(f"{symbol} · visible order-book levels")
    def depth_df(book):
        n=min(10,len(book.bids),len(book.asks))
        return pd.DataFrame([{"Bid qty":book.bids[i][1],"Bid":book.bids[i][0],
                              "Ask":book.asks[i][0],"Ask qty":book.asks[i][1]} for i in range(n)])
    x,y=st.columns(2)
    with x:
        st.markdown("**Spot market**")
        st.dataframe(depth_df(spot),hide_index=True,use_container_width=True)
    with y:
        st.markdown("**Perpetual futures market**")
        st.dataframe(depth_df(future),hide_index=True,use_container_width=True)
    st.caption(f"Spot snapshot: {spot.timestamp} | Futures snapshot: {future.timestamp}. Quantities are in base asset units.")
    st.subheader("Challenge — execute a paired virtual hedge")
    side=st.radio("Select your basis trade",["Short basis","Long basis"],horizontal=True,
                  captions=["Sell futures + buy spot","Buy futures + sell spot"])
    qty=st.number_input("Base asset quantity",min_value=0.0001,max_value=100000.,value=.001,format="%.4f")
    ref_price=spot.ask if side=="Short basis" else spot.bid
    locked=required_capital(ref_price,qty,side,margin)
    col1,col2=st.columns(2)
    col1.metric("Capital to reserve",f"{locked:,.2f} USDT")
    col2.metric("Free after order",f"{st.session_state.cash-locked:,.2f} USDT")
    if locked>st.session_state.cash: st.error("Insufficient capital. Reduce trade size.")
    if st.button("⚡ Simulate immediate two-leg fill",type="primary",disabled=locked>st.session_state.cash):
        try:
            p=trade(spot,future,side,qty)
            p.update(symbol=symbol,locked=locked,fees=fee,margin=margin,repo=repo,borrow=borrow,
                     horizon=horizon,source=spot.source)
            p["projected_net"]=projected(p,repo,borrow,horizon,fee)
            st.session_state.cash-=locked
            st.session_state.positions.append(p)
            st.session_state.score+=10 if p["projected_net"]>0 else 2
            st.success("Two legs filled virtually at visible order-book depth. No real orders sent.")
            st.metric("Hypothetical net carry at chosen horizon",f"{p['projected_net']:,.2f} USDT")
        except ValueError as exc:
            st.error(str(exc))
    st.info("This paper simulator assumes immediate atomic execution against visible depth. It does not model execution latency, queue priority or one-sided hedge risk.")
with tabs[2]:
    st.subheader("Virtual balance sheet")
    reserved=sum(p["locked"] for p in st.session_state.positions)
    equity=st.session_state.cash+reserved
    q1,q2,q3,q4=st.columns(4)
    q1.metric("Starting capital",f"{st.session_state.initial:,.2f}")
    q2.metric("Reserved capital",f"{reserved:,.2f}")
    q3.metric("Available capital",f"{st.session_state.cash:,.2f}")
    q4.metric("Booked realized P&L",f"{st.session_state.closed_pnl:,.2f}")
    if st.session_state.positions:
        st.dataframe(pd.DataFrame(st.session_state.positions),use_container_width=True,hide_index=True)
        st.download_button("Download trade ledger (.csv)",pd.DataFrame(st.session_state.positions).to_csv(index=False),
                           file_name="spreadlab_ledger.csv",mime="text/csv")
        idx=st.selectbox("Close a position",range(len(st.session_state.positions)),
                         format_func=lambda i:f"#{i+1} {st.session_state.positions[i]['side']} {st.session_state.positions[i]['qty']} {st.session_state.positions[i]['symbol']}")
        if st.button("Close at displayed market bid/ask (paper)"):
            p=st.session_state.positions[idx]
            if p["symbol"]!=symbol:
                st.error("Switch to the position's asset before closing it.")
            else:
                pnl=closeout(p,spot,future,p["fees"])
                st.session_state.cash+=p["locked"]+pnl
                st.session_state.closed_pnl+=pnl
                st.session_state.positions.pop(idx)
                st.rerun()
    else: st.info("No open paper positions yet.")
    st.caption("Margin is a configurable educational capital-reservation model, not exchange margin. Floating variation margin, funding transfers and short borrowing arrangements are not booked.")
with tabs[3]:
    st.subheader("Trader scorecard")
    st.metric("Challenge points",st.session_state.score)
    st.metric("Open trades",len(st.session_state.positions))
    st.metric("Realized account return",f"{st.session_state.closed_pnl:,.2f} USDT")
    st.markdown("**Check your own trading discipline**")
    for prompt in ["Compare executable bid/ask basis, not last price",
                   "Check available depth before sizing the hedge",
                   "Reserve capital for BOTH legs and margin",
                   "Estimate fees and opportunity cost",
                   "Remember that perpetual funding changes over time"]:
        st.checkbox(prompt)
st.divider()
st.caption("SpreadLab | Educational paper trading only. No private API keys, no actual order routing, no trading recommendations.")
