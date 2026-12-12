# Usage: python3 analyze.py <runs folder>        or        python3 analyze.py --self-test
# The statistics fixed before the final runs (LOG.md D-14, C-20; plain words in EXPERIMENT.md section 2). Standard library only.
# Reads every run <runs folder>/<setting>/n<phones>_s<seed>/out/ and writes into <runs folder>/analysis/:
#   summary.csv  every measure, per setting and phone count: mean over the seeds, standard deviation, 95% confidence interval
#   tests.csv    FADING_BANDIT against each rival, per phone count, for failed % and service time: paired exact Wilcoxon
#                signed-rank test over the seeds, Holm correction, median difference, on how many seeds ours was better
#   report.txt   the same in readable tables
# Result file layout (SimLogger.java:853-926): line 2 = all tasks, 3 = edge, 4 = cloud, 5 = phone, 6 = network.
import csv, glob, math, os, re, statistics, sys
from collections import defaultdict

OURS = 'FADING_BANDIT'
RIVALS = ['RANDOM', 'MOBILE_UTIL_HEURISTIC', 'EDGE_UTIL_HEURISTIC', 'NETWORK_BASED', 'UTILIZATION_BASED', 'PLAIN_BANDIT']
ABLATION = ['FADING_BANDIT_NO_FADE', 'FADING_BANDIT_NO_FAIL', 'FADING_BANDIT_NO_WIPE']
MAIN = ['failed %', 'service time (s)']          # lower is better for both
T975 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262}   # t(0.975, seeds - 1)

def measures(d):
    """All measures of one run, from its 4 *_GENERIC.log files (ALL_APPS and the 3 apps)."""
    m = {}
    for f in sorted(glob.glob(os.path.join(d, 'out', '*_GENERIC.log'))):
        app = re.search(r'DEVICES_(.+)_GENERIC\.log$', f).group(1)
        L = [[float(x) for x in l.strip().split(';')] for l in list(open(f))[1:]]   # line 1 is a header
        a, net = L[0], L[4]
        done, failed = a[0], a[1]
        tag = '' if app == 'ALL_APPS' else app + ': '
        m[tag + 'failed %'] = 100 * failed / (done + failed)          # unfinished tasks are left out (D-14)
        m[tag + 'service time (s)'] = a[4]                            # average over successful tasks
        if app != 'ALL_APPS':
            continue
        m['processing time (s)'], m['network delay (s)'] = a[5], a[6]
        for name, i in (('phone', 3), ('edge', 1), ('cloud', 2)):   # done + failed only: unfinished tasks still uploading
            m[f'sent to {name} %'] = 100 * sum(L[i][:2]) / sum(a[:2])   # have no door yet and are filed as "phone" (V-14, C-22)
        reasons = [('no VM room', a[9]), ('moved away', a[10]), ('out of WLAN range', a[13]),
                   ('WLAN bandwidth', net[4]), ('MAN bandwidth', net[5]), ('WAN bandwidth', net[6]), ('GSM bandwidth', net[7])]
        for name, x in reasons:
            m[f'failed: {name} %'] = 100 * x / (done + failed)
        for name, x in zip(('WLAN', 'MAN', 'WAN', 'GSM'), net[:4]):
            m[f'{name} delay (s)'] = x
        for name, i in (('phone', 3), ('edge', 1), ('cloud', 2)):   # "no VM room" split by door: field 9 of each door line
            m[f'failed: no VM room on {name} %'] = 100 * L[i][8] / (done + failed)   # (SimLogger.java:1164-1172; C-29)
    return m

def ci(xs):
    """Mean and the half-width of its 95% confidence interval: t x sd / sqrt(seeds)."""
    mean = statistics.mean(xs)
    if len(xs) < 2:
        return mean, float('nan'), float('nan')
    sd = statistics.stdev(xs)
    return mean, sd, T975[len(xs) - 1] * sd / math.sqrt(len(xs))

