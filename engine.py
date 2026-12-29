from dataclasses import dataclass
from datetime import datetime, timezone
import random

@dataclass
class Book:
    bids: list
    asks: list
    source: str
    timestamp: str
    @property
    def bid(self): return self.bids[0][0]
    @property
    def ask(self): return self.asks[0][0]

def normalize(bids,asks,source):
    b=sorted([(float(p),float(q)) for p,q,*_ in bids if float(q)>0],reverse=True)
    a=sorted([(float(p),float(q)) for p,q,*_ in asks if float(q)>0])
    if not b or not a or b[0][0]>=a[0][0]: raise ValueError("Invalid or crossed order book")
    return Book(b,a,source,datetime.now(timezone.utc).isoformat(timespec="seconds"))

def synthetic(symbol,mid):
    rng=random.Random(symbol)
    tick=max(.01,mid*.00001)
    def make(c):
        return normalize([[round(c-tick*(i+1),5),round(rng.uniform(.2,5),3)] for i in range(20)],
                         [[round(c+tick*(i+1),5),round(rng.uniform(.2,5),3)] for i in range(20)],"SIMULATED — NOT LIVE")
    return make(mid),make(mid*1.015)

def walk(book,direction,qty):
    levels=book.asks if direction=="buy" else book.bids
    remaining=qty
    notional=0.
    for price,available in levels:
        filled=min(remaining,available)
        remaining-=filled
        notional+=filled*price
        if remaining<=1e-10: break
    return qty-remaining,notional/(qty-remaining) if qty>remaining else 0.,remaining

def trade(spot,future,side,qty):
    if qty<=0: raise ValueError("Quantity must be positive")
    short=side=="Short basis"
    fq,fp,fu=walk(future,"sell" if short else "buy",qty)
    sq,sp,su=walk(spot,"buy" if short else "sell",qty)
    if fu>1e-9 or su>1e-9: raise ValueError("Insufficient visible depth for BOTH legs. Reduce size.")
    return dict(side=side,qty=qty,spot_fill=sp,future_fill=fp,spread=(fp-sp if short else sp-fp),
                timestamp=datetime.now(timezone.utc).isoformat(timespec="seconds"))

def carry(spot,rate,days):
    return spot*(1+rate/36500)**days

def annual_basis(s,f,days):
    return (f/s-1)*365/max(days,1)*100

def required_capital(spot,qty,side,margin):
    return spot*qty*(1+margin/100 if side=="Short basis" else margin/100)

def projected(t,repo,borrow,days,fee_bps):
    s,f,q=t["spot_fill"],t["future_fill"],t["qty"]
    short=t["side"]=="Short basis"
    rate=repo if short else repo-borrow
    funding=(carry(s,rate,days)-s)*q
    basis=t["spread"]*q
    fees=(s+f)*q*fee_bps/10000
    return basis-funding-fees if short else basis+funding-fees

def closeout(t,spot,future,fee_bps):
    q=t["qty"]
    if t["side"]=="Short basis":
        pnl=q*((t["future_fill"]-future.ask)+(spot.bid-t["spot_fill"]))
        exit_cost=q*(future.ask+spot.bid)*fee_bps/10000
    else:
        pnl=q*((future.bid-t["future_fill"])+(t["spot_fill"]-spot.ask))
        exit_cost=q*(future.bid+spot.ask)*fee_bps/10000
    entry_cost=q*(t["spot_fill"]+t["future_fill"])*fee_bps/10000
    return pnl-entry_cost-exit_cost
