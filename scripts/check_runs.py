# Usage: python3 check_runs.py <runs folder> [--final]
# Checks every run folder <runs folder>/<setting>/n<phones>_s<seed>/ (LOG.md D-14, C-20; pass rules in EXPERIMENT.md section 7).
# Prints PASS / FAIL (or FLAG, which does not fail) for each check and exits with 1 if any check fails.
# --final also requires the full final set: 10 policies x 10 phone counts x 10 final seeds, each with a meta.txt.
# Result file layout (SimLogger.java:853-926): line 2 = all tasks, 3 = edge, 4 = cloud, 5 = phone, 6 = network.
import glob, math, os, re, sys
import xml.etree.ElementTree as ET
from collections import defaultdict

T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))           # term_project
folder, final = sys.argv[1], '--final' in sys.argv[2:]
LEARNERS = {'PLAIN_BANDIT', 'FADING_BANDIT', 'FADING_BANDIT_NO_FADE', 'FADING_BANDIT_NO_FAIL', 'FADING_BANDIT_NO_WIPE'}
FROZEN = {'h': 60.0, 'F': 4.0, 'BETA': 0.1}                                # D-13
FINAL_SEEDS = [245858420, 617280462, 1497152357, 304403160, 1215800529, 1375532850, 1299745596, 630657802, 418159930, 1656111506]
FINAL_POLICIES = ['RANDOM', 'MOBILE_UTIL_HEURISTIC', 'EDGE_UTIL_HEURISTIC', 'NETWORK_BASED', 'UTILIZATION_BASED',
                  'PLAIN_BANDIT', 'FADING_BANDIT', 'FADING_BANDIT_NO_FADE', 'FADING_BANDIT_NO_FAIL', 'FADING_BANDIT_NO_WIPE']

results = {}   # check name -> list of problems (empty = PASS)
def check(name, problem=None):
    results.setdefault(name, [])
    if problem:
        results[name].append(problem)

# ---- The scenario as documented (CONFIG.md, EXPERIMENT.md section 5): the base config must hold exactly these values
props = dict(l.strip().split('=', 1) for l in open(os.path.join(T, 'config', 'default_config.properties')) if '=' in l and not l.startswith('#'))
expected_props = {'simulation_time': '30', 'warm_up_period': '5', 'min_number_of_mobile_devices': '100',
                  'max_number_of_mobile_devices': '1000', 'mobile_device_counter_size': '100',
                  'number_of_host_on_cloud_datacenter': '1', 'number_of_vm_on_cloud_host': '4', 'core_for_cloud_vm': '4',
                  'mips_for_cloud_vm': '100000', 'core_for_mobile_vm': '1', 'mips_for_mobile_vm': '4000', 'ram_for_mobile_vm': '2000',
                  'lan_internal_delay': '0.005', 'simulation_scenarios': 'DEFAULT_SCENARIO',
                  'attractiveness_L1_mean_waiting_time': '600', 'attractiveness_L2_mean_waiting_time': '400',
                  'attractiveness_L3_mean_waiting_time': '200'}
for k, v in expected_props.items():
    if props.get(k) != v:
        check('config: base values as documented', f'{k} = {props.get(k)}, documented {v}')
apps = {a.get('name'): {c.tag: float(c.text) for c in a} for a in ET.parse(os.path.join(T, 'config', 'applications.xml')).getroot()}
expected_apps = {'AUGMENTED_REALITY': (30, 2, 40, 20, 3000, 1000, 20000, 20, 5, 1),
                 'HEALTH_APP': (30, 3, 60, 30, 900, 500, 8000, 8, 2, 0.4),
                 'INFOTAINMENT_APP': (40, 5, 30, 30, 2000, 4000, 16000, 16, 4, 1)}
keys = ('usage_percentage', 'poisson_interarrival', 'active_period', 'idle_period', 'data_upload', 'data_download',
        'task_length', 'vm_utilization_on_mobile', 'vm_utilization_on_edge', 'vm_utilization_on_cloud')
for name, values in expected_apps.items():
    for k, v in zip(keys, values):
        if apps.get(name, {}).get(k) != v:
            check('config: base values as documented', f'{name}.{k} = {apps.get(name, {}).get(k)}, documented {v}')
dcs = ET.parse(os.path.join(T, 'config', 'edge_devices.xml')).getroot()
edge = [(len(dc.find('hosts')), [(vm.find('core').text, vm.find('mips').text) for h in dc.find('hosts') for vm in h.find('VMs')],
         dc.find('location').find('attractiveness').text) for dc in dcs]
if len(edge) != 14 or any(h != 1 or vms != [('2', '10000')] * 8 for h, vms, _ in edge):
    check('config: base values as documented', 'edge is not 14 places x 1 host x 8 VMs x 2 cores x 10000 MIPS')
if sorted(a for _, _, a in edge) != ['0'] * 2 + ['1'] * 4 + ['2'] * 8:
    check('config: base values as documented', 'places are not 2 busy + 4 medium + 8 quiet')
