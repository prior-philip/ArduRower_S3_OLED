#!/usr/bin/env python3
"""Replay a raw pulse log (PULSE_LOG 1) through the flywheel stroke detection of the firmware.
usage: replay_flywheel_log.py <log> [magnets] [accel_pct]"""
import sys
log = sys.argv[1]
M = int(sys.argv[2]) if len(sys.argv) > 2 else 2
ACC = int(sys.argv[3]) if len(sys.argv) > 3 else 6
LOCK_PCT, LOCK_MIN, LOCK_FIRST = 50, 900, 1400
RATIO = M * 0.789                     # pulses per meter (CLICKS_PER_METER_PER_MAGNET)

ev = [(int(t), int(v)) for l in open(log) if l.startswith('E,') for _, t, v in [l.strip().split(',')]]
pulses, last = [], -10**9             # 15 ms debounce on all edges, count on closing edge
for t, v in ev:
    if t - last >= 15000:
        last = t
        if v == 0:
            pulses.append(t // 1000)

S = dict(lastPulse=0, lastStroke=0, lastPeriod=0, iv=[], periods=[], strokes=0)
def pulse(t):
    iv = t - S['lastPulse']; S['lastPulse'] = t
    if iv > 3000:
        S['iv'] = []; return
    prev = S['iv'][-M] if len(S['iv']) >= M else 0
    S['iv'] = (S['iv'] + [iv])[-M:]
    since = t - S['lastStroke']
    lock = LOCK_FIRST if (S['lastStroke'] == 0 or S['lastPeriod'] == 0) else max(LOCK_MIN, S['lastPeriod'] * LOCK_PCT // 100)
    if prev > iv and (prev - iv) * 100 > iv * ACC and (S['lastStroke'] == 0 or since >= lock):
        if S['lastStroke'] and since < 6000:
            S['lastPeriod'] = since; S['periods'] = (S['periods'] + [since])[-3:]
        else:
            S['lastPeriod'] = 0
        S['lastStroke'] = t; S['strokes'] += 1
def update(now):
    per = sum(S['periods']) // len(S['periods']) if S['periods'] else 0
    to = max(3000, 2 * per) if per else 3000
    if S['lastStroke'] and now - S['lastStroke'] < to:
        return 60000 / per if per else 0
    S['periods'] = []; S['lastPeriod'] = 0
    return 0

i, clicks_old, n = 0, 0, 0
print(" time   spm   m/s   pace   dist  strokes")
for now in range(pulses[0], pulses[-1] + 4000, 1000):
    while i < len(pulses) and pulses[i] <= now:
        pulse(pulses[i]); i += 1
    spm = update(now)
    v = (i - clicks_old) / RATIO; clicks_old = i
    n += 1
    if n % 5 == 0 and (spm or v):
        pace = f"{int(500/v)//60}:{int(500/v)%60:02d}" if v > 0.3 else "--:--"
        print(f"{now/1000:6.0f}s {spm:5.1f} {v:5.2f} {pace:>6} {i/RATIO:6.0f}m {S['strokes']:4d}")
print("total strokes", S['strokes'])
