import streamlit as st
import pandas as pd
from engine import SHARES, BASE_DATE, EXPIRIES, scenario, settlement_days, break_even, annualized, average_fill, required_capital, pnl
st.set_page_config(page_title="SpreadLab | SSF Trading Challenge",page_icon="📊",layout="wide")
st.markdown("""<style>
.block-container{max-width:1700px;padding-top:1rem}
[data-testid="stMetric"]{background:#f3f7fb;padding:10px;border-radius:8px}
[data-testid="stDataFrame"]{border:1px solid #dce5f0;border-radius:6px}
h1{font-size:1.8rem}
</style>""",unsafe_allow_html=True)
if "cash" not in st.session_state:
    st.session_state.update(cash=10000000.,start=10000000.,step=0,seed=17,order=None,ledger=[],score=0,events=[],last_trade=None)
if "selected_symbol" not in st.session_state:st.session_state.selected_symbol="PGSUS"
def reset(x):
    st.session_state.update(cash=float(x),start=float(x),step=0,seed=st.session_state.seed+1,order=None,ledger=[],score=0,events=[],last_trade=None)
def books(sym,month):return scenario(sym,month,st.session_state.step,st.session_state.seed)
def cash(x):return f"₺{x:,.2f}"
def note(text):
    st.session_state.events.insert(0,{"Step":st.session_state.step,"Event":text})

def next_trade_id():
    return f"T{len(st.session_state.ledger)+1:04d}"

def trade_snapshot(order, status):
    return {
        "Trade ID":order["trade_id"], "Symbol":order["symbol"],
        "Expiry":order["month"], "Direction":order["side"],
        "Contracts":order["contracts"], "Shares":order["contracts"]*100,
        "Status":status, "Futures limit / fill":order["quote"],
        "Futures fill step":order.get("fill_step"),
        "Spot hedge VWAP":order.get("spot_hedge"),
        "Hedge step":order.get("hedge_step"),
        "Gross spread P&L":order.get("gross_pnl"),
        "Projected carry-adjusted P&L":order.get("pnl"),
        "Repo rate %":order["repo"],"Borrow rate %":order["borrow"],
        "Carry days":order["days"],"Fees bps / leg":order["fee"],
        "Reserved capital":order["locked"],"Settlement state":"NOT SETTLED",
    }
st.title("📊 SpreadLab | SSF Trading Terminal")
st.caption("SIMULATED BIST single-stock futures • Full-market scanner → click a stock → order book → quote & spot hedge")
st.warning("SIMULATED MARKET — NOT LIVE. All prices, depth, fills and capital outcomes are educational.",icon="🎮")
with st.sidebar:
    st.header("Challenge settings")
    start=st.selectbox("Starting virtual capital (TRY)",[1000000,10000000,100000000],index=1)
    if st.button("New challenge",use_container_width=True):reset(start);st.rerun()
    repo=st.number_input("Repo annual rate (%)",0.,150.,39.,.5)
    borrow=st.number_input("Stock borrow cost (%)",0.,100.,10.0,.5)
    margin=st.slider("Reserve capital (% of spot notional)",5,100,30,5)
    fee=st.number_input("Fees (bps per leg)",0.,100.,0.,.5)
    delta=st.number_input("Slippage buffer (TRY/share)",0.,10.,.1,.05)
    hints=st.toggle("Show training hints",True)
    st.caption("Simplified training conventions, not official exchange margin rules.")
    if st.button("▶ Move entire market one step",use_container_width=True):
        st.session_state.step+=1;note("Synthetic market advanced");st.rerun()
locked=st.session_state.order["locked"] if st.session_state.order else 0
for c,title,value in zip(st.columns(4),
    ["Simulated equity incl. projected P&L","Available capital","Reserved capital","Trader score"],
    [cash(st.session_state.cash+locked),cash(st.session_state.cash),cash(locked),str(st.session_state.score)]):
    c.metric(title,value)
