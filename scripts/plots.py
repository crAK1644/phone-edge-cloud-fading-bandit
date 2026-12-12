# Usage: .venv/bin/python scripts/plots.py <runs folder>        e.g. .venv/bin/python scripts/plots.py runs/F1_final
# Draws the figures of the final runs from <runs folder>/analysis/summary.csv (written by analyze.py), so every point
# on a figure is a number in that table (LOG.md C-23); figure 7 reads analysis/tests.csv (C-30). Needs matplotlib: the project venv, see requirements-plots.txt.
# Writes into <runs folder>/analysis/plots/, each as .png (screen) and .pdf (paper):
#   1_failed.*        failed % per phone count, the 7 main policies (log scale: the values span 0.2% to 28%)
#   2_service.*       service time per phone count, the 7 main policies
#   3_ablation.*      FADING_BANDIT against its 3 versions, failed % and service time side by side
#   4_doors.*         where the tasks went (phone / edge / cloud) at 100, 600 and 1000 phones
#   5_tradeoff.*      failed % against service time at 600, 800 and 1000 phones, the 7 main policies (C-28)
#   6_fail_reasons.*  why tasks failed, per policy, at 100, 600 and 1000 phones (C-30)
#   7_tests.*         every main test in one grid: ours better / no significant difference / worse (C-30; reads tests.csv)
#   8_per_app.*       failed % per phone count for each app separately, the 7 main policies (C-30)
# Captions for all figures: analysis/plots/CAPTIONS.md (C-31).
# Error bars: 95% confidence interval over the 10 seeds (EXPERIMENT.md section 2).
# Colours: the dataviz reference palette, checked with its validator (colour-blind safe for neighbouring series).
import csv, math, os, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter

MAIN = [('FADING_BANDIT', 'FADING_BANDIT (ours)', '#2a78d6', 'o'), ('PLAIN_BANDIT', 'PLAIN_BANDIT', '#eb6834', 's'),
        ('RANDOM', 'RANDOM', '#1baf7a', '^'), ('MOBILE_UTIL_HEURISTIC', 'MOBILE_UTIL', '#eda100', 'v'),
        ('EDGE_UTIL_HEURISTIC', 'EDGE_UTIL', '#e87ba4', 'D'), ('NETWORK_BASED', 'NETWORK_BASED', '#008300', 'P'),
        ('UTILIZATION_BASED', 'UTILIZATION_BASED', '#6250d6', 'X')]
# Ablation: ours in its own blue, the 3 versions share one red and differ by line style and marker (composite encoding)
ABLATION = [('FADING_BANDIT', 'FADING_BANDIT (ours, full)', '#2a78d6', 'o', '-'),
            ('FADING_BANDIT_NO_FADE', 'no fading', '#e34948', 's', '--'),
            ('FADING_BANDIT_NO_FAIL', 'no failure count', '#e34948', '^', ':'),
            ('FADING_BANDIT_NO_WIPE', 'no wipe', '#e34948', 'D', '-.')]
DOORS = [('phone', '#86b6ef'), ('edge', '#2a78d6'), ('cloud', '#104281')]   # one-hue ramp: near to far from the user
INK, INK2, GRID, SURFACE = '#0b0b0b', '#52514e', '#e4e3df', '#fcfcfb'

plt.rcParams.update({'font.size': 9, 'axes.edgecolor': GRID, 'axes.labelcolor': INK2, 'xtick.color': INK2,
                     'ytick.color': INK2, 'axes.titlecolor': INK, 'axes.titlesize': 10, 'axes.titleweight': 'bold',
                     'figure.facecolor': SURFACE, 'axes.facecolor': SURFACE, 'savefig.facecolor': SURFACE,
                     'legend.frameon': False, 'axes.spines.top': False, 'axes.spines.right': False,
                     'pdf.fonttype': 42, 'ps.fonttype': 42})   # TrueType in PDFs: text stays editable (C-31)

