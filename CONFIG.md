# Our scenario's settings, explained

**What this covers:** every number in `config/`, which is tutorial2's three files with two logged changes (see LOG.md: C-1 and C-2). *[Corrected in C-36, 2026-12-04: C-1 is the copy itself, not a change. There are three logged changes, all in `default_config.properties`: C-2 (run length), C-13 (phone range) and C-19 (policy list). `applications.xml` and `edge_devices.xml` are unchanged. Also, not every number is explained here: the edge host values (cores, MIPS, RAM, storage), the edge VM RAM, the VM storage sizes and each place's position and access-point number (`x_pos`, `y_pos`, `wlan_id` in `edge_devices.xml`) are left out.]* For each number, this file says:
- what it means in plain words;
- where it comes from;
- whether the code actually uses it.

**Our code base:** tutorial3's code plus a phone path (D-3). *[Corrected in C-36, 2026-12-04: more exactly, tutorial3's code plus tutorial2's phone path (D-3), with the download-counting fix (C-6) and the other logged code changes (listed with all changes in IMPLEMENTATION.md §8).]* "Used by" therefore means the code paths that this base runs.

**Derived numbers** (marked *derived*) are worked out by hand from the inputs. The formula is shown so anyone can redo it. They are best-case means: one task alone, mean sizes, an empty network. They exist to explain results later, not to replace them.

---

## 1. Run settings (`default_config.properties`)

