"""Fully synthetic BIST SSF paper-market engine, no API access."""
import math,random
from datetime import date,timedelta
SHARES={
"AEFES":(14.37,.01,.01),"AKBNK":(59.05,.05,.01),"AKSEN":(62.55,.05,.01),
"ALARK":(103.60,.10,.05),"ARCLK":(56.60,.05,.01),"ASELS":(392.,.25,.05),
"ASTOR":(143.40,.10,.05),"BIMAS":(408.,.25,.25),"BRSAN":(710.50,.50,.10),
"CIMSA":(37.38,.02,.01),"DOAS":(96.,.05,.01),"DOHOL":(18.93,.01,.01),
"EKGYO":(15.75,.01,.01),"ENJSA":(109.30,.10,.05),"ENKAI":(83.10,.05,.01),
"EREGL":(31.72,.02,.01),"FROTO":(61.55,.05,.01),"GARAN":(142.90,.10,.05),
"GUBRF":(276.25,.25,.05),"HALKB":(40.,.02,.01),"HEKTS":(1.48,.01,.01),
"ISCTR":(13.80,.01,.01),"KCHOL":(183.60,.10,.05),"KRDMD":(32.66,.02,.01),
"M GROS":(415.,.25,.10),"ODAS":(3.39,.01,.01),"OYAKC":(16.49,.01,.01),
"PETKM":(15.13,.01,.01),"PGSUS":(167.,.10,.05),"SAHOL":(75.70,.05,.01),
"SASA":(1.26,.01,.01),"SISE":(31.80,.02,.01),"SOKM":(36.,.02,.01),
"TAVHL":(279.,.25,.05),"TCELL":(83.15,.05,.01),"THYAO":(337.25,.25,.05),
"TKFEN":(171.95,.10,.05),"TOASO":(297.25,.25,.05),"TUPRS":(201.40,.10,.05)}
SHARES["MGROS"]=SHARES.pop("M GROS")
CONTRACT_SHARES=100
BASE_DATE=date(2026,12,22)
EXPIRIES={"M1":date(2026,12,31),"M2":date(2027,1,29)}
def workday_add(x,n):
    while n:
        x+=timedelta(days=1)
        if x.weekday()<5 and x!=date(2027,1,1):n-=1
    return x
def settlement_days(trade_day,expiry):
    return (workday_add(expiry,2)-workday_add(trade_day,2)).days
def round_tick(x,t,up):
    return round((math.ceil(x/t-1e-9) if up else math.floor(x/t+1e-9))*t,6)
def compound(x,r,days):return x*(1+r/36500)**days
def break_even(bid,ask,repo,borrow,days,delta,tick):
    return round_tick(compound(ask,repo,days)+delta,tick,True),round_tick(compound(bid,repo-borrow,days)-delta,tick,False)
def annualized(s,f,d):return (f/s-1)*365/max(1,d)*100
def ladder(mid,tick,seed,depth=10):
    r=random.Random(str(seed)); bid=round_tick(mid-tick/2,tick,False);ask=round_tick(mid+tick/2,tick,True)
    return {"bid":[(round(bid-i*tick,6),r.randrange(300,2400,100)) for i in range(depth)],"ask":[(round(ask+i*tick,6),r.randrange(300,2400,100)) for i in range(depth)]}
def scenario(symbol,month,step,seed=17):
    price,st,ft=SHARES[symbol]
    rng=random.Random(f"{symbol}:{seed}")
    price=max(st*10,price+sum(rng.choice([-2,-1,-1,0,0,1,1,2])*st for _ in range(step)))
    days=settlement_days(BASE_DATE,EXPIRIES[month])
    basis={"PGSUS":40.8,"THYAO":41.5,"SASA":56.8,"ASTOR":34.9,"ARCLK":38.0,"AEFES":44.9,"AKBNK":46.2,"TUPRS":42.3}.get(symbol, 28+(sum(map(ord,symbol))%23))+math.sin(step*.71+len(symbol))*3.2
    return ladder(price,st,f"s:{symbol}:{step}:{seed}"),ladder(price*(1+basis*days/36500),ft,f"f:{symbol}:{month}:{step}:{seed}")
def average_fill(levels,shares):
    left=shares;total=0
    for price,qty in levels:
        take=min(qty,left);left-=take;total+=take*price
        if left<=0:break
    return total/shares if shares>0 and left<=0 else None
def required_capital(price,contracts,margin):return price*100*contracts*margin/100
def pnl(side,n,quote,spot,repo,borrow,days,fees):
    shares=n*100; costs=(quote+spot)*shares*fees/10000
    if side=="Short spread":return (quote-compound(spot,repo,days))*shares-costs
    return (compound(spot,repo-borrow,days)-quote)*shares-costs