check('config: base values as documented')

# Counted tasks made by one phone of each app: 1500 s x active/(active+idle) / mean gap  (CONFIG.md section 6, LOG.md C-6, F-14)
window = (float(props['simulation_time']) - float(props['warm_up_period'])) * 60
per_phone = {k: window * a['active_period'] / (a['active_period'] + a['idle_period']) / a['poisson_interarrival'] for k, a in apps.items()}
rate = sum(a['usage_percentage'] / 100 * per_phone[k] for k, a in apps.items()) / window    # 0.2067 tasks/s per phone
# Allowed gap for the per-app check (F-14): tasks arrive at random (Poisson), so a phone of app k counts per_phone[k] tasks
# give or take sqrt(per_phone[k]). Limit = 3 standard deviations of that noise, plus 0.5% for the start-time effect
# (Health's 90 s on/off cycle does not divide the 1500 s window, which adds +0.13% on average).
noise = sum(a['usage_percentage'] / 100 / per_phone[k] for k, a in apps.items())
def tolerance(n):
    return 3 * math.sqrt(noise / n) + 0.005

def read_lines(path):
    return [l.strip().split(';') for l in open(path)][1:]

def base_config_lines(name):
    return open(os.path.join(T, 'config', name)).read().splitlines()

runs = []   # (setting, policy, phones, seed, run folder, all-tasks line)
for d in sorted(glob.glob(os.path.join(folder, '*', 'n*_s*'))):
    setting, run = d.split(os.sep)[-2:]
    m = re.fullmatch(r'n(\d+)_s(\d+)', run)
    if not m or not os.path.isdir(d):
        continue
    n, s = int(m.group(1)), int(m.group(2))
    sm = re.fullmatch(r'(.*?)((?:_h[\d.]+_F[\d.]+)?(?:_b[\d.]+)?)', setting)
    policy, suffix = sm.group(1), sm.group(2)
    where = f'{setting}/{run}'

    # ---- Integrity
    files = glob.glob(os.path.join(d, 'out', '*.log'))
    if len(files) != 8:
        check('integrity: 8 result files', f'{where}: {len(files)} files')
        continue
    check('integrity: 8 result files')
    if os.path.exists(os.path.join(d, 'meta.txt')):
        meta = dict(l.strip().split('=', 1) for l in open(os.path.join(d, 'meta.txt')) if '=' in l)
        if meta.get('exit') != '0' or meta.get('policy') != policy or meta.get('phones') != str(n) or meta.get('seed') != str(s):
            check('integrity: meta.txt matches the folder, exit 0', f'{where}: {meta}')
        check('integrity: meta.txt matches the folder, exit 0')
        check('environment: one Java and one fingerprint for all runs')
        results.setdefault('_java', set()).add(meta.get('java'))
        results.setdefault('_env', set()).add(meta.get('environment_sha256'))
    elif final:
        check('integrity: meta.txt matches the folder, exit 0', f'{where}: no meta.txt')
    log = open(os.path.join(d, 'run.log')).read()
    if (f'Simulation seed: {s}\n' not in log or f'Policy: {policy} -' not in log or f'#devices: {n}\n' not in log
            or log.count('Scenario started') != 1):
        check('integrity: run.log shows the folder\'s seed, policy and phones', where)
    check('integrity: run.log shows the folder\'s seed, policy and phones')
    if policy in LEARNERS:
        got = {k: float(v) for k, v in re.findall(r'\b(h|F|BETA)=([\d.]+|Infinity)', log)}   # NO_FADE prints h=Infinity
        if suffix:                                   # tuning runs: the values are in the folder name
            want = {{'b': 'BETA'}.get(k, k): float(v) for k, v in re.findall(r'_([hFb])([\d.]+)', suffix)}
        elif policy == 'PLAIN_BANDIT':
            want = {'BETA': FROZEN['BETA']}
        else:                                        # our learner and its 3 versions: the frozen values
            want = dict(FROZEN, h=float('inf')) if policy.endswith('_NO_FADE') else FROZEN
        if any(got.get(k) != v for k, v in want.items()):
            check('integrity: learner values as intended', f'{where}: want {want}, run.log {got}')
        check('integrity: learner values as intended')

    # ---- Config: the run's copy = the base, apart from the phone count and policy lines
    for name in ('default_config.properties', 'applications.xml', 'edge_devices.xml'):
        mine, base = open(os.path.join(d, name)).read().splitlines(), base_config_lines(name)
        if name == 'default_config.properties':
            fill = {'min_number_of_mobile_devices': str(n), 'max_number_of_mobile_devices': str(n), 'orchestrator_policies': policy}
            base = [k + '=' + fill[k] if k in fill else l for l in base for k in [l.split('=', 1)[0]]]
        if mine != base:
            check('config: each run uses the base config', f'{where}/{name}')
    check('config: each run uses the base config')

    # ---- Bookkeeping, from the ALL_APPS file and the 3 app files
    for f in files:
        if not f.endswith('_GENERIC.log'):
            continue
        L = read_lines(f)
        a, e, c, p, net = L[0], L[1], L[2], L[3], L[4]
        if any(int(a[i]) != int(e[i]) + int(c[i]) + int(p[i]) for i in range(3)):
            check('bookkeeping: edge + cloud + phone = all', f'{where}/{os.path.basename(f)}')
        if int(a[1]) != int(a[3]) + int(a[9]) + int(a[10]) + int(a[13]) or int(a[3]) != sum(int(x) for x in net[4:8]):
            check('bookkeeping: failure reasons add up', f'{where}/{os.path.basename(f)}')
        if int(p[0]) > 0 and p[4] != p[5]:
            check('scenario: phone path has no network (service = processing)', f'{where}/{os.path.basename(f)}: {p[4]} vs {p[5]}')
    check('bookkeeping: edge + cloud + phone = all'); check('bookkeeping: failure reasons add up')
    check('scenario: phone path has no network (service = processing)')

    allf = [f for f in files if f.endswith('_ALL_APPS_GENERIC.log')][0]
    L = read_lines(allf)
    total = sum(int(x) for x in L[0][:3])
    runs.append((setting, policy, n, s, where, total, L))

    # ---- Scenario: expected task count, and each fixed rule uses only its own doors
    # Each phone picks its app at random (30/30/40%), so the overall count drifts with the mix (F-14). Each app's count
    # divided by the tasks one phone of that app makes gives the phones using that app; the 3 must add up to the phone count.
    counted = sum(sum(int(x) for x in read_lines(f)[0][:3]) / per_phone[k] for f in files for k in apps if f.endswith(f'_{k}_GENERIC.log'))
    if abs(counted / n - 1) > tolerance(n):
        check('scenario: tasks per app add up to the phone count', f'{where}: {counted:.1f} phones')
    check('scenario: tasks per app add up to the phone count')
    results.setdefault('_dev', []).append((n, total / (n * window * rate) - 1, counted / n - 1))
    sent = [sum(int(x) for x in L[i][:3]) for i in (3, 1, 2)]                # phone, edge, cloud
    if policy in ('MOBILE_UTIL_HEURISTIC', 'EDGE_UTIL_HEURISTIC') and sent[2] != 0:
        check('scenario: door rules hold', f'{where}: {sent[2]} tasks on the cloud')
    if policy in ('NETWORK_BASED', 'UTILIZATION_BASED') and sent[0] != 0:
        check('scenario: door rules hold', f'{where}: {sent[0]} tasks on the phone')
    if policy == 'RANDOM':
        shares = [100 * x / sum(sent) for x in sent]
        if any(abs(x - 100 / 3) > 2 for x in shares):
            check('scenario: door rules hold', f'{where}: shares {[round(x, 1) for x in shares]}')
    check('scenario: door rules hold')

