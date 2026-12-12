# Usage: python3 energy.py <runs folder>        or        python3 energy.py --self-test
# A post-hoc ESTIMATE of the phone's energy per successful task (LOG.md C-37, model revised in C-38). Not simulated:
# EdgeCloudSim has no phone energy model, and the final runs logged no energy. Standard library only; it reads the
# existing result files. Sources and values: CMPE583/reports/Offloading için telefon güç değerleri.md.
#
# Main model ("phone2020s", C-38): every state's power is the phone's awake base power plus what the part in use adds.
#   E(task) = P_base x (task's service time)                      the phone stays awake until the result is back
#           + P_cpu  x (app's mean length / 4000 MIPS)            only if the task runs on the phone
#           + P_tx x t_up + P_rx x t_down + 2 x E_tail            only if it goes to the edge or the cloud
#   P_base 0.15 W: screen off, WiFi associated, CPU awake (wakelock); Pixel power profiles and 2010-2015 measurements.
#   P_cpu  1.5 W: one busy big core above idle (Halpern, Zhu & Reddi, HPCA 2016, 2013-2015 phones).
#   P_tx 1.5 W, P_rx 1.0 W above base: Galaxy S10, Wi-Fi 6, 80 MHz (Liu & Choi 2023; 1,455-1,536 mW TX, 1,029 mW RX
#   with 2 users); range from 802.11n/ac phones (Saha et al. INFOCOM 2015).
#   E_tail 0.08 J per transfer: about 0.2 s at about 0.4 W after each transfer (Huang et al. 2012; Ding et al. 2013).
#   Each value is also tried at the low and high end of its measured range (VARIANTS); "screen on" uses P_base 0.75 W.
# Old model ("kl2010", C-37), kept for comparison: Kumar & Lu, IEEE Computer 43(4):51-56, 2010, p. 52, a 2010 PDA:
#   phone task P_c 0.9 W x CPU time; offloaded task P_tr 1.3 W x transfer time + P_i 0.3 W x remote processing time.
#
# Read per app and door from <run>/out/*_<APP>_GENERIC.log (SimLogger: line 2 all, 3 edge, 4 cloud, 5 phone; field 1
# finished, 2 lost, 5 service time, 6 processing time). Transfer time of an edge/cloud task = service - processing
# (logged network delay with queueing), split into upload and download in proportion to the app's mean upload and
# download sizes (config/applications.xml), since both directions use the same delay rule.
# Simplifications, stated with the result: lost tasks are charged nothing (lower bound) or as much as a success of
# the same app and door (upper bound); MAN time of remote-edge tasks counts as transfer time; overlapping tasks of one
# phone each pay base power for their own wait (for every policy alike); screen and app work are left out.
import csv, glob, math, os, re, statistics, sys
from collections import defaultdict

PHONE_MIPS = 4000
NEW = {'P_base': 0.15, 'P_cpu': 1.5, 'P_tx': 1.5, 'P_rx': 1.0, 'E_tail': 0.08}
OLD = {'P_c': 0.9, 'P_i': 0.3, 'P_tr': 1.3}
VARIANTS = [('phone2020s', 'new', {})] + [
    (f'phone2020s {k}={v}', 'new', {k: v}) for k, v in
    (('P_base', 0.05), ('P_base', 0.3), ('P_cpu', 0.9), ('P_cpu', 3.5), ('P_tx', 1.0), ('P_tx', 1.6),
     ('P_rx', 0.6), ('P_rx', 1.3), ('E_tail', 0.03), ('E_tail', 0.17))] + [
    ('phone2020s screen on (P_base=0.75)', 'new', {'P_base': 0.75}),
    ('kl2010', 'old', {})]


def app_config(config_dir):
    """Per app: mean task length (MI), mean upload and download (KB), from applications.xml."""
    x = open(os.path.join(config_dir, 'applications.xml')).read()
    out = {}
    for name, body in re.findall(r'<application name="([A-Z_]+)">(.*?)</application>', x, re.S):
        g = lambda tag: float(re.search(rf'<{tag}>([\d.]+)</{tag}>', body).group(1))
        out[name] = {'len': g('task_length'), 'up': g('data_upload'), 'down': g('data_download')}
    return out


def task_energy(model, p, app, door, service, processing):
    """Joules for one successful task of this app (dict from app_config) on this door."""
    net = service - processing
    if model == 'old':
        if door == 'phone':
            return p['P_c'] * app['len'] / PHONE_MIPS
        return p['P_tr'] * net + p['P_i'] * processing
    e = p['P_base'] * service
    if door == 'phone':
        return e + p['P_cpu'] * app['len'] / PHONE_MIPS
    up = net * app['up'] / (app['up'] + app['down'])
    return e + p['P_tx'] * up + p['P_rx'] * (net - up) + 2 * p['E_tail']


def energy(per_app, apps, model, p, charge_lost=False):
    """Joules per successful task. per_app: app -> {'edge'|'cloud'|'phone': (finished, lost, service s, processing s)}.
    charge_lost=False: lost tasks cost nothing (lower bound). True: each costs as much as a success of its app and
    door (upper bound)."""
    joules = tasks = 0.0
    for name, doors in per_app.items():
        for door, (n, lost, service, processing) in doors.items():
            if n == 0:
                continue
            joules += (n + (lost if charge_lost else 0)) * task_energy(model, p, apps[name], door, service, processing)
            tasks += n
    return joules / tasks


