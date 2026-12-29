import streamlit as st
import pandas as pd
from engine import SHARES,BASE_DATE,EXPIRIES,scenario,settlement_days,break_even,annualized,average_fill,required_capital,pnl
st.set_page_config(page_title="SpreadLab | SSF Trading Challenge",page_icon="📊",layout="wide")
st.markdown('<style>.block-container{max-width:1450px;padding-top:1.2rem}[data-testid="stMetric"]{background:#f3f7fb;padding:12px;border-radius:10px}</style>',unsafe_allow_html=True)
if "cash" not in st.session_state:
    st.session_state.update(cash=10000000.,start=10000000.,step=0,seed=17,order=None,ledger=[],score=0,events=[])
def reset(x):
    st.session_state.update(cash=float(x),start=float(x),step=0,seed=st.session_state.seed+1,order=None,ledger=[],score=0,events=[])
def books(sym,month):return scenario(sym,month,st.session_state.step,st.session_state.seed)
def cash(x):return f"₺{x:,.2f}"
def note(text):st.session_state.events.insert(0,{"Step":st.session_state.step,"Event":text})
st.title("📊 SpreadLab — The SSF Trading Challenge")
st.warning("SIMULATION ONLY: all prices and order-book levels are synthetic. No live feed, broker connection or real orders.",icon="🎮")
st.caption("Single-stock futures (SSF) • Spot / M1 / M2 • Capital allocation • Quote / fill / spot hedge")
with st.sidebar:
    st.header("Game settings")
    start=st.selectbox("Starting virtual capital (TRY)",[1000000,10000000,100000000],index=1)
    if st.button("New challenge",use_container_width=True):reset(start);st.rerun()
    repo=st.number_input("Repo annual rate (%)",0.,150.,39.,.5)
    borrow=st.number_input("Stock borrow cost (%)",0.,100.,10.0,.5)
    margin=st.slider("Reserve capital (% of spot notional)",5,100,30,5)
    fee=st.number_input("Fees (bps per leg)",0.,100.,0.,.5)
    delta=st.number_input("Slippage buffer (TRY/share)",0.,10.,.1,.05)
    hints=st.toggle("Show training hints",True)
    st.caption("Parameters are simplified educational assumptions, not official exchange margin.")
    st.markdown(f"**Market step: {st.session_state.step}**")
    if st.button("▶ Move market one step",use_container_width=True):
        st.session_state.step+=1;note("Synthetic market advanced");st.rerun()
locked=st.session_state.order["locked"] if st.session_state.order else 0
metrics=st.columns(4)
for c,title,value in zip(metrics,["Booked virtual equity","Available cash","Capital reserved","Challenge score"],[cash(st.session_state.cash+locked),cash(st.session_state.cash),cash(locked),str(st.session_state.score)]):
    c.metric(title,value)
scan,terminal,portfolio,rules=st.tabs(["📈 Market Scanner","🎯 Trading Challenge","💼 Capital & Portfolio","📘 How it works"])
with scan:
    st.subheader("Synthetic SSF scanner — spot, M1 and M2")
    data=[]
    d1=settlement_days(BASE_DATE,EXPIRIES["M1"]);d2=settlement_days(BASE_DATE,EXPIRIES["M2"])
    for symbol in SHARES:
        s1,f1=books(symbol,"M1");_,f2=books(symbol,"M2")
        sb,sa=s1["bid"][0][0],s1["ask"][0][0]
        b1,a1=f1["bid"][0][0],f1["ask"][0][0]
        b2,a2=f2["bid"][0][0],f2["ask"][0][0]
        rate=annualized(sa,b1,d1);reverse=annualized(sb,a1,d1)
        signal="SHORT" if rate>repo else "LONG" if reverse<repo-borrow else "WAIT"
        data.append({"Share":symbol,"Spot bid":sb,"Spot ask":sa,"M1 bid":b1,"M1 ask":a1,"M1 rate %":round(rate,2),"M1 reverse %":round(reverse,2),"M2 bid":b2,"M2 ask":a2,"M2 rate %":round(annualized(sa,b2,d2),2),"M2 reverse %":round(annualized(sb,a2,d2),2),"Signal":signal})
    st.dataframe(pd.DataFrame(data),hide_index=True,use_container_width=True)
    a,b,c=st.columns(3);a.metric("Repo hurdle",f"{repo}%");b.metric("Long hurdle",f"{repo-borrow}%");c.metric("Contract size","100 shares")
    st.caption("M1 = 12 settlement-to-settlement days; M2 = 40 days in the reference 22 Dec 2026 exercise. Screening signals do not account for executable depth or slippage.")
