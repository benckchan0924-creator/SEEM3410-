"""Terminating two-hour session, time in minutes."""
from collections import deque
from heapq import heappop, heappush
import numpy as np

HORIZON = 120
BASE = 2
MAX_SERVICE = 2.0
MIN_OPEN = 12
LOW = 0

def roster(seed, totals, share=.055, peak=.48, speed=1):
    rng = np.random.default_rng(seed)
    total = rng.choice(totals)
    n = rng.binomial(total, share * .10)
    center = rng.uniform(40, 80)
    burst = rng.random(n) < peak
    arrivals = rng.uniform(0, HORIZON, n)
    arrivals[burst] = rng.uniform(center-15, center+15, burst.sum())
    service = rng.triangular(.25, .55, 1.25, n) * speed
    return np.sort(arrivals), service

def simulate(arrivals, service, threshold=None, delay=3, budget=48, fixed_start=38, trace=False):
    # Base servers remain deployed until the session drains. Reserve can cycle.
    assert all(0 < s <= MAX_SERVICE for s in service)
    events = [(float(a), 2, i) for i,a in enumerate(arrivals)]
    from heapq import heapify
    heapify(events)
    queue = deque()
    busy = [False]*(BASE+1)
    state = 'off'
    charged = 0.
    request = opened = 0.
    first = np.nan
    start = np.full(len(arrivals), np.nan)
    completed = 0
    end = HORIZON
    for minute in range(HORIZON+1):
        heappush(events,(minute,3,-1))
    def close(t):
        nonlocal state, charged
        charged += t-request
        state = 'off'
    while events:
        t = events[0][0]
        review = False
        while events and events[0][0]==t:
            _,kind,i = heappop(events)
            if kind==0:
                busy[i]=False
                completed+=1
                end=max(end,t)
                if i==BASE and state=='closing': close(t)
            elif kind==1:
                state='open'
                opened=t
                if np.isnan(first): first=t
            elif kind==2: queue.append(i)
            else: review=True
        if review and state=='open':
            # Reserve one review interval and longest service before authorizing work.
            exhausted = charged+t-request+1+MAX_SERVICE > budget
            quiet = threshold is not None and len(queue)<=LOW and t-opened>=MIN_OPEN
            if exhausted or quiet or t>=HORIZON:
                state='closing'
                if not busy[BASE]: close(t)
        if review and state=='off' and t+delay+MIN_OPEN<=HORIZON:
            trigger = t==fixed_start if threshold is None else len(queue)>=threshold
            if trigger and charged+delay+MIN_OPEN+MAX_SERVICE+1<=budget:
                request=t
                state='pending'
                heappush(events,(t+delay,1,-1))
        for server in range(BASE+1):
            if not queue: break
            if busy[server] or (server==BASE and state!='open'): continue
            i=queue.popleft()
            start[i]=t
            busy[server]=True
            heappush(events,(t+service[i],0,server))
    assert completed==len(arrivals) and not queue and np.all(np.diff(start)>=0)
    assert state=='off' and charged<=budget+1e-8
    wait=start-arrivals
    paid=BASE*end+charged
    result=[wait.mean(),np.percentile(wait,90),100*sum(service)/paid,paid/60,charged,first]
    return (result,start,end) if trace else result