main_tab,portfolio_tab,rules_tab=st.tabs(["📊 Trading Terminal","💼 Trade History & Portfolio","📘 Rules"])
with main_tab:
    st.subheader("Market Scanner | Spot • M1 • M2 • Spreads • Reverse")
    d1=settlement_days(BASE_DATE,EXPIRIES["M1"])
    d2=settlement_days(BASE_DATE,EXPIRIES["M2"])
    rows=[]
    for sym in SHARES:
        spot1,f1=books(sym,"M1")
        _,f2=books(sym,"M2")
        sb,sa=spot1["bid"][0][0],spot1["ask"][0][0]
        b1,a1=f1["bid"][0][0],f1["ask"][0][0]
        b2,a2=f2["bid"][0][0],f2["ask"][0][0]
        rate1=annualized(sa,b1,d1)
        rev1=annualized(sb,a1,d1)
        rate2=annualized(sa,b2,d2)
        rev2=annualized(sb,a2,d2)
        rate12=annualized(a1,b2,d2-d1)
        rows.append({"Symbol":sym,"Spot Bid":sb,"Spot Ask":sa,
            "M1 Bid":b1,"M1 Ask":a1,"M2 Bid":b2,"M2 Ask":a2,
            "Spot-M1 Spread":round(b1-sa,3),"M1 Rate %":round(rate1,2),
            "Spot-M2 Spread":round(b2-sa,3),"M2 Rate %":round(rate2,2),
            "M1-M2 Spread":round(b2-a1,3),"M1-M2 Rate %":round(rate12,2),
            "Reverse M1 %":round(rev1,2),"Reverse M2 %":round(rev2,2),
            "Signal":"SHORT" if rate1>repo else "LONG" if rev1<repo-borrow else "WAIT"})
    frame=pd.DataFrame(rows)
    styled=frame.style.background_gradient(cmap="RdYlGn",subset=["M1 Rate %","M2 Rate %","M1-M2 Rate %"]).background_gradient(
        cmap="RdYlGn_r",subset=["Reverse M1 %","Reverse M2 %"]).format(precision=2)
    event=st.dataframe(styled,use_container_width=True,hide_index=True,height=490,
        selection_mode="single-row",on_select="rerun",key="market_scanner",
        column_config={"Symbol":st.column_config.TextColumn("Symbol",pinned=True),
            "Signal":st.column_config.TextColumn("Signal")})
    if event.selection.rows:
        st.session_state.selected_symbol=frame.iloc[event.selection.rows[0]]["Symbol"]
    st.caption("Select a row to open its market-depth and trading panel below. Rates are annualized teaching estimates using settlement-to-settlement days; all quotes are synthetic.")
    st.divider()
    symbol=st.session_state.selected_symbol
    h1,h2=st.columns([3,1])
    with h1:st.subheader(f"📌 {symbol} | Interactive Trading Desk")
    with h2:month=st.segmented_control("Contract",["M1","M2"],default="M1",key="detail_expiry",label_visibility="collapsed")
    if month is None:month="M1"
    days=settlement_days(BASE_DATE,EXPIRIES[month])
    s,f=books(symbol,month)
    sb,sa=s["bid"][0][0],s["ask"][0][0]
    fb,fa=f["bid"][0][0],f["ask"][0][0]
    rate=annualized(sa,fb,days)
    reverse=annualized(sb,fa,days)
    a,b,c,d=st.columns(4)
    a.metric("Spot bid / ask",f"{sb:,.2f} / {sa:,.2f}")
    b.metric(f"{month} futures bid / ask",f"{fb:,.2f} / {fa:,.2f}")
    c.metric("Short rate",f"{rate:.2f}%")
    d.metric("Reverse rate",f"{reverse:.2f}%")
    st.caption(f"Reference date: {BASE_DATE:%d %b %Y} | Expiry: {EXPIRIES[month]:%d %b %Y} | Carry: {days} calendar days | One futures contract = 100 shares")
    book_tab,quote_tab,risk_tab=st.tabs(["📚 Order Book","🎯 Quote & Hedge","🛡️ Risk"])
    with book_tab:
        depth=st.segmented_control("Displayed order-book levels",[5,10],default=5,key="depth_levels")
        if depth not in [5,10]:depth=5
        def levels(book):
            return pd.DataFrame([{"Bid Qty":book["bid"][i][1],
                "Bid Price":book["bid"][i][0],"Ask Price":book["ask"][i][0],
                "Ask Qty":book["ask"][i][1]} for i in range(depth)])
        x,y=st.columns(2)
        with x:
            st.markdown(f"**{symbol} | SPOT**")
            st.dataframe(levels(s).style.format({"Bid Price":"{:.2f}","Ask Price":"{:.2f}"}).background_gradient(
                cmap="Greens",subset=["Bid Qty"]).background_gradient(cmap="Oranges",subset=["Ask Qty"]),
                hide_index=True,use_container_width=True,height=390)
        with y:
            st.markdown(f"**{symbol} | FUTURES {month}**")
            st.dataframe(levels(f).style.format({"Bid Price":"{:.2f}","Ask Price":"{:.2f}"}).background_gradient(
                cmap="Greens",subset=["Bid Qty"]).background_gradient(cmap="Oranges",subset=["Ask Qty"]),
                hide_index=True,use_container_width=True,height=390)
        st.caption("Synthetic price levels and quantities. Choose Quote & Hedge to enter your own futures quote.")
    with quote_tab:
        low,high=break_even(sb,sa,repo,borrow,days,delta,SHARES[symbol][2])
        if hints:
            aa,bb=st.columns(2)
            aa.metric("Min short quotation",f"{low:,.4f} TRY")
            bb.metric("Max long quotation",f"{high:,.4f} TRY")
            st.caption("Short: futures sell + spot buy. Long: futures buy + borrowed-stock spot sell. Long benchmark = repo minus stock borrow.")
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
                        st.session_state.order={"trade_id":next_trade_id(),"symbol":symbol,"month":month,"side":side,"contracts":contracts,"quote":quote,"locked":reserve,"stage":"quote","days":days,"repo":repo,"borrow":borrow,"fee":fee,"placed_step":st.session_state.step}
                        note("Futures limit quote placed");st.rerun()
        elif order["stage"]=="quote":
            st.info(f"Working order: {order['symbol']} {order['month']} | {order['side']} | {order['contracts']} contracts at {order['quote']:.4f}")
            if st.button("Cancel order",key="cancel_quote"):
                st.session_state.cash+=order["locked"];st.session_state.order=None;note("Quote cancelled");st.rerun()
            if st.button("▶ Advance to check fill",type="primary",key="advance_fill"):
                st.session_state.step+=1
                _,ff=books(order["symbol"],order["month"])
                level=ff["bid"][0][0] if order["side"]=="Short spread" else ff["ask"][0][0]
                crossed=level>=order["quote"] if order["side"]=="Short spread" else level<=order["quote"]
                if crossed:
                    order["stage"]="hedge";order["fill_step"]=st.session_state.step;note("Futures filled. Spot hedge required!")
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
                        gross=(order["quote"]-avg)*shares if order["side"]=="Short spread" else (avg-order["quote"])*shares
                        order.update(spot_hedge=avg,pnl=estimate,gross_pnl=gross,
                                     hedge_step=st.session_state.step,status="HEDGED — NOT SETTLED")
                        st.session_state.cash+=order["locked"]+estimate
                        record=trade_snapshot(order,"HEDGED — NOT SETTLED")
                        st.session_state.ledger.append(record)
                        st.session_state.last_trade=record.copy()
                        st.session_state.order=None
                        st.session_state.score+=10 if estimate>0 else 3
                        note(f"Spot hedge executed; projected carry P&L {cash(estimate)}");st.rerun()
    with risk_tab:
        st.subheader("Risk controls and hedge exposure")
        stop_ticks=st.slider("Vertical stop (spot ticks)",1,40,15)
        max_steps=st.slider("Time stop (market steps)",1,30,5)
        spot_tick=SHARES[symbol][1]
        n=st.session_state.order["contracts"] if st.session_state.order and st.session_state.order["symbol"]==symbol else 1
        a,b,c=st.columns(3)
        a.metric("Approx. price-stop exposure",cash(stop_ticks*spot_tick*100*n))
        b.metric("Time-stop threshold",f"{max_steps} steps")
        c.metric("Borrow rate",f"{borrow:.1f}%")
        st.info("Stops are advisory in this release; they do not automatically liquidate positions. Use Quote & Hedge to decide when to hedge.")