with terminal:
    symbol=st.selectbox("Share",list(SHARES))
    month=st.radio("Futures expiry",["M1","M2"],horizontal=True)
    days=settlement_days(BASE_DATE,EXPIRIES[month])
    s,f=books(symbol,month)
    st.caption(f"Reference date: {BASE_DATE:%d %b %Y} · Expiry: {EXPIRIES[month]:%d %b %Y} · Carry horizon: {days} days · 100 shares per contract")
    def df(book):
        return pd.DataFrame([{"Bid size":book["bid"][i][1],"Bid price":book["bid"][i][0],"Ask price":book["ask"][i][0],"Ask size":book["ask"][i][1]} for i in range(6)])
    a,b=st.columns(2)
    with a:st.markdown("**SPOT: 6 price levels**");st.dataframe(df(s),hide_index=True,use_container_width=True)
    with b:st.markdown(f"**FUTURES {month}: 6 price levels**");st.dataframe(df(f),hide_index=True,use_container_width=True)
    low,high=break_even(s["bid"][0][0],s["ask"][0][0],repo,borrow,days,delta,SHARES[symbol][2])
    if hints:
        a,b=st.columns(2);a.metric("Minimum short price",f"{low:,.4f}");b.metric("Maximum long price",f"{high:,.4f}")
        st.caption("Short: sell futures then buy spot. Long: buy futures then sell borrowed spot. Prices reflect funding and selected slippage buffer.")
    order=st.session_state.order
    if order is None:
        st.subheader("Stage 1 — Quote the futures")
        side=st.radio("Trade direction",["Short spread","Long spread","No trade"],horizontal=True)
        if side=="No trade":
            if st.button("Pass this opportunity"):
                st.session_state.score+=2;note("Decided not to trade");st.success("Risk discipline: no capital used.")
        else:
            contracts=st.number_input("Futures contracts",min_value=1,max_value=3000,value=1,step=1)
            tick=SHARES[symbol][2]
            suggested=f["bid"][0][0] if side=="Short spread" else f["ask"][0][0]
            quote=st.number_input("Your limit quote (TRY)",min_value=.001,value=float(suggested),step=float(tick),format="%.4f")
            reserve=required_capital(s["ask"][0][0],contracts,margin)
            st.metric("Required capital reservation",cash(reserve))
            if reserve>st.session_state.cash:st.error("Insufficient capital. Reduce your order.")
            if st.button("Place virtual futures limit",type="primary",disabled=reserve>st.session_state.cash):
                if abs(quote/tick-round(quote/tick))>1e-5:st.error(f"Price must use the futures tick: {tick}")
                else:
                    st.session_state.cash-=reserve
                    st.session_state.order={"symbol":symbol,"month":month,"side":side,"contracts":contracts,"quote":quote,"locked":reserve,"stage":"quote","days":days,"repo":repo,"borrow":borrow,"fee":fee}
                    note("Futures limit quote placed");st.rerun()
    elif order["stage"]=="quote":
        st.info(f"Working order: {order['symbol']} {order['month']} | {order['side']} | {order['contracts']} contracts at {order['quote']:.4f}")
        if st.button("Cancel order"):
            st.session_state.cash+=order["locked"];st.session_state.order=None;note("Quote cancelled");st.rerun()
        if st.button("▶ Advance to check fill",type="primary"):
            st.session_state.step+=1
            _,ff=books(order["symbol"],order["month"])
            level=ff["bid"][0][0] if order["side"]=="Short spread" else ff["ask"][0][0]
            crossed=level>=order["quote"] if order["side"]=="Short spread" else level<=order["quote"]
            if crossed:
                order["stage"]="hedge";note("Futures quote virtually filled. Spot hedge required!")
            else:note("Quote remains resting; market has not crossed the limit.")
            st.rerun()
    else:
        st.error("Stage 2 — Futures filled. Spot hedge still open! No cancellation after fill.")
        if symbol!=order["symbol"] or month!=order["month"]:
            st.warning("Choose the original share and maturity to hedge.")
        else:
            if st.button("▶ Wait and accept spot price risk"):
                st.session_state.step+=1;note("Delayed spot hedge");st.rerun()
            shares=order["contracts"]*100
            levels=s["ask"] if order["side"]=="Short spread" else s["bid"]
            avg=average_fill(levels,shares)
            if avg is None:st.warning("Not enough visible depth for the whole spot hedge. The position remains open.")
            else:
                estimate=pnl(order["side"],order["contracts"],order["quote"],avg,order["repo"],order["borrow"],order["days"],order["fee"])
                a,b=st.columns(2);a.metric("Spot hedge VWAP",cash(avg));b.metric("Repo-adjusted illustrative P&L",cash(estimate))
                if st.button("Execute virtual spot hedge",type="primary"):
                    order.update(spot_hedge=avg,pnl=estimate,hedge_step=st.session_state.step)
                    st.session_state.cash+=order["locked"]+estimate
                    st.session_state.ledger.append(order.copy());st.session_state.order=None
                    st.session_state.score+=10 if estimate>0 else 3
                    note(f"Spot hedge completed; outcome {cash(estimate)}");st.rerun()