folder = sys.argv[1]
table = {}
for r in csv.DictReader(open(os.path.join(folder, 'analysis', 'summary.csv'))):
    table[(r['setting'], int(r['phones']), r['measure'])] = (float(r['mean']), float(r['ci95_half']))
phones = sorted({n for _, n, _ in table})
out = os.path.join(folder, 'analysis', 'plots'); os.makedirs(out, exist_ok=True)

def line(ax, setting, measure, label, color, marker, style='-'):
    ys, es = zip(*(table[(setting, n, measure)] for n in phones))
    ours = setting == 'FADING_BANDIT'                                # ours thicker and on top (C-31)
    ax.errorbar(phones, ys, yerr=es, label=label, color=color, marker=marker, linestyle=style, linewidth=2.6 if ours else 1.6,
                markersize=6 if ours else 5, markeredgecolor=SURFACE, markeredgewidth=0.8, elinewidth=1, capsize=0,
                zorder=4 if ours else 3)
    return ys[-1]

def axes(ax, ylabel):
    ax.set_xlabel('phones'); ax.set_ylabel(ylabel); ax.set_xticks(phones)
    ax.grid(True, color=GRID, linewidth=0.6, zorder=0); ax.tick_params(length=0)

def log_percent(ax):
    ax.set_yscale('log')
    ax.yaxis.set_major_locator(FixedLocator([0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50]))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}%'))
    ax.yaxis.set_minor_locator(FixedLocator([]))

def save(fig, name):
    for ext in ('png', 'pdf'):
        fig.savefig(os.path.join(out, f'{name}.{ext}'), dpi=200)
    plt.close(fig)

# 1, 2: the main comparison, one measure per figure (never two y-scales on one plot)
for name, measure, title, ylabel in (('1_failed', 'failed %', 'Failed tasks (lower is better)', 'failed tasks (log scale)'),
                                     ('2_service', 'service time (s)', 'Service time of successful tasks (lower is better)', 'seconds')):
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for setting, label, color, marker in MAIN:
        line(ax, setting, measure, label, color, marker)
    axes(ax, ylabel)
    if measure == 'failed %':
        log_percent(ax)
    ax.set_title(title, loc='left')
    ax.legend(loc='upper left', bbox_to_anchor=(1.01, 1), fontsize=8, labelcolor=INK)
    note = ('EDGE_UTIL and UTILIZATION_BASED make the same choices up to 600 phones (both always pick the edge),\n'
            'so their lines lie on top of each other there.')
    if measure == 'service time (s)':                               # C-31: survivorship note
        note += '\nOnly successful tasks are timed: a policy that fails many tasks (RANDOM at 900-1000) can look fast.'
    fig.text(0.01, 0.01, note, fontsize=7, color=INK2)
    fig.tight_layout(rect=(0, 0.09 if measure == 'service time (s)' else 0.06, 1, 1))
    save(fig, name)

# 3: ablation, two small multiples; 4 series, so each line is also labelled at its right end
fig, axs = plt.subplots(1, 2, figsize=(10.5, 4))
for ax, measure, title, ylabel in ((axs[0], 'failed %', 'Failed tasks', 'failed tasks (log scale)'),
                                   (axs[1], 'service time (s)', 'Service time of successful tasks', 'seconds')):
    ends = [(line(ax, s, measure, label, color, marker, style), label) for s, label, color, marker, style in ABLATION]
    axes(ax, ylabel)
    ax.set_xticklabels([str(n) if n % 200 == 0 else '' for n in phones])
    if measure == 'failed %':
        log_percent(ax)
    ax.set_title(title, loc='left'); ax.set_xlim(phones[0] - 50, phones[-1] + 380)
    lo, hi = ax.get_ylim()
    scale = (lambda v: math.log10(v)) if measure == 'failed %' else (lambda v: v)
    unscale = (lambda v: 10 ** v) if measure == 'failed %' else (lambda v: v)
    gap = (scale(hi) - scale(lo)) * 0.045                             # end labels at least 4.5% of the axis apart
    ends.sort()
    placed = []
    for y, _ in ends:                                                # push apart upwards, then centre the group on the lines
        placed.append(max(scale(y), placed[-1] + gap) if placed else scale(y))
    shift = sum(p - scale(y) for p, (y, _) in zip(placed, ends)) / len(ends)
    for v, (y, label) in zip(placed, ends):
        ax.annotate(label, (phones[-1], y), xytext=(phones[-1] + 40, unscale(v - shift)), textcoords='data', fontsize=7.5,
                    color=INK2, va='center')