| Setting | Value | Plain meaning | Used by | Source |
|---|---|---|---|---|
| `simulation_time` | 30 min | How long each simulated day lasts | everything | C-2: the assignment requires at least 20; the Case Study 3 slides use 30 |
| `warm_up_period` | 5 min | The first 5 min are not counted: the system is still "waking up" | logger | C-2 |
| `min/max_number_of_mobile_devices`, `mobile_device_counter_size` | 100 → 1000, step 100 | We test 10 crowd sizes | main loop | was tutorial2's 200 → 2000, step 200; changed by LOG.md D-11, C-13 *[Added in C-36, 2026-12-04: the final runs (`scripts/final.sh`) and the tuning runs (`scripts/tune.sh`, `scripts/tune_plain_beta.sh`) write min = max = one phone count into each run folder's own copy. So those runs do not use this range; `final.sh` loops over the same 10 phone counts itself.]* |
| `vm_load_check_interval` | 0.1 s | How often the server load is written to the log | logging only | tutorial2 |
| `location_check_interval` | 0.1 s | How often positions are written to the log | logging only | tutorial2 |
| `ap_delay_check_interval` | 0 | Access-point delay log, switched off | logging only | tutorial2 |
| `file_log_enabled` / `deep_file_log_enabled` | true / false | Summary logs on, per-task logs off | logger | tutorial2. Our verification runs will need the per-task logs on; that will be a logged change *[Corrected in C-36, 2026-12-04: this change never happened. No run config under `runs/` switches the per-task logs on (`deep_file_log_enabled` is never true). Verification used scratch copies of the code with extra print lines, and the summary result files (LOG.md V-6, V-14).]* |
| `lan_internal_delay` | 0.005 s | Fixed extra delay on the city link between edge servers (the MAN) | MAN queue: `tutorial3/SampleNetworkModel.java:415,431` | tutorial2 = tutorial3 |
| `wan_propagation_delay` | 0.1 s | Meant as an extra delay on the internet link | **ignored**: tutorial3's network model never reads it (F-5) | tutorial2 |
| `wlan_bandwidth`, `wan_bandwidth`, `gsm_bandwidth` | 0 | 0 means "use the measured tables instead" (section 4) | **ignored** for delays; only copied into CloudSim fields *[Corrected in C-36, 2026-12-04: no code gives the value 0 a meaning. Our network model always uses the measured tables (section 4), whatever these values are. Only `wlan_bandwidth` is copied into CloudSim fields (`DefaultEdgeServerManager.java` lines 145, 271). `SimSettings.java` (lines 217-220) stores all three, but `wan_bandwidth` is used only by the core's `MM1Queue` network model, which our app does not use, and `gsm_bandwidth` is never used.]* | tutorial2 |
| `orchestrator_policies` | RANDOM, MOBILE_UTIL_HEURISTIC, EDGE_UTIL_HEURISTIC, NETWORK_BASED, UTILIZATION_BASED, PLAIN_BANDIT, FADING_BANDIT | Which deciders to run | main loop | our 7 policies (D-5), set by LOG.md C-19. The final runs (`scripts/final.sh`) write one policy per run folder, so this base list is for reading only *[Added in C-36, 2026-12-04: `final.sh` also runs the 3 ablation versions FADING_BANDIT_NO_FADE, FADING_BANDIT_NO_FAIL and FADING_BANDIT_NO_WIPE (D-14), which are not in this base list.]* |
| `simulation_scenarios` | DEFAULT_SCENARIO | Only one scenario variant | main loop | tutorial2 |

## 2. The three places a task can run

| Place | Size | Speed of one core | Source |
|---|---|---|---|
| **Own phone** | 1 VM, 1 core, 2 GB RAM | 4000 MIPS (4 GIPS) | `core/mips_for_mobile_vm` = 1 / 4000. The professor's journal-paper app (sample_app3) uses the same 1 core × 4000 MIPS |
| **Edge** | 14 servers, one per access point. Each server has 8 VMs × 2 cores. That is 112 VMs and 224 cores | 10,000 MIPS (10 GIPS) | `edge_devices.xml`, identical to tutorial3's (F-2) |
| **Cloud** | 1 server, 4 VMs × 4 cores (16 cores), 32 GB RAM per VM | 100,000 MIPS (100 GIPS) | `*_cloud_*` lines 26-32, identical to tutorial3's |

- **Simple picture:** an edge core is 2.5× a phone, and a cloud core is 10× an edge core. One task uses one core (`required_core` = 1). When more tasks than cores share a VM, they take turns, and each one slows down.
- **Total muscle** (*derived*): edge = 224 × 10 = 2240 GIPS; cloud = 16 × 100 = 1600 GIPS; phones = N × 4 GIPS, so the phones' share grows with the crowd.
- **Prices** in `edge_devices.xml` (`costPer*`): CloudSim reads them, but EdgeCloudSim always reports a cost of 0 (EXPLAIN.md). *[Corrected in C-36, 2026-12-04: this is `../EdgeCloudSim_study/EXPLAIN.md` (§2), outside `term_project/`.]* They are inert.

## 3. The three apps (`applications.xml`)

| | Augmented reality (AR) | Health | Infotainment |
|---|---|---|---|
| Share of phones running it | 30% | 30% | 40% |
| Mean time between tasks while active | 2 s | 3 s | 5 s |
| Active / idle period | 40 / 20 s | 60 / 30 s | 30 / 30 s |
| Upload / download (mean) | 3000 / 1000 KB | 900 / 500 KB | 2000 / 4000 KB |
| Task length (mean) | 20,000 MI | 8000 MI | 16,000 MI |
| CPU claim on phone / edge VM / cloud VM | 20 / 5 / 1 % | 8 / 2 / 0.4 % | 16 / 4 / 1 % |

**Plain meaning:**
- Each phone picks one app at the start and keeps it.
- The app is "on" for its active period and makes tasks at random moments (a Poisson process), then rests for its idle period, over and over.
- Sizes and lengths are random around the mean (exponential).
- All phones switch on and off in step, so load comes in waves. We found this earlier (EXPLAIN.md §5.1). *[Corrected in C-36, 2026-12-04: not all phones switch together. Each phone's first active period starts at a random time between 10 s and 10 s + its active period (`task_generator/IdleActiveLoadGenerator.java` lines 105-109). After that, the periods have fixed lengths. So the phones of one app stay roughly in step, and the load still comes in waves. With our periods, the share of active phones swings between 50% and 100% for AR and for Health (each app on its own), and between 0% and 100% for Infotainment (formula in EXPLAIN.md §5.1). EXPLAIN.md is `../EdgeCloudSim_study/EXPLAIN.md`, outside `term_project/`.]*

**CPU claim:** this is an admission number. A VM refuses a new task if the claims already on it plus the new one would pass 100%. It does not set speed; speed comes from sharing cores. How many tasks fit at once (*derived*, 100 / claim):

| Place | AR | Health | Infotainment |
|---|---|---|---|
| Phone | 5 | 12 | 6 |
| Edge VM | 20 | 50 | 25 |
| Cloud VM | 100 | 250 | 100 |

The claims do not follow the speeds. An edge VM is 5× a phone's capacity but its claims are only 4× smaller. A cloud VM is 20× an edge VM, but the AR claim is only 5× smaller. These are the professor's chosen numbers, and we keep them (D-6).

**Two inert fields:** `prob_cloud_selection` (20/20/10) and `delay_sensitivity` (0) must be present, but this code base never reads them (F-4).

## 4. Network (measured tables in `tutorial3/SampleNetworkModel.java`)

*[Added in C-36, 2026-12-04: the tables are tutorial3's, but the file we ran is `phone_edge_cloud/SampleNetworkModel.java`. It is the same except for its package name and one fix: the WLAN and WAN "users" are the uploads and downloads in progress on that link. tutorial3 counted only uploads (defect D1, LOG.md F-6; fixed in C-6). The line numbers below are tutorial3's unless a note says otherwise.]*

| Link | Rule | Meaning | Where |
|---|---|---|---|
| **WLAN** (phone to access point) | delay = size in Kb ÷ (table speed × 3) | The table comes from real Wi-Fi measurements. The code multiplies it by 3 because "802.11ac is about 3× faster than 802.11n". The speed depends on how many phones are using that access point *[Corrected in C-35, 2026-12-04: it depends on how many WLAN transfers (uploads + downloads, both counted since the C-6 fix) are in progress at that access point, not on phones. With 101 or more already in progress the table runs out: the delay is 0 and the task fails for lack of WLAN bandwidth (the table's "1 user" is one transfer alone, so the 101st transfer still gets the last entry and the 102nd fails). This happens in the final runs (figure 6 in `runs/F1_final/analysis/plots/`, "WLAN bandwidth"; for example 7.2% of NETWORK_BASED's tasks at 1000 phones). Source: `phone_edge_cloud/SampleNetworkModel.java` lines 64-166 and 371-376.]* | lines 347-363; table from line 64. 1 user = 88,040 Kbps × 3 ≈ 264 Mbps *[Corrected in C-36, 2026-12-04: lines 347-363 are in tutorial3's file. In the file we ran, `phone_edge_cloud/SampleNetworkModel.java`, the C-6 fix added lines above them, so the same WLAN code is at lines 368-385. The table starts at line 64 in both files.]* |
| **WAN** (to the cloud) | delay = size in Kb ÷ table speed | The internet speed per user drops as more phones at the same access point use it. With 25 or more users at one access point the table runs out: the delay is 0, which means the task fails for lack of bandwidth *[Corrected in C-35, 2026-12-04: "users" here are cloud transfers (uploads + downloads, both counted since the C-6 fix) in progress at that access point, not phones. A new cloud transfer gets delay 0 and fails when 25 or more are already in progress (the table has 25 entries). The table's "1 user" is one transfer alone, so the 25th transfer still gets 1.3 Mbps and the 26th fails. Source: `phone_edge_cloud/SampleNetworkModel.java` lines 169-195 and 389-394.]* | lines 366-382; table at lines 169-195. Speed is 20.7 Mbps for 1 user, 7.0 for 10, 1.5 for 20, 1.3 for 25 *[Corrected in C-36, 2026-12-04: lines 366-382 are in tutorial3's file. In the file we ran, `phone_edge_cloud/SampleNetworkModel.java`, the same WAN code is at lines 387-404, after the C-6 fix. The table is at lines 169-195 in both files.]* |
| **MAN** (edge to a far edge) | M/M/1 queue: 1.3 Gbps, plus 0.005 s | Used only when the chosen edge server is not at your own access point | lines 415, 431 |
| **Phone** | no network | A task on your own phone sends nothing | tutorial2 phone path |

**How long one task takes alone** (*derived*: mean sizes, 1 user on each link, no queue)

| App | Own phone | Edge (WLAN up + run + WLAN down) | Cloud (WAN up + run + WAN down) |
|---|---|---|---|
| AR | 5.0 s | 0.09 + 2.0 + 0.03 = **2.1 s** | 1.16 + 0.2 + 0.39 = **1.75 s** |
| Health | 2.0 s | 0.03 + 0.8 + 0.02 = **0.84 s** | 0.35 + 0.08 + 0.19 = **0.62 s** |
| Infotainment | 4.0 s | 0.06 + 1.6 + 0.12 = **1.78 s** | 0.77 + 0.16 + 1.55 = **2.48 s** |

**What this means:**
- When everything is empty, the cloud wins for AR and Health and the edge wins for Infotainment. The phone is the slowest, but it never waits for the network.
- That ranking changes with the crowd:
  - With 10 internet users at one access point, AR's cloud trip takes 32,000 Kb ÷ 6995 Kbps + 0.2 ≈ 4.8 s, about the same as the phone.
  - With 25 users at one access point, the cloud door fails. *[Corrected in C-35, 2026-12-04: here and in the line above, "users" are cloud transfers in progress at that access point, not phones. A new cloud transfer fails when 25 or more are already in progress (see the WAN row above).]*
- So the best door depends on the moment. That is why a learner makes sense.

## 5. Movement (Nomadic model)

| Place type | Count | Mean stay | Source |
|---|---|---|---|
| Busy (attractiveness 0) | 2 | 600 s | `edge_devices.xml` counts; config `attractiveness_L1..L3_mean_waiting_time` |
| Medium (attractiveness 1) | 4 | 400 s | same |
| Quiet (attractiveness 2) | 8 | 200 s | same |

- **Plain meaning:** people stay at a place for a random time, then jump to a different place picked at random.
- **Average crowd per place** (*derived*: share of time ∝ stay, so one place's share = its stay ÷ 4400):
  - busy places: 13.6% of the phones each;
  - medium places: 9.1% each;
  - quiet places: 4.5% each.

  At 2000 phones that is about 273, 182 and 91 phones per place. So the busy places hit the WAN's 25-user limit first. *[Corrected in C-35, 2026-12-04: our experiments never used 2000 phones (the only 2000-phone run, R-1, just timed stock tutorial2); our largest crowd is 1000 phones (§1). At 1000 phones that is about 136, 91 and 45 phones per place (1000 × 13.6%, 9.1% and 4.5%). The WAN's 25-user limit counts cloud transfers in progress at the access point, not phones there (see §4). Whether the busy places reach that limit first was not checked.]*
- **Mobility failure:** if a phone leaves its place before its edge or cloud answer comes back, the task fails. A task on its own phone cannot fail this way.

## 6. How much work the phones make (*derived*)

Average work per phone = (share of time active) × (tasks per second while active) × (task length).

| App | Average | Compared with one phone (4000 MIPS) | While active |
|---|---|---|---|
| AR | (40/60) × (1/2) × 20,000 = 6667 MI/s | **167%** | 10,000 MI/s, 250% |
| Health | (60/90) × (1/3) × 8000 = 1778 MI/s | 44% | 67% |
| Infotainment | (30/60) × (1/5) × 16,000 = 1600 MI/s | 40% | 80% |

**What this means:**
- An AR phone cannot do all of its own work. It must send away at least about 60% of its work. *[Corrected in C-35, 2026-12-04: on average over time (active and idle together) it must send away at least about 40% (1 − 4000/6667 ≈ 0.40; table above). The 60% holds only while it is active, when it makes work 2.5× faster than it can run it (1 − 4000/10,000 = 0.60).]*
- Health and Infotainment phones could keep most of their work, but would be slow (2-4 s per task).
- **Total demand at 2000 phones:** the crowd's mean is 0.3 × 6667 + 0.3 × 1778 + 0.4 × 1600 ≈ 3173 MI/s per phone, so about 6350 GIPS in total. *[Corrected in C-35, 2026-12-04: our experiments never used 2000 phones (only the R-1 timing run of stock tutorial2 did); our largest crowd is 1000 phones. At 1000 phones the total demand is 3173 MI/s × 1000 ≈ 3170 GIPS, and the phones together have 1000 × 4 = 4000 GIPS (the 8000 GIPS below is for 2000 phones). The edge and cloud total of 3840 GIPS does not change with the crowd (§2: 2240 + 1600).]*
  - The phones together have 8000 GIPS.
  - The edge and the cloud together have 3840 GIPS.
- So raw computing power is not the main limit. The network is: per-place WAN users, WLAN sharing and moving away. *[Corrected in C-36, 2026-12-04: the pooled computing power is not the limit, but the room on each VM (the CPU claims, §3) can be. At 1000 phones, PLAIN_BANDIT fails 12.69% of tasks, and 12.09% of tasks fail because the phone's VM has no room. NETWORK_BASED fails 17.52%, and 5.79% (about a third) because the edge VM has no room. For the other policies the network and moving away dominate. For example, ours fails 5.90%: WAN 2.23, moved away 1.85, no room on the phone's VM 1.31 and WLAN 0.51 (means over 10 seeds, `runs/F1_final/analysis/summary.csv`; see also IMPLEMENTATION.md §7).]*

## 7. Literature check (asked for in D-6)

**What the sources say:**

| Source | Status | What it tells us |
|---|---|---|
| [Sonmez, Ozgovde & Ersoy, *EdgeCloudSim*, Trans. Emerging Telecommunications Technologies, 2018, e3493](https://onlinelibrary.wiley.com/doi/abs/10.1002/ett.3493) | From code only: its sample app (sample_app3) is in the repo | Phone = 1 core × 4000 MIPS, the same as ours. AR / Health / Infotainment are its app family. Its sizes differ (for example, AR is 12,000 MI) |
| sample_app5: [Sonmez et al., IEEE T-ITS 2020](https://ieeexplore.ieee.org/abstract/document/9208723/) | From code only | Its vehicles have 1000 MIPS, with a different app set. Its UCB bandit is our "plain bandit" competitor (F-1) |
| [Al-Tarawneh & Alnawayseh, IJACSA 12(4), 2021](https://ftp.saiconference.com/Downloads/Volume12No4/Paper_39-Performance_Assessment_of_Context_aware_Online_Learning.pdf) | Title and abstract only: the PDF could not be fetched | Context-aware bandit offloading (app type, server load), evaluated in EdgeCloudSim. **The closest prior work; read it before designing our learner** |
| [Sun et al., *Adaptive Learning-Based Task Offloading for VEC* (ALTO), arXiv 1901.05205](https://arxiv.org/pdf/1901.05205) | Search snippet only | An adaptive UCB for changing conditions, reported up to 30% lower delay than plain UCB. Supports our "forget old notes" idea |
| [Wang & Zhang, *Adaptive MAB Learning for Task Offloading in Edge Computing*, arXiv 2306.05856, 2023](https://arxiv.org/abs/2306.05856) | Full text read | Plain UCB and ε-greedy do poorly under "tidal" (wave-like) traffic, and the paper switches strategy when variance changes. It is a toy model with no failures and no cloud |
| [Journal of Cloud Computing, 2021 (13677-021-00243-9), Table 4](https://journalofcloudcomputing.springeropen.com/articles/10.1186/s13677-021-00243-9/tables/4) | Search snippet only | Reuses EdgeCloudSim-style apps (AR 9000 MI, Health 3000 MI, Infotainment 15000 MI). This shows other authors reuse the professor's app tables as they are |

**Takeaways:**
- Our numbers match what the professor's own published scenarios use: the same phone speed and the same app family. *[Corrected in C-36, 2026-12-04: our phone, edge, cloud and network settings match the professor's journal scenario (sample_app3): its `edge_devices.xml` is byte-identical to ours, and its phone, cloud and network lines in `default_config.properties` are the same. Our apps come from its app family. Our app sizes and stays are tutorial2's, not the journal's: there, AR is 12,000 MI, a fourth app (HEAVY_COMP_APP) is added, and the stays are 480/300/120 s. Our run length (30 min, C-2) is neither tutorial2's (15 min) nor sample_app3's (33 min), but it is the value of the professor's Case Study 3 slides (C-2).]*
- No source we saw gives a reason to change any number.
- Two papers support our design choices:
  - load waves hurt plain bandits, so forgetting is worth testing;
  - a context-aware bandit (by app type) has prior EdgeCloudSim work we must cite and compare against in the slides.

*[Updated in C-32, 2026-11-23: `RELATED_WORK.md` replaces this paper list. Four details above were weak or wrong:*
- *the T-ITS paper is 2021 (vol. 22), not 2020;*
- *ALTO does **not** forget old results, so it does not support the forgetting idea;*
- *its "up to 30%" is with 1 task-generating vehicle; with 10 it is 13%;*
- *Al-Tarawneh & Alnawayseh's best method is online regression; their bandits never forget. That paper is now read in full.*

*Also: Wang & Zhang was later published at ICASSP 2024. Closer works found only after the runs (TOD, Sisyphus, sliding-window UCB) are in RELATED_WORK.md.]*