# ---- Same workload: at every (phones, seed), every setting counts exactly the same tasks
groups = defaultdict(set)
for setting, policy, n, s, where, total, L in runs:
    groups[(n, s)].add(total)
for key, totals in sorted(groups.items()):
    if len(totals) != 1:
        check('scenario: same workload for every policy', f'phones {key[0]}, seed {key[1]}: totals {sorted(totals)}')
check('scenario: same workload for every policy')

if '_java' in results:
    java, env = results.pop('_java'), results.pop('_env')
    if len(java) != 1 or len(env) != 1:
        check('environment: one Java and one fingerprint for all runs', f'java {java}, fingerprints {env}')
devs = results.pop('_dev', [])

if final:
    have = {(policy, n, s) for _, policy, n, s, _, _, _ in runs}
    for p in FINAL_POLICIES:
        for n in range(100, 1001, 100):
            for s in FINAL_SEEDS:
                if (p, n, s) not in have:
                    check('integrity: all 1000 final runs present', f'{p} n{n} s{s}')
    check('integrity: all 1000 final runs present')

failed = False
print(f'{len(runs)} runs checked in {folder}')
for name, problems in results.items():
    print(f'{"PASS" if not problems else "FAIL"}  {name}' + (f'  ({len(problems)} problems, first: {problems[:3]})' if problems else ''))
    failed |= bool(problems)
if devs:
    print(f'INFO  task counts vs expected (all tasks: phones x {window:.0f} s x {rate:.4f}/s; per app: phone count)')
    for n in sorted({d[0] for d in devs}):
        a, b = [d[1] for d in devs if d[0] == n], [d[2] for d in devs if d[0] == n]
        print(f'        {n:5d} phones: all tasks {100 * min(a):+.1f}% to {100 * max(a):+.1f}%; '
              f'per app {100 * min(b):+.2f}% to {100 * max(b):+.2f}%, allowed +/-{100 * tolerance(n):.2f}%')
sys.exit(1 if failed else 0)
