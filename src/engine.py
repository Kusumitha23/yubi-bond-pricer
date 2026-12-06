"""Fixed-rate bullet bonds, valued per supplied face amount."""
from calendar import monthrange
from datetime import date, timedelta
from decimal import Context, Decimal as D, localcontext
from functools import lru_cache

CTX = Context(prec=42)


def number(value):
    if not isinstance(value, (str, int, D)) or isinstance(value, bool):
        raise ValueError("use quoted decimal numbers or integers")
    result = D(value)
    if not result.is_finite():
        raise ValueError("finite number required")
    return result


def fraction(a, b, basis):
    if basis == "30E/360":
        days = 360*(b.year-a.year) + 30*(b.month-a.month) + min(b.day,30)-min(a.day,30)
        return D(days)/360
    return D((b-a).days) / {"ACT/365F":365, "ACT/360":360}[basis]


@lru_cache(maxsize=512, typed=True)
def schedule(issue, maturity, freq, eom, roll, holidays):
    if not issue < maturity or type(freq) is not int or freq not in (1,2,4,12):
        raise ValueError("invalid term or coupon frequency")
    if type(eom) is not bool or roll not in ("following","unadjusted"):
        raise ValueError("unsupported roll")
    if eom and maturity.day != monthrange(maturity.year,maturity.month)[1]:
        raise ValueError("EOM maturity must be month end")
    end = maturity
    periods = []
    blocked = set(holidays)
    while end > issue:
        index = maturity.year*12+maturity.month-1-(len(periods)+1)*(12//freq)
        year, month = divmod(index,12)
        last = monthrange(year,month+1)[1]
        start = max(issue,date(year,month+1,last if eom else min(last,maturity.day)))
        pay = end
        while roll == "following" and (pay.weekday() >= 5 or pay in blocked):
            pay += timedelta(days=1)
        periods.append((start,end,pay))
        end = start
    return tuple(reversed(periods))


def price(term, market, details=False):
    with localcontext(CTX):
        issue, maturity = (date.fromisoformat(term[k]) for k in ("issue","maturity"))
        settle = date.fromisoformat(market["settlement"])
        if settle < issue:
            raise ValueError("settlement precedes issue")
        face, coupon = number(term["face"]), number(term["coupon"])
        freq, basis = term["frequency"], term["basis"]
        if face <= 0 or coupon < 0 or basis not in ("ACT/365F","ACT/360","30E/360"):
            raise ValueError("invalid face, coupon or day count")
        periods = schedule(issue,maturity,freq,term.get("eom",False),term.get("roll","unadjusted"),
                           tuple(sorted(date.fromisoformat(d) for d in term.get("holidays",[]))))
        rate = number(market["yield"])
        base = 1 + rate/freq
        if base <= 0:
            raise ValueError("yield must exceed minus the compounding frequency")
        accrued = dirty = D(0)
        flows = []
        daily_factor = base ** (-D(freq)/365)
        for start,end,pay in periods:
            if pay <= settle:
                continue
            interest = face*coupon*fraction(start,end,basis)
            if settle > start:
                accrued += face*coupon*fraction(start,min(settle,end),basis)
            amount = interest + (face if end == maturity else 0)
            pv = amount * daily_factor ** (pay-settle).days
            dirty += pv
            if details:
                flows.append(dict(start=str(start),end=str(end),payment=str(pay),
                                  amount=str(amount),present_value=str(pv)))
        result = dict(dirty=str(dirty),clean=str(dirty-accrued),accrued=str(accrued))
        if details:
            result["remaining_flows"] = flows
        return result


def elasticity(observations):
    """Signed midpoint price elasticity from two observed price/quantity pairs."""
    with localcontext(CTX):
        (p,q),(r,s) = [[number(v) for v in pair] for pair in observations]
        if min(p,r)<=0 or min(q,s)<0 or p==r or q+s==0:
            raise ValueError("undefined midpoint elasticity")
        return str((s-q)*(p+r)/((r-p)*(q+s)))