def wilcoxon(xs, ys):
    """Exact two-sided Wilcoxon signed-rank test on the pairs (x - y). Zero differences are dropped, equal sizes share
    their average rank. Counts every one of the 2^m sign patterns. Returns (W+, p)."""
    d = [x - y for x, y in zip(xs, ys) if x != y]
    m = len(d)
    if m == 0:
        return 0.0, 1.0
    sizes = sorted(round(abs(x), 12) for x in d)
    rank = {v: (sizes.index(v) + 1 + m - sizes[::-1].index(v)) / 2 for v in sizes}   # first and last position, averaged
    r2 = [int(2 * rank[round(abs(x), 12)]) for x in d]                # doubled ranks are whole numbers
    w2 = sum(r for r, x in zip(r2, d) if x > 0)
    sums = defaultdict(int); sums[0] = 1                             # number of sign patterns giving each doubled W+
    for r in r2:
        for s, c in list(sums.items()):                             # snapshot: each pattern without, then with this rank
            sums[s + r] += c
    low = sum(c for s, c in sums.items() if s <= w2) / 2 ** m
    high = sum(c for s, c in sums.items() if s >= w2) / 2 ** m
    return w2 / 2, min(1.0, 2 * min(low, high))

def holm(ps):
    """Holm correction: the i-th smallest p is multiplied by (count - i), and the results never decrease."""
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    out, top = [0.0] * len(ps), 0.0
    for k, i in enumerate(order):
        top = max(top, min(1.0, (len(ps) - k) * ps[i]))
        out[i] = top
    return out

def self_test():
    x = [1.83, 0.50, 1.62, 2.48, 1.68, 1.88, 1.55, 3.06, 1.30]       # R's wilcox.test example (paired): V = 40, p = 0.03906
    y = [0.878, 0.647, 0.598, 2.05, 1.06, 1.29, 1.06, 3.14, 1.29]
    assert wilcoxon(x, y) == (40.0, 0.0390625), wilcoxon(x, y)
    assert wilcoxon(range(1, 11), [0] * 10) == (55.0, 2 / 1024)        # all 10 on one side: the smallest possible p
    assert wilcoxon([1, 2, 3], [1, 2, 3]) == (0.0, 1.0)               # no differences at all
    assert wilcoxon([2, 1, 5, 3], [0, 3, 1, 1]) == (8.0, 0.5)         # tie: |2| appears 3 times, average rank 2; 4 of 16 patterns >= 8 (hand count)
    mean, sd, half = ci(list(range(1, 11)))
    assert mean == 5.5 and abs(half - 2.262 * 3.0276504 / math.sqrt(10)) < 1e-6
    assert [round(p, 10) for p in holm([0.01, 0.04, 0.03])] == [0.03, 0.06, 0.06]
    print('analyze.py self-test passed')

def short(s):
    return s.replace('_HEURISTIC', '').replace('FADING_BANDIT_', '').replace('_BANDIT', '')