with portfolio_tab:
    st.subheader("💼 Trade History & Portfolio")
    st.caption("Paper-only records for this challenge. Hedged does NOT mean the futures contract has settled. "
               "Projected carry P&L is not realized cash profit. Records reset on New challenge.")
    projected=sum(float(t["Projected carry-adjusted P&L"] or 0) for t in st.session_state.ledger)
    active=st.session_state.order
    a,b,c,d=st.columns(4)
    a.metric("Initial virtual capital",cash(st.session_state.start))
    b.metric("Available simulated capital",cash(st.session_state.cash))
    c.metric("Currently reserved",cash(locked))
    d.metric("Projected carry P&L",cash(projected))
    x,y,z=st.columns(3)
    x.metric("Hedged, not settled",len(st.session_state.ledger))
    y.metric("Working futures orders",1 if active and active["stage"]=="quote" else 0)
    z.metric("Unhedged share exposure",active["contracts"]*100 if active and active["stage"]=="hedge" else 0)
    st.warning("Training convention: projected carry P&L is credited to virtual capital immediately after "
               "spot hedge. It is NOT actual settlement or realized cash profit.",icon="ℹ️")
    if st.session_state.last_trade:
        last=st.session_state.last_trade
        st.success(f"Last hedge: {last['Trade ID']} · {last['Symbol']} {last['Expiry']} · "
                   f"{last['Contracts']} contract(s) · projected P&L {cash(last['Projected carry-adjusted P&L'])}")
    st.markdown("#### Active orders and exposure")
    if active:
        st.dataframe(pd.DataFrame([trade_snapshot(active,
            "WORKING — NOT FILLED" if active["stage"]=="quote" else "FUTURES FILLED — HEDGE OPEN")]),
            hide_index=True,use_container_width=True)
        if active["stage"]=="hedge":
            st.error("Spot hedge still open. Go back to Quote & Hedge to manage this exposure.")
    else:
        st.info("No working order or unhedged futures exposure.")
    st.markdown("#### Trade history — hedged positions")
    if st.session_state.ledger:
        table=pd.DataFrame(st.session_state.ledger)
        cols=["Trade ID","Symbol","Expiry","Direction","Contracts","Shares","Status",
              "Futures limit / fill","Spot hedge VWAP","Gross spread P&L",
              "Projected carry-adjusted P&L","Settlement state"]
        st.dataframe(table[cols],hide_index=True,use_container_width=True)
        st.download_button("⬇ Download trade history (CSV)",
                           table.to_csv(index=False).encode("utf-8-sig"),
                           file_name="spreadlab_trade_history.csv",mime="text/csv")
        ids=[t["Trade ID"] for t in st.session_state.ledger]
        selected=st.selectbox("Inspect transaction",ids,index=len(ids)-1)
        rec=next(t for t in st.session_state.ledger if t["Trade ID"]==selected)
        st.markdown(f"**{selected} — {rec['Symbol']} {rec['Expiry']} · {rec['Status']}**")
        aa,bb,cc,dd=st.columns(4)
        aa.metric("Futures execution",f"₺{rec['Futures limit / fill']:.4f}")
        bb.metric("Spot hedge VWAP",f"₺{rec['Spot hedge VWAP']:.4f}")
        cc.metric("Gross spread",cash(rec["Gross spread P&L"]))
        dd.metric("Carry-adjusted projection",cash(rec["Projected carry-adjusted P&L"]))
        st.caption(f"Futures fill step: {rec['Futures fill step']}; hedge step: {rec['Hedge step']}. "
                   f"Carry: {rec['Carry days']} days; repo: {rec['Repo rate %']}%; "
                   f"borrow: {rec['Borrow rate %']}%; fee: {rec['Fees bps / leg']} bps/leg. "
                   "No independent maturity settlement is simulated.")
    else:
        st.info("No hedged trades yet. Executing a spot hedge will create a detailed record.")
    st.markdown("#### Event log")
    if st.session_state.events:
        events=pd.DataFrame(st.session_state.events)
        st.dataframe(events,hide_index=True,use_container_width=True)
        st.download_button("⬇ Download event log (CSV)",
                           events.to_csv(index=False).encode("utf-8-sig"),
                           file_name="spreadlab_events.csv",mime="text/csv")
    else:
        st.caption("No events recorded.")
