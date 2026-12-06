from platform import platform, machine
from statistics import median
from time import perf_counter_ns
import sys
from src.engine import price

term = dict(issue="2025-01-01",maturity="2030-01-01",frequency=2,
            face=100,coupon="0.06",basis="ACT/365F")
market = {"settlement":"2025-05-12","yield":"0.05"}
price(term,market)
n = int(sys.argv[1]) if len(sys.argv)>1 else 1000
durations = []
start = perf_counter_ns()
for i in range(n):
    market["yield"] = f"0.{300+i%500:04}"
    before = perf_counter_ns()
    price(term,market)
    durations.append((perf_counter_ns()-before)/1000)
elapsed = (perf_counter_ns()-start)/1e9
print(platform(),machine(),sys.version.split()[0],n,round(elapsed,3),"s",
      round(n/elapsed,1),"quotes/s",round(median(durations),1),"median us",
      round(sorted(durations)[(95*n+99)//100-1],1),"p95 us")