def main(folder):
    data = defaultdict(dict)                                          # (setting, phones) -> seed -> measures
    for d in sorted(glob.glob(os.path.join(folder, '*', 'n*_s*'))):
        setting, run = d.split(os.sep)[-2:]
        m = re.fullmatch(r'n(\d+)_s(\d+)', run)
        if m and glob.glob(os.path.join(d, 'out', '*_ALL_APPS_GENERIC.log')):
            data[(setting, int(m.group(1)))][int(m.group(2))] = measures(d)
    known = [OURS] + RIVALS + ABLATION
    settings = sorted({s for s, _ in data}, key=lambda s: (known.index(s) if s in known else len(known), s))
    phones = sorted({n for _, n in data})
    names = list(next(iter(next(iter(data.values())).values())))
    out = os.path.join(folder, 'analysis'); os.makedirs(out, exist_ok=True)

    table = {}
    with open(os.path.join(out, 'summary.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['setting', 'phones', 'measure', 'seeds', 'mean', 'sd', 'ci95_half', 'ci95_low', 'ci95_high'])
        for name in names:
            for s in settings:
                for n in phones:
                    runs = data.get((s, n), {})
                    if runs:
                        mean, sd, half = ci([r[name] for r in runs.values()])
                        table[(name, s, n)] = (mean, half)
                        w.writerow([s, n, name, len(runs), f'{mean:.6g}', f'{sd:.6g}', f'{half:.6g}', f'{mean - half:.6g}', f'{mean + half:.6g}'])

    tests = []
    for group, rivals in (('main', RIVALS), ('ablation', ABLATION)):
        for name in MAIN:
            for n in phones:
                rows = []
                for r in rivals:
                    seeds = sorted(set(data.get((OURS, n), {})) & set(data.get((r, n), {})))
                    if seeds:
                        xs, ys = [data[(OURS, n)][s][name] for s in seeds], [data[(r, n)][s][name] for s in seeds]
                        wp, p = wilcoxon(xs, ys)
                        rows.append([group, name, n, r, len(seeds), statistics.median(x - y for x, y in zip(xs, ys)),
                                     sum(x < y for x, y in zip(xs, ys)), wp, p])
                for row, ph in zip(rows, holm([row[-1] for row in rows])):   # corrected over the rivals at this phone count and measure
                    tests.append(row + [ph, ph < 0.05])
    with open(os.path.join(out, 'tests.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['group', 'measure', 'phones', 'rival', 'seeds', 'median_ours_minus_rival', 'seeds_ours_better', 'W_plus', 'p', 'p_holm', 'significant_5pct'])
        for t in tests:
            w.writerow(t[:5] + [f'{t[5]:.6g}', t[6], t[7], f'{t[8]:.6g}', f'{t[9]:.6g}', t[10]])

    with open(os.path.join(out, 'report.txt'), 'w') as f:
        seeds = sorted({s for runs in data.values() for s in runs})
        f.write(f'Analysis of {folder}: {sum(len(r) for r in data.values())} runs, {len(settings)} settings, '
                f'phones {phones}, {len(seeds)} seeds {seeds}\n')
        f.write('Each cell: mean over the seeds +/- half-width of the 95% confidence interval (EXPERIMENT.md section 2).\n')
        for name in MAIN + [x for x in names if x not in MAIN]:
            f.write(f'\n== {name}\n' + f'{"phones":>7}' + ''.join(f'{short(s):>20}' for s in settings) + '\n')
            for n in phones:
                cells = [table.get((name, s, n)) for s in settings]
                f.write(f'{n:7d}' + ''.join(f'{f"{c[0]:.4g} +/- {c[1]:.2g}" if c else "-":>20}' for c in cells) + '\n')
        for group in ('main', 'ablation'):
            for name in MAIN:
                rows = [t for t in tests if t[0] == group and t[1] == name]
                if not rows:
                    continue
                f.write(f'\n== Test ({group}): {OURS} vs each rival, {name}. Cell: median (ours - rival), seeds ours better, '
                        f'Holm p; * = significant at 5%\n' + f'{"phones":>7}')
                rivals = [r for r in (RIVALS if group == 'main' else ABLATION) if any(t[3] == r for t in rows)]
                f.write(''.join(f'{short(r):>24}' for r in rivals) + '\n')
                for n in phones:
                    cells = {t[3]: t for t in rows if t[2] == n}
                    f.write(f'{n:7d}' + ''.join(f'{f"{c[5]:+.3g} {c[6]}/{c[4]} {c[9]:.3f}{"*" if c[10] else " "}" if c else "-":>24}'
                                                for r in rivals for c in [cells.get(r)]) + '\n')
    print(f'wrote {out}/summary.csv, tests.csv ({len(tests)} tests), report.txt')

if __name__ == '__main__':
    self_test() if sys.argv[1:] == ['--self-test'] else main(sys.argv[1])