axs[0].legend(loc='upper left', fontsize=7.5, labelcolor=INK)
fig.suptitle('Which parts of FADING_BANDIT matter (lower is better)', x=0.01, ha='left', fontsize=10, fontweight='bold', color=INK)
fig.tight_layout()
save(fig, '3_ablation')

# 4: door shares, stacked bars (done + failed tasks only, C-22), one panel per phone count
fig, axs = plt.subplots(1, 3, figsize=(10, 3.6), sharey=True)
for ax, n in zip(axs, (100, 600, 1000)):
    left = [0.0] * len(MAIN)
    for door, color in DOORS:
        w = [table[(s, n, f'sent to {door} %')][0] for s, *_ in MAIN]
        ax.barh(range(len(MAIN)), w, left=left, color=color, edgecolor=SURFACE, linewidth=0.8, label=door, zorder=3)   # thin gap: 1% slices stay visible (C-31)
        left = [a + b for a, b in zip(left, w)]
    ax.set_title(f'{n} phones', loc='left'); ax.set_xlim(0, 100); ax.set_xticks([0, 25, 50, 75, 100])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}%'))
    ax.grid(True, axis='x', color=GRID, linewidth=0.6, zorder=0); ax.tick_params(length=0)
axs[0].set_yticks(range(len(MAIN))); axs[0].set_yticklabels([label for _, label, *_ in MAIN]); axs[0].invert_yaxis()
axs[-1].legend(loc='upper left', bbox_to_anchor=(1.02, 1), fontsize=8, labelcolor=INK)
fig.suptitle('Where the tasks went (finished and failed tasks)', x=0.01, ha='left', fontsize=10, fontweight='bold', color=INK)
fig.tight_layout()
save(fig, '4_doors')
# 5: trade-off, failed % against service time, one panel per heavy load (LOG.md C-28). No single winner: lower-left is better
#    on both measures; each point is one policy, its bars the 95% CI on each measure. Same colours and markers as figures 1-2.
fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.9), sharex=True, sharey=True)
for ax, n in zip(axs, (600, 800, 1000)):
    for setting, label, color, marker in MAIN:
        (x, ex), (y, ey) = table[(setting, n, 'failed %')], table[(setting, n, 'service time (s)')]
        ours = setting == 'FADING_BANDIT'
        ax.errorbar(x, y, xerr=ex, yerr=ey, color=color, marker=marker, markersize=9 if ours else 6.5, label=label,
                    markeredgecolor=SURFACE, markeredgewidth=1, elinewidth=1, capsize=0, linestyle='none', zorder=4 if ours else 3)
    ax.set_xscale('log'); ax.xaxis.set_major_locator(FixedLocator([0.2, 0.5, 1, 2, 5, 10, 20]))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}%')); ax.xaxis.set_minor_locator(FixedLocator([]))
    ax.grid(True, color=GRID, linewidth=0.6, zorder=0); ax.tick_params(length=0)
    ax.set_title(f'{n} phones', loc='left'); ax.set_xlabel('failed tasks (log scale)')
axs[0].set_ylabel('service time of successful tasks (s)')
axs[0].annotate('better on both', xy=(0.04, 0.05), xytext=(0.30, 0.25), xycoords='axes fraction', fontsize=7.5, color=INK2,
                arrowprops=dict(arrowstyle='->', color=INK2, linewidth=0.8))
handles = [plt.Line2D([], [], color=c, marker=m, linestyle='none', markersize=9 if s == 'FADING_BANDIT' else 6.5,
                      markeredgecolor=SURFACE) for s, _, c, m in MAIN]                 # legend: markers only, no bar strokes
