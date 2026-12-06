"""Rank under-25k-visit games most likely to pass 100k visits in 30 days.

For each snapshot in /input/<id>.in, write {"ranked": [...]} to
/output/<id>.out. Each eligible game's daily visits are fitted with a
robust (Theil-Sen) log-linear trend, so a one-day spike cannot fake
growth; the fitted level is projected 30 days forward with growth
lasting longer for games with longer sessions. A snapshot whose
established games are drifting down is treated as a week where
nothing breaks out and gets an empty list.
"""

import json
import math  # log trend, exponential projection
import os
import statistics


def analyze(g):
    d = g.get('daily_visits') or []
    age = g.get('days_since_release', 99)
    active = d[max(0, len(d) - age):] if age < len(d) else d
    if not active:
        active = d
    pts = [(i, math.log(v + 1)) for i, v in enumerate(active) if v > 0]
    slope = 0.0
    fitted_last = active[-1] if active else 0
    if len(pts) >= 2:
        slopes = [(pts[j][1] - pts[i][1]) / (pts[j][0] - pts[i][0])
                  for i in range(len(pts)) for j in range(i + 1, len(pts))]
        slope = statistics.median(slopes)
        inter = statistics.median([y - slope * x for x, y in pts])
        fitted_last = math.exp(inter + slope * pts[-1][0]) - 1
    visits = g.get('visits', 0)
    fav = g.get('favorites', 0) / visits if visits else 0.0
    sess = g.get('avg_session_min', 0) or 0
    last3 = sum(active[-3:]) / len(active[-3:]) if active else 0
    return slope, max(fitted_last, 0), fav, sess, len(active), last3


def predict(g):
    slope, base, fav, sess, nact, last3 = analyze(g)
    r = slope
    if nact <= 2:
        r = 0.08 if (sess >= 12 and fav >= 0.06) else max(slope, 0.02)
        base = last3
    r = max(-0.05, min(0.2, r))
    dur = max(3.0, min(30.0, 4 + 0.4 * sess))
    proj = 0.0
    level = base
    for t in range(1, 31):
        if t <= dur:
            level = base * math.exp(r * t)
        proj += min(level, 30000)
    return g.get('visits', 0) + proj


def drift_est(snap):
    est = [g for g in snap.get('games', []) if g.get('visits', 0) >= 25000]
    if not est:
        return 1.0
    n = len(est[0].get('daily_visits') or [])
    if n == 0:
        return 1.0
    tot = [sum((g.get('daily_visits') or [0] * n)[i] for g in est) for i in range(n)]
    k = min(3, n)
    first = sum(tot[:k]) / k
    return (sum(tot[-k:]) / k) / first if first else 1.0


def rank(snap):
    if drift_est(snap) < 0.93:
        return []
    elig = [g for g in snap.get('games', []) if g.get('visits', 0) < 25000]
    ranked = sorted(elig, key=lambda g: -predict(g))
    return [g['id'] for g in ranked if predict(g) >= 90000][:10]


def main():
    in_dir = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out_dir, exist_ok=True)
    for name in sorted(os.listdir(in_dir)):
        if not name.endswith('.in'):
            continue
        with open(os.path.join(in_dir, name), encoding='utf-8') as f:
            snap = json.load(f)
        answer = json.dumps({'ranked': rank(snap)}, separators=(',', ':'))
        with open(os.path.join(out_dir, name[:-3] + '.out'), 'w', encoding='utf-8') as f:
            f.write(answer + '\n')


if __name__ == '__main__':
    main()
