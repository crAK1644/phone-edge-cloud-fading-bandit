# Usage: python3 pick.py <tuning folder made by tune.sh>
# Applies the rule chosen in LOG.md D-11 ("fast among safe") to each learner separately:
# keep the settings whose mean failed % is at most 1 point above the lowest, then pick the lowest mean service time.
# Means are over all runs of a setting (3 phone counts x 3 pilot seeds), each run weighted equally.
# Failed % = failed / (done + failed), as in summary.sh.
import glob, os, re, sys
from collections import defaultdict

runs = defaultdict(dict)  # setting label -> {run name: (failed %, service s)}
for f in glob.glob(os.path.join(sys.argv[1], '*', '*', 'out', '*_ALL_APPS_GENERIC.log')):
    label, run = f.split(os.sep)[-4:-2]
    a = open(f).read().splitlines()[1].split(';')
    done, failed, service = float(a[0]), float(a[1]), float(a[4])
    # Guard: the settings printed in run.log must be the ones the folder name says (h, F, BETA)
    log = open(os.path.join(os.path.dirname(os.path.dirname(f)), 'run.log')).read()
    want = {{'b': 'BETA'}.get(k, k): float(v) for k, v in re.findall(r'_([hFb])([\d.]+)', label)}
    got = {k: float(v) for k, v in re.findall(r'\b(h|F|BETA)=([\d.]+(?:E-?\d+)?)', log)}   # Java prints 0.0001 as 1.0E-4 (LOG.md C-27)
    if any(got.get(k) != v for k, v in want.items()):
        sys.exit(f'settings mismatch in {label}/{run}: folder says {want}, run.log says {got}')
    runs[label][run] = (100 * failed / (done + failed), service)

def mean(xs):
    return sum(xs) / len(xs)

for learner in ('PLAIN_BANDIT', 'FADING_BANDIT'):
    rows = []
    for label, r in runs.items():
        if label.startswith(learner + '_'):
            per = {n: [v for k, v in r.items() if k.startswith(f'n{n}_')] for n in (200, 600, 1000)}
            rows.append((label, len(r), mean([v[0] for v in r.values()]), mean([v[1] for v in r.values()]), per))
    if not rows:
        continue
    best_fail = min(row[2] for row in rows)
    safe = [row for row in rows if row[2] <= best_fail + 1.0]
    winner = min(safe, key=lambda row: row[3])
    print(f'\n{learner}: lowest mean failed {best_fail:.2f}%, safe limit {best_fail + 1:.2f}%')
    print(f'{"setting":34s} runs  failed  service   | failed % / service s at 200, 600, 1000 phones')
    for label, n, fail, serv, per in sorted(rows, key=lambda row: row[3]):
        mark = 'WINNER' if label == winner[0] else ('safe' if fail <= best_fail + 1.0 else '')
        cells = '  '.join(f'{mean([v[0] for v in per[p]]):5.2f}/{mean([v[1] for v in per[p]]):5.2f}' if per[p] else '   -/-   '
                          for p in (200, 600, 1000))
        print(f'{label:34s} {n:4d}  {fail:5.2f}%  {serv:6.2f} s  | {cells}  {mark}' + ('' if n == 9 else '  INCOMPLETE'))
