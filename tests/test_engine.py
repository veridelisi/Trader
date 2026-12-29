from engine import normalize, synthetic, walk, trade, carry, annual_basis, required_capital, projected, closeout

def sample():
    spot=normalize([[99,3],[98,3]],[[100,3],[101,3]],"test")
    future=normalize([[103,2],[102,4]],[[104,2],[105,4]],"test")
    return spot,future

def test_short_basis():
    spot,future=sample()
    p=trade(spot,future,"Short basis",2)
    assert p["spread"]==3
    assert p["spot_fill"]==100

def test_long_basis():
    spot,future=sample()
    p=trade(spot,future,"Long basis",2)
    assert p["future_fill"]==104
    assert p["spot_fill"]==99

def test_insufficient_liquidity():
    spot,future=sample()
    try:
        trade(spot,future,"Short basis",7)
        assert False
    except ValueError:
        pass

def test_walk_vwap():
    spot,future=sample()
    q,avg,left=walk(future,"sell",3)
    assert q==3 and left==0
    assert abs(avg-(103*2+102)/3)<1e-9

def test_financing_and_capital():
    spot,future=sample()
    p=trade(spot,future,"Short basis",2)
    assert required_capital(100,2,"Short basis",20)==240
    assert carry(100,39,12)>100
    assert annual_basis(100,101,30)>10
    assert projected(p,8,3,30,5)<p["spread"]*p["qty"]
    assert closeout(p,spot,future,5)<0