axs[-1].legend(handles, [label for _, label, *_ in MAIN], loc='upper left', bbox_to_anchor=(1.02, 1), fontsize=8, labelcolor=INK)
fig.suptitle('Failed tasks against service time: no policy is best on both (lower-left is better)', x=0.01, ha='left',
             fontsize=10, fontweight='bold', color=INK)
fig.text(0.01, 0.01, 'Bars: 95% confidence interval over 10 seeds on each measure. At 600 phones EDGE_UTIL and UTILIZATION_BASED '
         'make the same choices, so their points coincide.', fontsize=7, color=INK2)
fig.tight_layout(rect=(0, 0.05, 1, 1))
save(fig, '5_tradeoff')

# 6: failure reasons (C-30). A grid of numbers, not coloured bars: every categorical colour already means a policy in the
#    other figures, so a reason must not wear one. Shading is one neutral gray ramp (darker = more), per panel; the number
#    in each cell carries the value. Reasons that are 0 in every run (no VM room on the cloud, out of WLAN range, MAN and
#    GSM bandwidth) are left out.
REASONS = [('no VM room on phone', 'no VM\nroom:\nphone'), ('no VM room on edge', 'no VM\nroom:\nedge'),
           ('moved away', 'moved\naway'), ('WLAN bandwidth', 'WLAN\nband-\nwidth'), ('WAN bandwidth', 'WAN\nband-\nwidth')]
GRAYS = matplotlib.colors.LinearSegmentedColormap.from_list('grays', ['#f6f5f2', '#a8a69f'])   # light enough for dark text
fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.9), sharey=True)
for ax, n in zip(axs, (100, 600, 1000)):
    cols = [('failed %', 'all\nfailed')] + [(f'failed: {k} %', label) for k, label in REASONS]
    vals = [[table[(s, n, m)][0] for m, _ in cols] for s, *_ in MAIN]
    top = max(v for row in vals for v in row)
    for r, row in enumerate(vals):
        for c, v in enumerate(row):
            ax.add_patch(plt.Rectangle((c - 0.5, r - 0.5), 1, 1, facecolor=GRAYS(v / top), edgecolor=SURFACE, linewidth=2))
            ax.text(c, r, '0' if v == 0 else f'{v:.2g}', ha='center', va='center', fontsize=7.5,
                    color=INK if v else INK2, fontweight='bold' if c == 0 else 'normal')
    ax.axvline(0.5, color=SURFACE, linewidth=5)                       # set the total apart from the reasons
    ax.set_xlim(-0.5, len(cols) - 0.5); ax.set_ylim(len(MAIN) - 0.5, -0.5)
    ax.set_xticks(range(len(cols))); ax.set_xticklabels([label for _, label in cols], fontsize=7)
    ax.xaxis.tick_top(); ax.tick_params(length=0)
    ax.set_title(f'{n} phones', loc='left', pad=34)
    for side in ('left', 'bottom'):
        ax.spines[side].set_visible(False)
axs[0].set_yticks(range(len(MAIN))); axs[0].set_yticklabels([label for _, label, *_ in MAIN])
fig.suptitle('Why tasks failed: % of finished + failed tasks (darker = more, per panel)', x=0.01, ha='left',
             fontsize=10, fontweight='bold', color=INK)
fig.tight_layout()
save(fig, '6_fail_reasons')

# 7: every main test in one grid (C-30), from tests.csv: ours better / no significant difference / ours worse (Holm p < 0.05)
tests = {(r['measure'], r['rival'], int(r['phones'])): r for r in csv.DictReader(open(os.path.join(folder, 'analysis', 'tests.csv')))
         if r['group'] == 'main'}
