from datetime import date
from engine import *
def test_settlement():
    assert settlement_days(date(2026,12,22),date(2026,12,31))==12
    assert settlement_days(date(2026,12,22),date(2027,1,29))==40
def test_break_even():
    short,long=break_even(162.5,162.6,39,9.5,12,0,.05)
    assert short==164.70
    assert 164<=long<=164.15
def test_ladders():
    spot,fut=scenario("PGSUS","M1",1)
    assert spot["bid"][0][0]<spot["ask"][0][0]
    assert fut["bid"][0][0]<fut["ask"][0][0]
    assert average_fill(spot["ask"],100) is not None
    assert average_fill(spot["ask"],100000) is None
def test_capital():
    assert required_capital(162.6,2,30)==9756
def test_carry():
    assert compound(100,39,12)>100
    assert pnl("Short spread",1,164.7,162.6,39,9.5,12,0)>0