def read_run(d):
    per_app = {}
    for f in glob.glob(os.path.join(d, 'out', '*_GENERIC.log')):
        app = re.search(r'DEVICES_(.+)_GENERIC\.log$', f).group(1)
        if app == 'ALL_APPS':
            continue
        L = [[float(v) for v in l.strip().split(';')] for l in list(open(f))[1:]]
        per_app[app] = {door: (L[i][0], L[i][1], L[i][4], L[i][5]) for door, i in (('edge', 1), ('cloud', 2), ('phone', 3))}
    return per_app


def self_test():
    apps = {'A': {'len': 20000.0, 'up': 3000.0, 'down': 1000.0}, 'B': {'len': 8000.0, 'up': 500.0, 'down': 500.0}}
    per_app = {'A': {'phone': (2, 1, 9.0, 9.0), 'edge': (1, 0, 3.0, 2.0), 'cloud': (0, 0, 0.0, 0.0)},
               'B': {'phone': (0, 0, 0.0, 0.0), 'edge': (0, 0, 0.0, 0.0), 'cloud': (1, 2, 1.5, 0.5)}}
    # old model: phone 2 x 0.9 x 5 = 9; edge 1.3 x 1 + 0.3 x 2 = 1.9; cloud 1.3 x 1 + 0.3 x 0.5 = 1.45
    assert abs(energy(per_app, apps, 'old', OLD) - (9 + 1.9 + 1.45) / 4) < 1e-12
    assert abs(energy(per_app, apps, 'old', OLD, True) - (9 + 1.9 + 1.45 + 4.5 + 2.9) / 4) < 1e-12
    # new model: phone 0.15 x 9 + 1.5 x 5 = 8.85 (x2); edge 0.15 x 3 + 1.5 x 0.75 + 1.0 x 0.25 + 0.16 = 1.985;
    # cloud 0.15 x 1.5 + 1.5 x 0.5 + 1.0 x 0.5 + 0.16 = 1.635
    assert abs(energy(per_app, apps, 'new', NEW) - (2 * 8.85 + 1.985 + 1.635) / 4) < 1e-12
    print('energy.py self-test passed')


def main(runs):
    apps = app_config(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'config'))
    vals = defaultdict(list)
    for d in sorted(glob.glob(os.path.join(runs, '*', 'n*_s*'))):
        setting = os.path.basename(os.path.dirname(d))
        phones = int(re.match(r'n(\d+)_s', os.path.basename(d)).group(1))
        per_app = read_run(d)
        for name, model, change in VARIANTS:
            p = {**(NEW if model == 'new' else OLD), **change}
            vals[(name, setting, phones)].append(energy(per_app, apps, model, p))
        vals[('phone2020s, lost charged', setting, phones)].append(energy(per_app, apps, 'new', NEW, True))
    out = os.path.join(runs, 'analysis', 'energy')
    os.makedirs(out, exist_ok=True)
    rows = []
    for (name, setting, phones), v in sorted(vals.items()):
        assert len(v) == 10, (name, setting, phones, len(v))
        m, sd = statistics.mean(v), statistics.stdev(v)
        rows.append([name, setting, phones, len(v), f'{m:.6g}', f'{sd:.6g}', f'{2.262 * sd / math.sqrt(len(v)):.6g}'])
    with open(os.path.join(out, 'energy.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['variant', 'setting', 'phones', 'seeds', 'mean_J_per_successful_task', 'sd', 'ci95_half'])
        w.writerows(rows)
    mean = {(r[0], r[1], r[2]): float(r[4]) for r in rows}
    settings = sorted({r[1] for r in rows})
    phones = sorted({r[2] for r in rows})
    with open(os.path.join(out, 'energy_report.txt'), 'w') as f:
        f.write('Estimated phone energy per successful task (J), mean over 10 seeds. Model and caveats: scripts/energy.py.\n')
        for title, name in (('Main model, phone2020s:', 'phone2020s'),
                            ('Upper bound, each lost task charged like a success of its app and door:', 'phone2020s, lost charged'),
                            ('Old model, Kumar & Lu 2010 (C-37):', 'kl2010')):
            f.write(f'\n{title}\nphones ' + ' '.join(f'{s[:14]:>15}' for s in settings) + '\n')
            for n in phones:
                f.write(f'{n:6} ' + ' '.join(f'{mean[(name, s, n)]:15.3f}' for s in settings) + '\n')
        f.write('\nRatio to FADING_BANDIT, smallest and largest over the 10 phone counts, per variant:\n')
        for s in settings:
            f.write(f'  {s}\n')
            for name, _, _ in VARIANTS:
                r = [mean[(name, s, n)] / mean[(name, 'FADING_BANDIT', n)] for n in phones]
                f.write(f'    {name:36} {min(r):6.2f} - {max(r):6.2f}\n')
    print(open(os.path.join(out, 'energy_report.txt')).read())


if __name__ == '__main__':
    if sys.argv[1:] == ['--self-test']:
        self_test()
    else:
        main(sys.argv[1])