with rules_tab:
    st.subheader("Your mission")
    st.markdown("""1. Scan M1 and M2 spreads and identify a possible basis trade.
2. Inspect synthetic spot and futures ladders before choosing a quote.
3. Place a futures limit order. Capital is reserved from available funds.
4. Advance the market until the opposite quote crosses yours.
5. Hedge in the spot book immediately—or wait and risk slippage.
6. Maximize repo-adjusted paper returns without overallocating capital.""")
    st.info("Training benchmarks: short basis above repo; reverse basis below repo minus stock-borrow cost.")
    st.markdown("**Limitations**: deterministic synthetic quotes; all-or-none fills, no queue or partial execution; simplifying spot-borrow, funding, margin and commission assumptions. A completed hedge is credited immediately as hypothetical carry-adjusted P&L to virtual capital but labelled HEDGED / NOT SETTLED in Trade History. No actual maturity settlement, real cash flow or trade routing.")
    st.table(pd.DataFrame([{"Maturity":"M1","Expiry":"31 Dec 2026","Physical settlement":"05 Jan 2027","Days":12},{"Maturity":"M2","Expiry":"29 Jan 2027","Physical settlement":"02 Feb 2027","Days":40}]))
st.divider()
st.caption("English-only SSF training simulator | no broker connection, live data or real-money transactions.")