with portfolio:
    st.subheader("Virtual cash & capital management")
    a,b,c=st.columns(3)
    a.metric("Initial funds",cash(st.session_state.start))
    b.metric("Locked capital",cash(locked))
    c.metric("Booked P&L",cash(st.session_state.cash+locked-st.session_state.start))
    if st.session_state.ledger:
        table=pd.DataFrame(st.session_state.ledger);st.dataframe(table,hide_index=True,use_container_width=True)
        st.download_button("Download trade ledger (.csv)",table.to_csv(index=False),"spreadlab_ledger.csv","text/csv")
    else:st.info("No completed two-leg trades yet.")
    if st.session_state.events:st.dataframe(pd.DataFrame(st.session_state.events),hide_index=True,use_container_width=True)
with rules:
    st.subheader("Your mission")
    st.markdown("""1. Scan M1 and M2 spreads and identify a possible basis trade.
2. Inspect synthetic spot and futures ladders before choosing a quote.
3. Place a futures limit order. Capital is reserved from available funds.
4. Advance the market until the opposite quote crosses yours.
5. Hedge in the spot book immediately—or wait and risk slippage.
6. Maximize repo-adjusted paper returns without overallocating capital.""")
    st.info("Training benchmarks: short basis above repo; reverse basis below repo minus stock-borrow cost.")
    st.markdown("**Limitations**: deterministic synthetic quotes; all-or-none fills, no queue or partial execution; simplifying spot-borrow, funding, margin and commission assumptions. A completed hedge is settled immediately as a hypothetical carry-adjusted P&L, not an actual cash flow. No trade routing.")
    st.table(pd.DataFrame([{"Maturity":"M1","Expiry":"31 Dec 2026","Physical settlement":"05 Jan 2027","Days":12},{"Maturity":"M2","Expiry":"29 Jan 2027","Physical settlement":"02 Feb 2027","Days":40}]))
st.divider()
st.caption("SpreadLab • English SSF simulator based on the uploaded spread-and-maturity presentation • No live exchange data required")