RIVALS = [(s, label) for s, label, *_ in MAIN if s != 'FADING_BANDIT']
STATES = {'better': ('#2a78d6', '+', 'white'), 'none': ('#f0efec', '=', INK2), 'worse': ('#e34948', '−', 'white')}
fig, axs = plt.subplots(1, 2, figsize=(10.5, 3.3))
for ax, measure, title in ((axs[0], 'failed %', 'Failed tasks'), (axs[1], 'service time (s)', 'Service time of successful tasks')):
    for row, (rival, _) in enumerate(RIVALS):
        for col, n in enumerate(phones):
            t = tests[(measure, rival, n)]
            state = 'none' if t['significant_5pct'] != 'True' else ('better' if float(t['median_ours_minus_rival']) < 0 else 'worse')
            fill, mark, ink = STATES[state]
            ax.add_patch(plt.Rectangle((col - 0.5, row - 0.5), 1, 1, facecolor=fill, edgecolor=SURFACE, linewidth=2))
            ax.text(col, row, mark, ha='center', va='center', fontsize=10, fontweight='bold', color=ink)
    ax.set_xlim(-0.5, len(phones) - 0.5); ax.set_ylim(len(RIVALS) - 0.5, -0.5)
    ax.set_xticks(range(len(phones))); ax.set_xticklabels(phones); ax.set_xlabel('phones')
    ax.set_yticks(range(len(RIVALS))); ax.set_yticklabels([label for _, label in RIVALS] if ax is axs[0] else [])
    ax.set_title(title, loc='left'); ax.tick_params(length=0)
    for side in ('left', 'bottom'):
        ax.spines[side].set_visible(False)
handles = [plt.Rectangle((0, 0), 1, 1, facecolor=STATES[k][0], edgecolor=GRID) for k in ('better', 'none', 'worse')]
axs[-1].legend(handles, ['+  ours better', '=  no significant difference', '−  ours worse'], loc='upper left',
               bbox_to_anchor=(1.02, 1), fontsize=8, labelcolor=INK)
fig.suptitle('FADING_BANDIT against each rival: paired Wilcoxon test over 10 seeds, Holm-corrected, 5% level', x=0.01, ha='left',
             fontsize=10, fontweight='bold', color=INK)
fig.tight_layout()
save(fig, '7_tests')

# 8: failed % per app (C-30), small multiples with one shared scale (0.1-50%), same lines as figure 1
APPS = [('AUGMENTED_REALITY', 'Augmented reality'), ('HEALTH_APP', 'Health'), ('INFOTAINMENT_APP', 'Infotainment')]
fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.9), sharey=True)
for ax, (app, title) in zip(axs, APPS):
    for setting, label, color, marker in MAIN:
        line(ax, setting, f'{app}: failed %', label, color, marker)
    axes(ax, 'failed tasks (log scale)' if ax is axs[0] else '')
    ax.set_xticklabels([str(n) if n % 200 == 0 else '' for n in phones])
    log_percent(ax); ax.set_title(title, loc='left'); ax.set_ylim(0.1, 50)   # the 6 policies above 0.1% get the height
    low = [table[('MOBILE_UTIL_HEURISTIC', n, f'{app}: failed %')][0] for n in phones]
    if max(low) < 0.1:                                                # MOBILE_UTIL below the scale: say so in the panel
        ax.text(0.03, 0.04, f'MOBILE_UTIL below the scale: {min(low):.2g}-{max(low):.2g}%', transform=ax.transAxes,
                fontsize=7, color=INK2)
axs[-1].legend(loc='upper left', bbox_to_anchor=(1.02, 1), fontsize=8, labelcolor=INK)
fig.suptitle('Failed tasks per app (lower is better; log scale)', x=0.01, ha='left', fontsize=10, fontweight='bold', color=INK)
fig.text(0.01, 0.01, 'The scale starts at 0.1%: MOBILE_UTIL fails fewer Health and Infotainment tasks than that (values in the panels). '
         'EDGE_UTIL and UTILIZATION_BASED make the same\nchoices up to 600 phones, so their lines lie on top of each other there.',
         fontsize=7, color=INK2)
fig.tight_layout(rect=(0, 0.07, 1, 1))
save(fig, '8_per_app')
print(f'wrote 8 figures (png + pdf) into {out}')
