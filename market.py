import requests
from engine import normalize,synthetic

def get(url,params):
    r=requests.get(url,params=params,timeout=6,headers={"User-Agent":"SpreadLab-educational"})
    r.raise_for_status()
    return r.json()

def books(provider,symbol,mid):
    try:
        if provider=="Binance":
            p={"symbol":symbol,"limit":20}
            s=get("https://api.binance.com/api/v3/depth",p)
            f=get("https://fapi.binance.com/fapi/v1/depth",p)
            return normalize(s["bids"],s["asks"],"Binance public REST"),normalize(f["bids"],f["asks"],"Binance public REST"),""
        if provider=="Bybit":
            def one(category):
                d=get("https://api.bybit.com/v5/market/orderbook",{"category":category,"symbol":symbol,"limit":50})
                if d["retCode"]!=0: raise ValueError(d.get("retMsg","Exchange unavailable"))
                return normalize(d["result"]["b"],d["result"]["a"],"Bybit public REST")
            return one("spot"),one("linear"),""
        s,f=synthetic(symbol,mid)
        return s,f,"Synthetic demonstration selected"
    except (requests.RequestException,ValueError,KeyError,TypeError) as e:
        s,f=synthetic(symbol,mid)
        return s,f,str(e)
