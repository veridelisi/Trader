"""Fully synthetic BIST SSF paper-market engine, no API access."""
import math,random
from datetime import date,timedelta
SHARES={"PGSUS":(162.50,.10,.05),"THYAO":(284.40,.25,.25),"SASA":(3.24,.01,.01),"ASTOR":(106.70,.10,.05),"ARCLK":(112.40,.10,.05),"AEFES":(15.72,.01,.01),"AKBNK":(67.10,.05,.05),"TUPRS":(201.40,.10,.05)}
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
def ladder(mid,tick,seed,depth=6):
    r=random.Random(str(seed)); bid=round_tick(mid-tick/2,tick,False);ask=round_tick(mid+tick/2,tick,True)
    return {"bid":[(round(bid-i*tick,6),r.randrange(300,2400,100)) for i in range(depth)],"ask":[(round(ask+i*tick,6),r.randrange(300,2400,100)) for i in range(depth)]}
def scenario(symbol,month,step,seed=17):
    price,st,ft=SHARES[symbol]
    rng=random.Random(f"{symbol}:{month}:{seed}")
    price=max(st*10,price+sum(rng.choice([-2,-1,-1,0,0,1,1,2])*st for _ in range(step)))
    days=settlement_days(BASE_DATE,EXPIRIES[month])
    basis={"PGSUS":5.93,"THYAO":44,"SASA":19.3,"ASTOR":22.4,"ARCLK":23.2,"AEFES":37.98,"AKBNK":45.2,"TUPRS":40.5}[symbol]+math.sin(step*.71+len(symbol))*3.2
    return ladder(price,st,f"s:{symbol}:{month}:{step}:{seed}"),ladder(price*(1+basis*days/36500),ft,f"f:{symbol}:{month}:{step}:{seed}")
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
