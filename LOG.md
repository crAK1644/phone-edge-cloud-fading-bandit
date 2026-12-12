# Term project log

The record of every decision and every change for the CMPE term project, so that each result can be traced back to its cause. New entries go at the bottom.

- **Baseline:** EdgeCloudSim clone at `../EdgeCloudSim`, commit `83969dd`. Its source and configs are unmodified; only `bin/` and `scripts/tutorial1/output/` have been added.
- **Code used from C-9 on:** the standalone project `sim_project/` (D-10). It is the baseline core plus our app and one core fix (C-10). Every difference is listed in `sim_project/ORIGIN_DIFFS.patch`, and `IMPLEMENTATION.md` explains every file.
- **Assignment:** `~/Desktop/assignment.pdf`.
  - Our own algorithm against competitors.
  - At least 10 repetitions.
  - Each run at least 20 simulated minutes, with at least 2 minutes of warm-up.
  - In-class presentation on 2026-12-18.
- **Entry types:**
  - **D-n** is a decision: the options, the choice and why.
  - **C-n** is a change to code or config: the file, what changed, why, and how it was checked.
  - **F-n** is a finding a decision relies on, with file:line evidence at the baseline commit.
  - **R-n** is a run made to measure something, such as time or cost. Its files are in `runs/`.
  - **V-n** is a verification run, made only to prove the code is right. Its files are in `runs/`.

---

## 2026-10-23

### D-1: Learning algorithm type

- **Options:**
  - a plain if-then rule (low effort);
  - a bandit learner (medium effort);
  - a neural network (high effort and risk).
- **Chosen by the user:** a bandit learner.

### D-2: Scenario idea

- **Options** (proposed in the style of the Week 5 slides):
  1. Campus, with two doors: edge or cloud. Built on tutorial3.
  2. Campus, with three doors: own phone, edge or cloud. Built from tutorial3 and tutorial2.
  3. Highway, with three doors: roadside edge, cloud via roadside, or cloud via cellular. Built on sample_app5.
- **Chosen by the user:** idea 2.
- **Recommended by Claude:** idea 1, for the fewest code changes. The user preferred the richer three-door problem.

### F-1: A bandit already exists in the code base

`sample_app5/MultiArmedBanditHelper.java` implements UCB. We must cite it, and our learner must differ from it.

| What it does | Where |
|---|---|
| Scores a failure as a fixed 1.25, 2 or 2.75 s, so a failure can score better than a slow success | lines 136-145 |
| Keeps a running average over all results, with no forgetting | lines 166-168 |
| Uses one shared estimate for all task types; task length only scales exploration | line 94 |

### F-2: tutorial2 and tutorial3 differ in few places

**Factory** (`SampleScenarioFactory.java`): the two differ only in the edge server manager and the mobile server manager.
- tutorial2 uses its own `SampleEdgeServerManager` and `SampleMobileServerManager`. The latter gives each phone one VM.
- tutorial3 uses the defaults: `tutorial3/SampleScenarioFactory.java:82,100`. The default mobile manager gives phones no processor.

**Network layout:** `edge_devices.xml` is identical in both.

**Config** (`default_config.properties`): the files differ only in these lines.

| Lines | Setting | tutorial2 | tutorial3 |
|---|---|---|---|
| 35-38 | Phone VM | 1 core, 4000 MIPS | none |
| 41 | Policy list | RANDOM, MOBILE_UTIL_HEURISTIC, EDGE_UTIL_HEURISTIC | NETWORK_BASED, UTILIZATION_BASED, RANDOM |
| 47-49 | Mean wait at places (s) | 600/400/200 | 480/300/120 |

The cloud settings at lines 26-32 are identical: 1 host, 4 VMs × 4 cores × 100,000 MIPS.

**App tables** (`applications.xml`):
- tutorial2 gives a CPU claim for all three places: phone, edge and cloud.
- tutorial3 gives a phone claim of 0.

**Device managers** (`SampleMobileDeviceManager.java`):
- tutorial3 handles three paths: cloud over WAN, the local edge, and a far edge through the MAN relay.
- tutorial2 handles two paths: the phone (no network) and the local edge only.

**Network models** (`SampleNetworkModel.java`):
- tutorial3 has the adaptive MAN queue, but its download hooks are empty (defect D1, lines 338-345).
- tutorial2 has working download hooks (lines 298-313).

**Edge reach** (`SampleEdgeOrchestrator.java`):
- tutorial2 reaches only the serving access point's host (line 92).
- tutorial3 can use any edge host (line 145).

### F-3: The professor's rules, from their source code

**tutorial2** (`tutorial2/SampleEdgeOrchestrator.java`):

| Rule | Behavior | Lines |
|---|---|---|
| RANDOM | phone or edge, 50/50 | 65 |
| MOBILE_UTIL_HEURISTIC | phone if its load < 75%, else edge | 73-79 |
| EDGE_UTIL_HEURISTIC | edge if the local edge host's load < 90%, else phone | 84-96 |

**tutorial3** (`tutorial3/SampleEdgeOrchestrator.java`):

| Rule | Behavior | Lines |
|---|---|---|
| NETWORK_BASED | cloud if probed WAN bandwidth > 5 Mbps, else edge | 84-86 |
| UTILIZATION_BASED | cloud if average edge load > 75%, else edge | 91-94 |
| RANDOM | cloud or edge, 50/50 | 99 |

Each published rule uses only two of our three doors.

### D-3: Code base

- **Options:**
  - tutorial3's code plus tutorial2's phone path;
  - tutorial2's code plus tutorial3's cloud and MAN paths.
- **Chosen:** tutorial3's code plus tutorial2's phone path.
- **Why:** the phone path has no network events, so it is the smallest addition (F-2). Edge reach stays as tutorial3 has it: any edge host.

### D-4: Who keeps the learner's notebook

- **Options:**
  - one shared notebook with a page per app type;
  - each phone keeps its own.
- **Chosen by the user:** each phone keeps its own notebook. Each phone runs exactly one app, so this is also per app.
- **Known risks to measure:**
  - Each phone learns from its own tasks only. That is about 150-600 tasks in 30 minutes, depending on the app.
  - Many phones may switch to the same door at once (herding).

### D-5: Competitors

- **Chosen by the user:** all of the professor's rules (F-3), plus a 3-door random policy and the plain bandit (F-1), plus ours. That makes 7 policies.

### D-6: Workload and settings numbers

- **Options:**
  - our own config, based on tutorial2's files, with every number explained;
  - two configs (tutorial2-based and tutorial3-based), run and compared.
- **Chosen by the user:** our own config, studied. A number may change later only as a logged change, followed by a rerun.
- The user also asked to check papers that cite EdgeCloudSim for typical values. That check informs us only; it changes nothing without the user's approval.

### C-1: Copied the config into the project

- **What:** copied `EdgeCloudSim/scripts/tutorial2/config/{default_config.properties, applications.xml, edge_devices.xml}` to `term_project/config/`.
- **Check:** the SHA-256 of each copy equals the original's:
  - `applications.xml`: `cac24f6c…`
  - `default_config.properties`: `626dc771…`
  - `edge_devices.xml`: `120afc31…`

### C-2: Run length 15/1 → 30/5 minutes

- **What:** in `term_project/config/default_config.properties`, `simulation_time` changed from 15 to 30 and `warm_up_period` from 1 to 5.
- **Why:**
  - The assignment requires at least 20/2.
  - 30/5 is what the professor's Case Study 3 slides use.
- **Check:** `diff` against the original shows exactly these two lines.

### F-4: Config facts found while copying

- **The comment at `default_config.properties:34` is wrong.** It says "mobile devices has no processing unit in this scenario", but tutorial2 does give phones 1 core at 4000 MIPS. The comment was copied from tutorial3, and we leave it unchanged.
- **Two app fields are inert in tutorial2 and tutorial3.**
  - `prob_cloud_selection` and `delay_sensitivity` must be present (`SimSettings.java:859-872`).
  - They are read only by sample_app1's `MM1Queue`, `BasicEdgeOrchestrator`, sample_app4 and sample_app5.
  - Neither tutorial reads them.

### F-5: Which settings our code base actually reads

Evidence: a grep of the sources at the baseline commit.

**Read:**
- `lan_internal_delay` is the MAN queue's fixed delay (`tutorial3/SampleNetworkModel.java:415,431`).
- The interval settings drive logging only (`SimManager.java:316`, `SimLogger.java:622-819`).

**Ignored by tutorial3's code:**
- `wan_propagation_delay`, which only `MM1Queue` and sample_app5 read.
- `wan_bandwidth` and `gsm_bandwidth`.
- `wlan_bandwidth`, which is only copied into CloudSim fields (`DefaultEdgeServerManager.java:145,271`) and never used for delay.

**How delays are computed:**

| Link | Rule | Where |
|---|---|---|
| WLAN | Kb ÷ (table × 3) | `tutorial3/SampleNetworkModel.java:347-363` |
| WAN | Kb ÷ table. At 25 or more users per access point the result is 0, which means a bandwidth failure | `tutorial3/SampleNetworkModel.java:366-382` |

**Explained in CONFIG.md:** every config number, with derived best-case numbers and a literature check. The derived numbers were recomputed with a Python check on 2026-10-23, and every value matches CONFIG.md.

### D-7: Learner design

The learner lives on each phone (D-4). Its notebook has one line per door (phone, edge, cloud), and each line holds a faded average score plus a faded count.

**Picked by Claude.** These were presented to the user, who did not object.

| Part | Choice | Why |
|---|---|---|
| D-7.1 Score | A success scores service time ÷ (task length / 4000 MIPS), which is the time the task would take alone on its own phone. 1.0 = the same as the phone alone | Makes random task sizes comparable. The plain bandit also divides, by task length (`MultiArmedBanditHelper.java:148`) |
| D-7.2 Exploration | A UCB "unsure bonus" with the same formula and BETA = 1 as the plain bandit (`MultiArmedBanditHelper.java:94`) | Differences from the plain bandit then come only from our new parts |
| D-7.3 Feedback | Every failure is reported: rejections, bandwidth failures and mobility failures. The plain bandit competitor gets exactly the same events | sample_app5 hides mobility failures from its learners (F-1, NOTES D7). Hearing the same events keeps the race fair |
| D-7.4 Start | Each phone tries each door once | Uses no hidden knowledge, unlike the plain bandit's estimated starting delays |

**Chosen by the user:**

| Part | Choice | Rejected options |
|---|---|---|
| D-7.5 Failure cost | A fixed score F | "worst score seen so far" |
| D-7.6 Forgetting | Fade with the clock: a note loses half its weight every h seconds. This is discounted UCB, Garivier & Moulines, ALT 2011. *[Corrected in C-32: more exactly a clock-time variant of discounted UCB, which fades per decision; see RELATED_WORK.md §3.3.]* Candidates: h = 30, 60, 120 s | keep the last N notes; never forget |
| D-7.7 Moving | When the phone moves to a new place, wipe the edge and cloud lines and keep the phone line | do nothing special |

**Tuning protocol for h and F:**
- Short trial runs on pilot seeds that are disjoint from the 10 final seeds.
- Pick the values, freeze them, and log them as a decision before any final run.
- A sensitivity graph goes in a backup slide.

**Ablation plan:** switch off one part at a time (no fading, no failure cost, no wipe on moving) at 400, 1200 and 2000 phones, with 10 repetitions each.

### R-1: Timing run (stock tutorial2, 2000 phones)

**R-n** is a run: its purpose, inputs, command and outcome. Its files live in `runs/R1_timing_t2_2000/`.

- **Purpose:** measure how long one run takes, to set the compute budget. It decides nothing about the scenario itself.
- **Code:** stock tutorial2 at commit `83969dd`, using the `bin/` already built from that source.
- **Config:** a copy of `term_project/config` (30/5 min) with two lines changed for this run only:
  - `min_number_of_mobile_devices` = 2000, so only the 2000-phone point runs;
  - `orchestrator_policies` = MOBILE_UTIL_HEURISTIC, which was the slowest policy on the Case Study 2 complexity slide, so this is a conservative estimate.
- **Seed:** 20261023. This is a **pilot seed** and must not be one of the 10 final seeds.
- **Machine:** Apple M4, 10 cores, 16 GB RAM, openjdk 21. The command runs under `/usr/bin/time -l`.
- **Started:** 2026-10-23 20:14:45.

**Outcome:**
- **Finished:** 20:53:52, exit code 0.
- **Wall time:** 39.1 min (2346.75 s real, 2340.50 s user, 13.45 s sys). The run is single-threaded: user ≈ real, so it uses one core.
- **Peak memory:** 655 MB footprint, 626 MB resident.

**Sanity check:**

| Count | Value |
|---|---|
| Tasks expected after warm-up (from the app table) | 2000 × 1500 s × (0.3·(40/60)/2 + 0.3·(60/90)/3 + 0.4·(30/60)/5) ≈ 620,000 |
| Tasks counted | 618,531 |
| Unfinished at the end | 4,547, counted separately |

The two counts agree well.

**Side observations** (from one pilot seed, so not results):
- The phone-load rule kept 464,362 of 618,531 tasks on the phones.
- Average service time was 9.2 s, and processing made up 9.2 s of it.
- 4.7% of tasks failed, mostly for lack of edge VM capacity (25,828 tasks).
- AR fails 9.3% of the time.
- QoE is reported as 0% because these apps set no delay requirement, so QoE is meaningless in this scenario.

**Budget estimate** (to be refined):

| Item | Estimate |
|---|---|
| One sweep over the 10 crowd sizes | ≈ 4.82 × T(2000) ≈ 188 min |
| Main experiment: 7 policies × 10 repetitions | 70 sweeps ≈ 220 CPU-hours |
| Ablation: 3 variants × (400, 1200, 2000) × 10 repetitions | ≈ 31 CPU-hours |
| Wall time, main experiment, 4 / 6 / 8 runs in parallel | ≈ 55 / 37 / 28 h |

- **Scaling factor:** the 4.82 assumes cost grows with crowd size the way it does in the Case Study 2 complexity slide (MOBILE_UTIL curve).
- **The slide values were read by eye:** 2, 11, 21, 42, 64, 83, 134, 130, 139 and 164 min for 200 to 2000 phones.
- **Parallel runs:** memory allows about 10 parallel runs (0.65 GB each, 16 GB total). But the M4 has 4 performance cores and 6 efficiency cores, so parallel speed-up is below 10×.
- **Not yet counted:** the merged app (cloud plus learner) may cost more per run.

### C-3: New app package `phone_edge_cloud`, copied from tutorial3

- **Where:** EdgeCloudSim clone, new branch `term-project` made from `master` at `83969dd`. Nothing is committed yet.
- **What:** the 5 tutorial3 sources were copied into `src/edu/boun/edgecloudsim/applications/phone_edge_cloud/`:
  - `MainApp`, `SampleScenarioFactory`, `SampleEdgeOrchestrator`, `SampleMobileDeviceManager`, `SampleNetworkModel`.
  - Only two kinds of line changed, both by `sed`:
    - the `package` line now says `phone_edge_cloud`;
    - `APPLICATION_FOLDER` in `MainApp` now says `"phone_edge_cloud"`.
- **Why:** D-3 says our code is tutorial3 plus tutorial2's phone path. We start from an exact copy, so every later difference from tutorial3 is one of our logged changes.
- **Check:** `diff` against tutorial3 shows only those lines. The package compiles into `bin/` with `javac`.

### V-1: The copy behaves exactly like tutorial3

**V-n** is a verification run: we ran something only to prove the code is right. Its files live in `runs/V1a_t3_stock/` and `runs/V1b_t3_copy/`.

- **Inputs, the same for both:**
  - tutorial3's own config, with `max_number_of_mobile_devices` = 200 so the run is small (200 phones only);
  - tutorial3's 3 policies;
  - 15/1 minutes;
  - pilot seed 20261023.
- **Runs:** A is stock `tutorial3.MainApp`; B is our `phone_edge_cloud.MainApp`. Each took about 4 s.
- **Command:** `bash scripts/same.sh runs/V1a_t3_stock runs/V1b_t3_copy`.
- **Outcome:** "compared 24 files, 0 differ". The console output is also the same, apart from the timing lines.
- **Meaning:** the copy is faithful. Any later difference is caused by our changes.
- **Tool fix:** `scripts/same.sh` uses bash's `<(...)`, so its first line was changed from `#!/bin/sh` to `#!/bin/bash`.

### C-4: Phone path and the professor's rules added to `phone_edge_cloud`

All four files are in `src/edu/boun/edgecloudsim/applications/phone_edge_cloud/`. Every added line carries a comment saying where it came from.

1. **`SampleMobileServerManager.java`** (new file): a copy of tutorial2's file with only the `package` line changed (checked with `diff`). It gives each phone one VM, sized by the config (1 core, 4000 MIPS).
2. **`SampleScenarioFactory.java`:** the phone manager is now `SampleMobileServerManager(numOfMobileDevice)` instead of tutorial3's `DefaultMobileServerManager`, which gives phones no processor (F-2). The unused import is removed.
3. **`SampleMobileDeviceManager.java`:** tutorial2's phone path (F-2).
   - A new event, `REQUEST_RECEIVED_BY_MOBILE_DEVICE` (BASE + 8).
   - `submitTask`: the phone door has no upload. The task gets delay 0 and VM type MOBILE_VM. The "delay > 0" gate lets the phone through, and the phone skips `uploadStarted` and `setUploadDelay`.
   - `processOtherEvent`: the new event hands the task to the phone's VM.
   - `processCloudletReturn`: a phone result ends the task at once, with no download and no mobility check, exactly as in tutorial2.
   - Two variables (`nextDeviceForNetworkModel`, `delayType`) now start at 0 and null, because Java requires it. The phone path never reads them.
4. **`SampleEdgeOrchestrator.java`:**
   - `MOBILE_UTIL_HEURISTIC` and `EDGE_UTIL_HEURISTIC` are copied from tutorial2 (F-3).
   - `EDGE_UTIL_HEURISTIC` computes the local host's load inline, with the same sum as tutorial2's `SampleEdgeServerManager.getAvgHostUtilization`. So we keep tutorial3's default edge manager instead of copying a 264-line file for 14 lines.
   - `RANDOM` now gives each of the three doors a 1/3 chance (D-5). Both tutorials split only two doors 50/50.
   - `getVmToOffload` gains tutorial2's phone choice: the phone's own VM, if the task's CPU claim fits in its free share.
   - The edge and cloud VM choice is unchanged: tutorial3's least-loaded VM on any host (D-3).

- **Why:** D-3 and D-5.
- **Check:** the package compiles; then V-2 and V-3.

### C-5: The WAN probe and the edge average moved inside their own rules

- **What:** tutorial3 measures a WAN probe and the average edge load for **every** task, whatever the policy. These two blocks now sit inside `NETWORK_BASED` and `UTILIZATION_BASED`, the only rules that use them.
- **Why:** the decision time (orchestrator overhead, line 7 of `ALL_APPS_GENERIC`) is a result we may show. With the old placement, every policy paid for those two rules' work. At 200 phones:

  | Policy | Before | After | Reference |
  |---|---|---|---|
  | MOBILE_UTIL_HEURISTIC | 1467 ns | 66 ns | stock tutorial2: 56 ns |
  | NETWORK_BASED | 1649 ns (stock tutorial3) | 83 ns | — |

  These are wall-clock timings, so only their size matters.
- **Check:** after C-5, V-2 again shows 0 differences, and V-3's phone lines are again identical.

### V-2: tutorial3's rules are unchanged by C-4 and C-5

- **Run:** `runs/V2_t3cfg_phonevm`, our app, pilot seed 20261023. It uses tutorial3's config with three changes:
  - `max_number_of_mobile_devices` = 200;
  - tutorial2's phone VM (1 core, 4000 MIPS, 2000 RAM, 32000 storage);
  - policies `NETWORK_BASED,UTILIZATION_BASED`. RANDOM is left out because C-4 changed it on purpose.
- **Command:** `bash scripts/same.sh runs/V2_t3cfg_phonevm runs/V1a_t3_stock`, compared against stock tutorial3 (V-1).
- **Outcome:** "compared 16 files, 0 differ", both after C-4 and after C-5.
- **Meaning:** giving phones a processor and adding the phone door changed nothing for tutorial3's rules.

### V-3: The phone path behaves like tutorial2's

- **Runs:**
  - `runs/V3a_t2_stock` is stock tutorial2;
  - `runs/V3b_t2_ours` is our app.
  - Both use tutorial2's own config, `max_number_of_mobile_devices` = 200, `MOBILE_UTIL_HEURISTIC`, and seed 20261023.
- **Expectation:**
  - This rule decides from the phone's own load only, so everything on the phone side must be identical.
  - The edge side must differ, because our edge door is tutorial3's: any host, the MAN relay, and tutorial3's network model (D-3).
- **Outcome (after C-5):**

  | Measure | Stock tutorial2 | Ours |
  |---|---|---|
  | Phone line (line 5) in all 4 result files: done / failed / unfinished / service time | 24971 / 0 / 308 / 9.11 s | identical |
  | Phone column of `VM_LOAD` | — | identical |
  | Tasks sent to the edge (done + failed + unfinished) | 8657 | 8657 |
  | Edge done / failed | 8573 / 65 | 8567 / 70 |
  | Average MAN delay | 0 s | 0.018 s |

- **Meaning:** the phone path is copied faithfully. The edge differences are the expected effect of D-3.

### F-6: Where defect D1 comes from

- **What:** in tutorial3's `SampleNetworkModel.java`, `downloadStarted` and `downloadFinished` contain only the comment `// ...existing code...`. It is a leftover editor placeholder.
- **Since when:** it has been there since the tutorial was added, in upstream commit `f6dc6aa` (found with `git log -S`). The same placeholder also appears at `tutorial5/MainApp.java:94`, which we do not use.
- **Effect:** a phone that is downloading a result is never counted as a user of its access point. WLAN and WAN speed depend on that count (F-5), so both links look faster than they should. Also, the WAN "25 or more users" failure starts later than it should.

### C-6: D1 fixed (the download hooks restored)

- **What:** the bodies of `downloadStarted` and `downloadFinished` in `phone_edge_cloud/SampleNetworkModel.java` were copied from tutorial2's. Both files use the same counter names.
- **Why:** F-6. Without the fix, the network ignores every result travelling back to a phone.
- **Check 1, by reading the code:** every `downloadStarted` is followed by an event that always calls `downloadFinished` on the same link.

  | Path | Start | Finish |
  |---|---|---|
  | Cloud | WAN, in `processCloudletReturn` | WAN, in `RESPONSE_RECEIVED_BY_MOBILE_DEVICE` |
  | Local edge | WLAN | WLAN, same event |
  | Far edge | MAN, then WLAN in `RESPONSE_..._TO_RELAY_MOBILE_DEVICE` | MAN in that event, then WLAN in `RESPONSE_RECEIVED_BY_MOBILE_DEVICE` |

- **Check 2, a counter run:** we used a scratch copy with a temporary print every 5 s. Our source is not changed.
  - Setup: 200 phones, our config, RANDOM, pilot seed.
  - No counter ever went below zero.
  - The WAN total stayed between 37 and 113 for the whole 30 minutes, and ended at 88. It did not grow, so nothing leaks.
  - Little's law predicts about 70: 200 phones × 0.2067 tasks/s × 1/3 to the cloud = 13.8 cloud tasks/s, times the measured 5.08 s of WAN time per task (upload + download, from this same run).
  - This counter run gives the same results as `runs/V4_d1_effect/after_200` (RANDOM), checked with `diff`; only the timing line differs.
- **Check 3, effect size:** V-4.

### F-7: The MAN queue's average task size never changes

- **What:** `getManDownloadDelay` and `getManUploadDelay` add the **current average** (`avgManTaskOutputSize`), not the task's own size, to the running total.
- **Consequence:** at every 5 s update, new average = (n × old average) / n = old average. The size stays at its starting value, the app-table mean (lines 226-237). Only the arrival rate adapts.
- **Same code elsewhere:** sample_app2 and sample_app4 have the same lines, so this is the published model's design.
- **Our choice:** we leave it unchanged and list it under limitations.

### F-8: What EDGE_UTIL_HEURISTIC means with any-host edge

- The rule checks the load of the host at the phone's own place. Our edge door, however, sends the task to the least-loaded VM anywhere (D-3).
- That door evens out the load across all hosts, so the local host's load is close to the average edge load.
- **In practice** the rule acts like "edge if the edge as a whole is below 90%, else the phone". The code is faithful to tutorial2; only its meaning shifts.

### F-9: "Unfinished on the phone" also counts tasks stuck in the network

- **What:** when the run stops, `SimLogger.java:714-725` sorts each unfinished task by its VM type. That type is set only when a task reaches its VM (`taskAssigned`) or is rejected.
- **Consequence:** a task still uploading keeps the default type 0, which is `MOBILE_VM` (`SimSettings.java:49-51`). Such a task is counted as "unfinished on the phone" even if it was going to the edge or the cloud.
- **Seen in V-4:** at 200 phones with RANDOM, "unfinished on the phone" rose from 145 to 166 after C-6, while the phone's done and failed counts stayed identical (19661 and 479). The phone's own tasks did not change, so the extra 21 must be tasks still in the network. They are most likely WAN uploads, which became slower after C-6; we did not trace them one by one.
- **Effect:** only the per-door unfinished counts. Done, failed and the times are not affected.
- **Our choice:** leave the logger unchanged, and never report per-door unfinished counts.

### V-4: How much the D1 fix changes the results

- **Runs:** `runs/V4_d1_effect/{before,after}_{200,1000}`.
  - Our config: 30/5 minutes, tutorial2-based apps.
  - Policies RANDOM (3 doors) and NETWORK_BASED, pilot seed 20261023.
  - "before" is our app with tutorial3's empty hooks: a scratch build of tutorial3's `SampleNetworkModel` with only the package line renamed, placed first on the classpath.
  - "after" is our app with C-6.
- **Status:** one seed, so this measures the size of the effect. It is not a result.
- **Outcome:**

  | Phones, policy | Version | Failed | Average service time | Cloud tasks failed | Average WAN time | Bandwidth failures |
  |---|---|---|---|---|---|---|
  | 200, RANDOM | before | 1.33% | 3.95 s | 202 | 2.84 s | 0 |
  | 200, RANDOM | after | 4.03% | 4.69 s | 1851 | 5.08 s | 1552 (WAN) |
  | 200, NETWORK_BASED | before | 1.20% | 3.62 s | 659 | 3.68 s | 0 |
  | 200, NETWORK_BASED | after | 1.25% | 3.53 s | 636 | 4.07 s | 0 |
  | 1000, RANDOM | before | 27.2% | 6.26 s | 84230 (74% of cloud tasks) | 16.8 s | 82659 (WAN) |
  | 1000, RANDOM | after | 31.2% | 5.97 s | 97914 (84%) | 18.7 s | 96940 (WAN) |
  | 1000, NETWORK_BASED | before | 7.8% | 13.25 s | 1704 | 4.81 s | 501 (WLAN) |
  | 1000, NETWORK_BASED | after | 22.0% | 16.35 s | 1132 | 4.89 s | 26203 (WLAN) |

- **How NETWORK_BASED changes:** once downloads count, its WAN probe sees a busier WAN, so it sends more work to the edge.
  - At 200 phones, edge tasks done rise from 5,899 to 16,806.
  - At 1000 phones, edge VM-capacity failures rise from 11,505 to 29,652, and the WLAN delay rises from 0.45 s to 1.77 s.
- **Phone side:** done and failed counts are identical before and after, as expected, because the phone never uses the network. The unfinished count differs because of F-9.
- **Meaning:** D1 is not a small detail. Fixing it roughly triples failures at 200 phones with RANDOM, and nearly triples them at 1000 phones with NETWORK_BASED. All our runs use the fixed code.
- **Cost:** at 1000 phones, one policy run takes about 10 min (1154-1230 s for 2 policies, with 4 runs in parallel) and peaks at 0.6 GB.

### F-10: At 1000 phones, the cloud door mostly fails

*[Corrected in C-35, 2026-12-04: this was measured with RANDOM (V-4). In the final runs at 1000 phones, RANDOM loses 81.5% and UTILIZATION_BASED 75.3% of their cloud tasks, but ours loses 21.1% and NETWORK_BASED 1.9% (failed ÷ (finished + failed) on the cloud line, mean of 10 seeds; V-16, finding F). "Users" below means WAN transfers in progress at that access point, not phones.]*

From V-4, after the fix:
- **Cloud:** with RANDOM, 84% of cloud tasks fail on WAN bandwidth.
  - At 200 phones, about 70 phones in total were on the WAN at once (C-6, check 2), which is about 5 per access point (14 places).
  - Five times the phones gives about 25 per access point on average, and more at the busy places.
  - At 25 or more users per access point, tutorial3's WAN gives delay 0, which counts as a failure (F-5).
- **Edge:** NETWORK_BASED pushes work onto the edge, which then runs out of VM capacity and WLAN.
- **Why it matters:** the cloud door is good at low crowd sizes and nearly useless at high ones. A learner has to discover this, which is what the study is about. It also means the 200-2000 device range spans light to badly overloaded.
- **Decision:** none. The device range stays under Pending.

## 2026-10-24

### D-8: How the two learners are built

**Picked by Claude**, to fill in D-5 and D-7. Each line is a choice the user can overturn.

**Policy names:**
- `PLAIN_BANDIT` is sample_app5's bandit (F-1).
- `FADING_BANDIT` is ours (D-7).
- `FADING_BANDIT_NO_FADE`, `FADING_BANDIT_NO_FAIL` and `FADING_BANDIT_NO_WIPE` are the three ablation variants (D-7).

**Plain bandit:** `sample_app5/MultiArmedBanditHelper.java` is copied into our package with two changes.
1. **Doors:** it chooses phone / edge / cloud instead of edge / cloud-via-RSU / cloud-via-GSM.
2. **Length range:** the shortest and longest task length are taken over the whole app table. sample_app5 assumes the first app is the shortest and the last is the longest (`VehicularEdgeOrchestrator.java:74-76`). In our table, AR (20000 MI) comes first and Infotainment (16000 MI) last, so its constructor would refuse to start.

Everything else is unchanged:
- **One notebook for all phones**, as in sample_app5. Unlike ours, it is not per phone.
- **Start:** one pretend note per door, the expected delay of the very first task, as in sample_app5 (`VehicularEdgeOrchestrator.java:268-286`). Phone = length / phone MIPS. Edge = WLAN up + down + length / edge VM MIPS. Cloud = WAN up + down + length / cloud VM MIPS. sample_app5 also replaces a zero delay with a maximum. We skip that, because the network is empty at the first task, so no delay can be zero.
- **Failure scores:** a fixed 1.25 / 2 / 2.75 s per app type is kept on purpose. These values were made for sample_app5's apps, and F-1 noted that a failure can then look better than a slow success. That weakness is part of the published method.

**Fading bandit** (D-7), on each phone:
- **Notebook:** 3 lines (phone, edge, cloud). Each line holds a faded score sum and a faded count.
- **Fading:** before every read or write, all lines are multiplied by 2^(−seconds since the last update / h).
- **Choice:** the door with the lowest average − √(BETA · (1 − normalized length) · ln(total count) / line count). This is the plain bandit's formula (D-7.2), with faded counts.
  - The total count is floored at 1, so ln is never negative. Under fading the total can drop below 1, which never happens in the plain bandit.
- **New door first** (D-7.4): a line with no notes is chosen first, in the order phone, edge, cloud.
  - Results come back late, so a few tasks can go to a new door before its first result arrives. D-7.4 says "once", but in practice it is "until the first result".
- **Pages per place** (D-7.7): edge and cloud notes belong to the place the task was sent from. Moving to a new place starts a new page, which wipes the edge and cloud lines; the phone line is kept.
  - A late result from the old place is dropped, because it describes a place the phone has left.
  - **Side effect:** most edge and cloud mobility failures are dropped this way. A mobility failure happens because the phone moved, so it is usually reported about the old place.

**Feedback** (D-7.3):
- The device manager reports every outcome to the orchestrator, at the same 11 places where it already reports to SimLogger: 2 successes and 9 kinds of failure.
- Both learners receive exactly the same events. Other policies ignore them.
- The chosen door is written on the task right after the decision, so a rejected task also knows its door.
- Service time is clock − task creation time, which is the same quantity SimLogger reports.

**Tasks of length 0:**
- Task lengths are random, and rounding them down sometimes gives 0 MI: about 41-135 tasks per million, depending on the app (F-11).
- The copied plain bandit would stop the run with an error on such a task (`validatePositiveFinite`). In the copy, a length of 0 is therefore read as 1 MI. This is the copy's third change.
- Our learner does not divide by task length (D-7.1 as revised in D-9), so it needs no such guard.

**Parameters:**
- h and F are read from the Java options `-Dlearner.h` and `-Dlearner.F`.
- The defaults are h = 60 s and F = 4 (four times the phone-alone time). They are only for building and checking; the final values come from the tuning protocol (D-7). The F candidates are still pending.
- Every run prints the values it used in `run.log`.

**Ablation variants:**
- `_NO_FADE`: no fading (h = ∞).
- `_NO_FAIL`: a failure writes no note, so the learner ignores failures.
- `_NO_WIPE`: one page for every place, with no dropping.

### F-11: Dividing by each task's own length blows up on tiny tasks

- **Cause:** task lengths are random (exponential), drawn around the app's mean (`TaskProperty.java:97`, `IdleActiveLoadGenerator.java:72`). Many tasks are therefore tiny.
- **Effect:** a door with a fixed network delay pays that delay even on a tiny task. Its score under D-7.1 (service time ÷ the task's own phone-alone time) then becomes huge.
- **Check:** a simulation of 1 million tasks per app. The door is modelled as 0.5 s of network plus the edge VM speed; scored by `python3`.

  | App | Length 0 per million | Per-task score: mean | median | max | Score ÷ app average: mean |
  |---|---|---|---|---|---|
  | AR | 41 | 1.38 | 0.54 | 2000 | 0.50 |
  | Health | 135 | 2.63 | 0.76 | 2000 | 0.65 |
  | Infotainment | 67 | 1.61 | 0.58 | 2000 | 0.52 |

- **What it means:**
  - The average is pulled far above the typical task, by 2.6 to 3.5 times.
  - A single note can be 500 times F = 4.
  - A notebook of about 20 faded notes would then avoid that door for minutes, because of one tiny task.
  - The phone door is hit much less, because it has no fixed delay. So the method is biased against the edge and the cloud.
- **The plain bandit** divides in the same way (service time ÷ task length). We keep that, because it is the published method.

### D-9: Score revised, divide by the app's average instead of each task's own length

- **Revises:** D-7.1, which was Claude's own pick. Changed by Claude because of F-11, and open for the user to overturn.
- **New score:** a success scores service time ÷ (the app's average task length / phone MIPS). 1.0 means "as long as this app's average task takes alone on the phone".
  - Each phone runs one app (D-4), so this is one fixed number per phone. It puts all phones on the same scale, and no single task can explode the score.
  - Big and small tasks still add noise, but the same noise hits every door, and the average stays honest.
- **Failure cost:** F keeps the same meaning: F = 4 is four times the app's average phone-alone time.
- **Unchanged:** the UCB bonus still uses each task's own normalized length, exactly as in the plain bandit (D-7.2).

### C-7: The two learners added

All changes are in `phone_edge_cloud/`.

1. **`MultiArmedBanditHelper.java`** (new file): a copy of sample_app5's with 3 changes (D-8), each marked "Our change":
   - the package line;
   - the door mapping in `updateUCB`;
   - a length of 0 is read as 1 MI.
2. **`FadingBandit.java`** (new file, about 90 lines): our learner as described in D-7, D-8 and D-9. Its `main` is a self-check covering 8 behaviours:
   - an untried door is tried first, in the order phone, edge, cloud;
   - the lowest average wins when there is no bonus;
   - the weight halves after h;
   - moving wipes the edge and cloud lines but keeps the phone line;
   - a late note from the old place is dropped;
   - no fading and no wipe keep the note.
3. **`SampleEdgeOrchestrator.java`:**
   - The constructor takes the number of phones. SimManager does not exist yet when `initialize()` runs (`SimManager.java:115-134`), so the number must be passed in.
   - `initialize()` builds the learner the policy needs, and prints h, F and the switches to `run.log`.
   - New `PLAIN_BANDIT` and `FADING_BANDIT*` branches in `getDeviceToOffload`.
   - New `taskFinished(task, success)` for feedback.
4. **`SampleMobileDeviceManager.java`:**
   - `reportToOrchestrator(task, true|false)` is called right after each of the 11 SimLogger outcome calls: 2 successes (`taskEnded`) and 9 failures.
   - `task.setAssociatedDatacenterId(nextHopId)` now also runs right after the decision.
5. **`SampleScenarioFactory.java`:** passes the number of phones to the orchestrator.

- **Check:** the package compiles, `java ... FadingBandit` prints "self-check passed", then V-5 to V-8.

### V-5: The old policies are unchanged by C-7

- **Run 1:** the 5 old policies at 200 phones with our config, compared against a scratch build. The scratch build is our source with only C-7's report lines and the early door line removed.
  - Command: `bash scripts/same.sh runs/V5_regress/old5_now runs/V5_regress/old5_noreport`.
  - Outcome: "compared 40 files, 0 differ".
- **Run 2:** compared with `runs/V4_d1_effect/after_200` (RANDOM, NETWORK_BASED). Outcome: 0 of 16 files differ.
- **Run 3:** the phone side with tutorial2's config. The phone lines are still identical to stock tutorial2 (V-3).
- **Note:** `V5_regress/t3cfg` and `t2cfg` do differ from V-2 and V-3. Those two baselines were run before the D1 fix (C-6), which changes the edge and cloud on purpose. So after C-6, our app no longer matches stock tutorial3 on tutorial3's rules. The difference is D1, as intended.

### V-6: The learners hear exactly what SimLogger records

- **Method:** a scratch copy of the orchestrator prints one line per report. Settings: 200 phones, our config, pilot seed.
- **Outcome:**

  | Policy | Successes heard after warm-up | SimLogger "done" | Failures heard after warm-up | SimLogger "failed" |
  |---|---|---|---|---|
  | FADING_BANDIT | 60,217 | 60,217 | 668 | 718 |
  | PLAIN_BANDIT | 60,372 | 60,372 | 515 | 519 |

- **The failure gap** is fully explained by F-13. The gaps are exactly 50 and 4, and those are the failures rejected at submit during warm-up (counted from the report time = creation time < 300 s).
- **Also:** the instrumented run gave the same results as the normal run (`diff`).
- **Tool trap:** the progress dots are printed without a newline, so a report line can start mid-line. The first count missed 83 such lines; counting with `grep -o` fixed it.

### F-12: Policies run in one batch did not get the same tasks

- **Cause:** the core seeds one random generator once per Java run (`SimUtils.java:38`), and every simulation draws its task and move seeds from it (`IdleActiveLoadGenerator.java:144`). MainApp never resets it between runs.
- **Consequence:** the 2nd, 3rd, … policy in a batch gets different tasks than the 1st, and it depends on how many random numbers the earlier runs used. At 200 phones, 5 policies in one batch got 58,225 to 65,092 tasks, up to 12% apart.
- **Effect:** this adds noise but no bias. It does, however, break the "same tasks for every policy" pairing we rely on.
- **Earlier runs that are still valid:**
  - R-1 and V-3 ran a single policy.
  - V-1, V-2 and V-4 compared runs with the same policy order.

### C-8: Restart the random numbers before every run

- **What:** in `phone_edge_cloud/MainApp.java`, one line before each run: `SimUtils.setSeed(SimUtils.getSeed())`.
- **Why:** F-12. With it, all policies at the same crowd size get exactly the same tasks and moves, whether they run in one batch or in separate runs.
- **Check:** V-7.

### V-7: The restart works and changes nothing else

- **Same tasks:** after C-8, all four rules at 200 phones count 61,036 tasks after warm-up. Policies with rejections during warm-up count exactly that many more (F-13): RANDOM +250, PLAIN_BANDIT +4, FADING_BANDIT +50.
- **First policy unchanged:** the first policy of each batch (RANDOM; PLAIN_BANDIT) is file-for-file identical to before C-8. So nothing draws random numbers before the first run, and every earlier single-run or first-run result stays valid.
- **Sanity:** UTILIZATION_BASED and EDGE_UTIL_HEURISTIC both send everything to the edge at 200 phones, and now give identical results (2.25 s, 0.83%).

### F-13: SimLogger counts warm-up rejections as real failures

- **Cause:** a task is marked "warm-up" only in `LogItem.taskStarted` (`SimLogger.java:1399-1406`). A task rejected when it is sent (no VM capacity, or upload bandwidth) never starts, so it keeps the default "not warm-up". It is then counted in the results.
- **Size:** up to about a fifth extra on rejection failures: 5 warm-up minutes against 25 counted minutes, if rejections happen at an even rate. Policies differ in how many of their failures are rejections, so this biases the comparison between policies.
  - Example: FADING_BANDIT at 200 phones. 50 of its 718 counted failures are warm-up rejections.
- **Fix:** one line in the core logger: decide warm-up when the task is created (`addLog`). The fix is not made yet; it is the user's decision, because it changes the platform's core.
- **Our learners:** they are not affected. They learn from every event during warm-up as well; warm-up only matters for the statistics.
- **Size at 1000 phones (V-8):**
  - Every run there has the same tasks: separate Java runs, same seed, each the first run.
  - MOBILE_UTIL_HEURISTIC rejects nothing, so its count (312,276) is the true number of tasks.
  - Each other policy's surplus over that count is its number of counted warm-up rejections.
  - Removing them lowers the failure rate by 0.3 to 4.0 points, unevenly:

  | Policy | Warm-up rejections counted | Failed as reported | Failed without them |
  |---|---|---|---|
  | FADING_BANDIT | 2,530 | 7.35% | 6.59% |
  | FADING_BANDIT_NO_FAIL | 15,999 | 22.12% | 18.11% |
  | PLAIN_BANDIT | 6,351 | 17.75% | 16.07% |
  | RANDOM | 13,857 | 31.17% | 28.10% |
  | UTILIZATION_BASED | 11,183 | 29.73% | 27.19% |

### V-8: First look at all policies (one pilot seed, h and F not tuned)

This is a **sanity check, not a result**: one seed (20261023), default h = 60 s and F = 4, our config, after C-6 to C-8.
- **Folders:**
  - 200 phones: `runs/V7_seed_reset/{old5,learners5}`;
  - 1000 phones: `runs/V8_rules_1000/*`, `runs/V6_learners_1000/*` and `runs/V4_d1_effect/after_1000` (RANDOM).
- **Same tasks for every policy:** at 1000 phones each policy ran in its own Java run.
- **Summary command:** `sh scripts/summary.sh <folders>`.
- **Service time is an average over successful tasks only.** Read it together with "failed": a policy that loses its slow tasks looks fast. RANDOM at 1000 phones is the clearest example.
- **Failure rates** are as reported, so they include F-13's error.

| Policy | 200 phones: failed | 200: service | 1000 phones: failed | 1000: service | 1000: phone / edge / cloud |
|---|---|---|---|---|---|
| RANDOM | 4.03% | 4.69 s | 31.17% | 5.97 s | 32 / 32 / 36% |
| MOBILE_UTIL_HEURISTIC | 0.23% | 7.48 s | 0.25% | 7.64 s | 75 / 25 / 0% |
| EDGE_UTIL_HEURISTIC | 0.83% | 2.25 s | 9.06% | 13.32 s | 28 / 72 / 0% |
| NETWORK_BASED | 1.31% | 3.74 s | 19.44% | 16.03 s | 0 / 83 / 17% |
| UTILIZATION_BASED | 0.83% | 2.25 s | 29.73% | 13.65 s | 0 / 69 / 31% |
| PLAIN_BANDIT | 0.85% | 3.08 s | 17.75% | 8.76 s | 48 / 45 / 7% |
| FADING_BANDIT | 1.18% | 3.14 s | 7.35% | 7.70 s | 26 / 61 / 13% |
| FADING_BANDIT_NO_FADE | 0.91% | 2.49 s | 7.71% | 9.24 s | 23 / 64 / 13% |
| FADING_BANDIT_NO_FAIL | 2.06% | 3.19 s | 22.12% | 6.82 s | 21 / 54 / 26% |
| FADING_BANDIT_NO_WIPE | 1.20% | 3.19 s | 6.38% | 7.48 s | 27 / 60 / 13% |

**What we can and cannot say yet:**
- **The code behaves sensibly.**
  - At 200 phones the edge is best, and the two all-edge rules win.
  - At 1000 phones the learners move away from the failing cloud (13% vs RANDOM's 36%).
  - Removing the failure cost (NO_FAIL) triples failures, so F does real work.
- **At 200 phones our learner is behind the all-edge rules** (3.14 s vs 2.25 s). Without fading it is closer (2.49 s). With nothing changing over time, fading only adds exploration.
- **At 1000 phones our learner fails less than PLAIN_BANDIT** (7.35% vs 17.75%), and also less than every edge or cloud rule.
- **MOBILE_UTIL_HEURISTIC is the strongest rival at 1000 phones**: almost no failures (0.25%) at about the same service time. Our phones are strong (4000 MIPS), and its "phone first" rule avoids the crowded network.
- **The unsure bonus (BETA = 1) may be too big** for our score scale. The scores are about 0.4-1.0. Worked example of the bonus:
  - an AR phone keeps about 29 faded notes when h = 60 s (0.33 tasks/s × 60 / ln 2);
  - for a mid-length task, a door with 3 of those notes gets √(0.5 · ln 29 / 3) ≈ 0.75, and a door with 20 gets ≈ 0.29.

  That would explain the steady 13-30% use of the worse doors. BETA is not a tuning knob in D-7; adding it would be a new decision.
- **Only one seed.** No difference here is tested yet; that needs the 10 seeds.
- **Cost:** one 1000-phone run took 19-29 min with 5 to 9 runs in parallel, against about 10 min with 4 in parallel (V-4). Running more in parallel slows each run down: the M4 has 4 performance and 6 efficiency cores.

### D-10: A standalone project, with the F-13 fix in its own copy of the core

- **Question (2026-10-24):** fixing F-13 means changing one line of the platform's core. Where should that change live?
- **User's choice:** a **separate project**, a new folder `term_project/sim_project/` that holds the core, the libraries, our app and its own build script. The fix goes into that copy of the core.
- **Why:**
  - The clone stays exactly the professor's code plus our untracked app folder, so it is still a clean baseline.
  - Every earlier run can still be made again on the clone (`SIM=`, C-11).
  - The fix touches only our copy, and every difference from the professor's files sits in one patch file.
  - The project builds and runs on its own, so it is ready to share or hand in.
- **Changes:** C-9 (the project), C-11 (`run.sh`), C-10 (the fix). Checks: V-9 (the copy changes nothing), V-10 (the fix changes only what it should).
- **Write-up:** `term_project/IMPLEMENTATION.md` explains every file and every algorithm in plain words.

### C-9: The standalone project `sim_project/`

- **Core:** `git archive 83969dd` of the 9 core packages (`cloud_server`, `core`, `edge_client`, `edge_orchestrator`, `edge_server`, `mobility`, `network`, `task_generator`, `utils`) and `LICENSE`. So the core is exactly the committed baseline, not the working tree.
- **Our app:** the 8 files of `applications/phone_edge_cloud`, copied from the clone's working tree (it is untracked, so it is not in the commit).
- **Libraries:** `cloudsim-7.0.0-alpha.jar`, `commons-math3-3.6.1.jar` and `colt.jar` from the same commit. Their SHA-256 fingerprints match the clone's `lib/SHA256SUMS`.
- **Left out on purpose:**
  - the other apps (sample_app1-6, tutorial1-3), since our app imports nothing from them;
  - the libraries only sample_app4 and sample_app5 use (weka, mtj, jFuzzyLogic);
  - the clone's scripts and configs (ours are in `term_project/config` and `term_project/scripts`).
- **`build.sh`:** deletes `bin/`, then compiles all 42 source files with JDK 21. It builds 51 classes.
- **`COPY_MANIFEST.sha256`:** SHA-256 fingerprints of all 46 copied files (42 sources, `LICENSE`, 3 libraries), taken right after copying. `shasum -a 256 -c COPY_MANIFEST.sha256` shows any later change. Now it reports only `utils/SimLogger.java` (C-10).
- **`ORIGIN_DIFFS.patch`:** a unified diff of each of our files against the professor's file it started from at `83969dd`. That is 8 file pairs, with 240 lines added and 44 removed:
  - `MainApp`, `SampleScenarioFactory`, `SampleEdgeOrchestrator`, `SampleMobileDeviceManager` and `SampleNetworkModel` against tutorial3;
  - `SampleMobileServerManager` against tutorial2;
  - `MultiArmedBanditHelper` against sample_app5;
  - `utils/SimLogger.java` against the core.

  `FadingBandit.java` is new, so it has no original and is not in the patch.
- **Check:** V-9.

### C-11: `run.sh` runs the standalone project

- **What:** in `scripts/run.sh`, the code folder is now `E=${SIM:-/Users/ayberkkarataban/CMPE583/term_project/sim_project}`, with comments.
- **Why:** from C-9 on, every run uses `sim_project`. `SIM=/Users/ayberkkarataban/CMPE583/EdgeCloudSim` reruns anything on the clone, as before C-9.
- **Numbering:** C-11 is listed here because V-9 needs it. C-10 was made after V-9.

### V-9: The standalone project gives the same results as the clone

- **Runs:** `runs/V9_new_project/{old5,learners5}`, 200 phones, seed 20261023, before C-10. The 5 rules ran in one batch and the 5 learners in another.
- **Compared with:** `runs/V7_seed_reset/{old5,learners5}`, the same configs run on the clone.
- **Result:** `same.sh` (it ignores line 7 of the summary file, which holds wall-clock times): **80 of 80 files identical**.
- **So:** the copy, the libraries and the build are equal to the clone. Every earlier result carries over to `sim_project`.

### C-10: Decide "warm-up" when a task is created (fixes F-13)

- **File:** `sim_project/src/edu/boun/edgecloudsim/utils/SimLogger.java`, in the `LogItem` constructor, line 1399, with a 2-line comment above it:

  ```java
  isInWarmUpPeriod = org.cloudbus.cloudsim.core.CloudSim.clock() < SimSettings.getInstance().getWarmUpPeriod();
  ```

- **Before:** only `taskStarted` set the flag. A task rejected before it started kept the default `false`, so it was counted even in minute 1.
- **Why nothing else changes:** a `LogItem` is created in `addLog` (`SampleMobileDeviceManager.java:375`), and `taskStarted` is called a few lines later (`:441`, `:446`), inside the same `submitTask` call and so at the same simulated time. It sets the same value again. Only tasks that never start get a different flag.
- **The clone is not changed** (D-10).
- **Check:** V-10.

### V-10: The warm-up fix changes only what it should

- **Runs:** `runs/V10_warmup_fix/{old5,learners5}`, the same configs and seed as V-9, after C-10. Each is compared with V-9.

| Policy | Tasks counted before → after | Failed before → after | Drop | Done | Service |
|---|---|---|---|---|---|
| RANDOM | 61,286 → 61,036 | 2,464 → 2,214 | 250 | 58,602, unchanged | 4.69 s, unchanged |
| MOBILE_UTIL_HEURISTIC | 61,036 → 61,036 | 138 → 138 | 0 | unchanged | unchanged |
| EDGE_UTIL_HEURISTIC | 61,036 → 61,036 | 505 → 505 | 0 | unchanged | unchanged |
| NETWORK_BASED | 61,036 → 61,036 | 800 → 800 | 0 | unchanged | unchanged |
| UTILIZATION_BASED | 61,036 → 61,036 | 505 → 505 | 0 | unchanged | unchanged |
| PLAIN_BANDIT | 61,040 → 61,036 | 519 → 515 | 4 | 60,372, unchanged | 3.08 s, unchanged |
| FADING_BANDIT | 61,086 → 61,036 | 718 → 668 | 50 | 60,217, unchanged | 3.14 s, unchanged |
| FADING_BANDIT_NO_FADE | 61,063 → 61,036 | 557 → 530 | 27 | 60,390, unchanged | 2.49 s, unchanged |
| FADING_BANDIT_NO_FAIL | 61,193 → 61,036 | 1,260 → 1,103 | 157 | 59,766, unchanged | 3.19 s, unchanged |
| FADING_BANDIT_NO_WIPE | 61,077 → 61,036 | 732 → 691 | 41 | 60,201, unchanged | 3.19 s, unchanged |

- **Every policy now counts the same 61,036 tasks.** That is the true number, the count of the 4 rules that reject nothing during warm-up.
- **Each drop equals that policy's warm-up rejections.** The drops for RANDOM, PLAIN_BANDIT and FADING_BANDIT (250, 4, 50) are the numbers already found in V-6 and V-7.
- **Done counts and service times are unchanged** for all 10 policies. The fix touches only failed tasks that never started.
- **Files identical:** the 4 rules with no warm-up rejections give byte-identical files (`same.sh`: 4 of 40 files differ in `old5`, all of them RANDOM's). In `learners5`, 13 of 40 differ: only the files of the learners and apps that had warm-up rejections.
- **Learners and logger now agree exactly:** the failures the learners heard after warm-up (V-6) equal SimLogger's counts, FADING_BANDIT 668 and PLAIN_BANDIT 515.
- **1000-phone check:** `runs/V10_warmup_fix/predict_1000/*`, the same configs and seed as `runs/V6_learners_1000/*`, after C-10. F-13's table predicted the new failure rates from the clone's runs alone. Both match exactly:

  | Policy | Tasks counted before → after | Failed before → after | Failed %: predicted | Failed %: measured | Done, service |
  |---|---|---|---|---|---|
  | FADING_BANDIT | 314,806 → 312,276 | 22,967 → 20,437 (−2,530) | 6.59% | 6.59% | 289,611 and 7.70 s, unchanged |
  | FADING_BANDIT_NO_FAIL | 328,275 → 312,276 | 72,255 → 56,256 (−15,999) | 18.11% | 18.11% | 254,429 and 6.82 s, unchanged |

  - Both now count 312,276 tasks, the same as MOBILE_UTIL_HEURISTIC, which rejects nothing.
  - The door shares move a little (FADING_BANDIT_NO_FAIL: cloud 25.9% → 22.4%), because `summary.sh` counts failed tasks in the shares, and the removed warm-up rejections were mostly cloud tasks.
  - So the fix behaves the same way at 1000 phones as at 200.

### D-11: The tuning plan and the phone range

Asked on 2026-10-24, after V-10. The options and costs were shown to the user, who chose them.

**Chosen by the user:**

| Question | Choice | Rejected options |
|---|---|---|
| D-11.1 Phone range | **100 to 1000 phones, step 100** (10 points) | 200-2000 step 200 (the tutorial range); 200-1400 step 200 |
| D-11.2 Trial values | **3 × 3 grid:** h = 30, 60, 120 s and F = 2, 4, 8, all 9 pairs | one value at a time (5 pairs); a 4 × 4 grid (16 pairs) |
| D-11.3 Picking the winner | **"Fast among safe":** keep the settings whose mean failure rate is at most 1 point above the lowest, then take the lowest mean service time | fewest failures first; show a table and let the user pick |
| D-11.4 Unsure bonus | **Also tune BETA:** 0.25, 0.5 and 1. For fairness, the professor's bandit gets its BETA tuned the same way | keep BETA = 1 (D-7.2) |

**Why these:**
- **Phone range (F-10):** the cloud works at 200 phones and mostly fails at 1000, *[Corrected in C-35, 2026-12-04: measured with RANDOM (F-10). In the final runs only RANDOM (81.5%) and UTILIZATION_BASED (75.3%) lose most of their cloud tasks at 1000 phones; see the F-10 note.]* so 100-1000 shows that change in small steps. Above 1000 the story repeats (phone first is the only safe door), and the cost grows with about the square of the phone count:

  | Range | Main experiment (7 policies × 10 seeds) | Ablation | Tuning (9 pairs) | Wall time, 5 in parallel |
  |---|---|---|---|---|
  | 100-1000 | 67-75 CPU-h | 11-12 | 10 | 18-19 h |
  | 200-1400 | 109-113 | 23-24 | 21-22 | 31-32 h |
  | 200-2000 | 299-355 | 47-58 | 42-52 | 78-93 h |

  One run is estimated as 1000 s × (phones / 1000)^e, with e between 2 and 2.4, from the timed runs (about 15 s at 200 phones and 650-1750 s at 1000).
- **BETA:** V-8 suggested the bonus is large for our score scale. This replaces D-7.2's fixed BETA = 1. Tuning only our learner would favour it, so both learners get the same three BETA values.

**Picked by Claude, to fit the user's choices** (the user may change them):
- **Tuning phone counts:** 200, 600 and 1000, a light, a middle and a heavy point of the new range.
- **Pilot seeds:** 20261023 (already used in R-1 and V-1 to V-11), 1155279005 and 1959278633.
- **Final seeds, drawn now so they can never overlap the pilot seeds:** 245858420, 617280462, 1497152357, 304403160, 1215800529, 1375532850, 1299745596, 630657802, 418159930, 1656111506.
  - Both lists come from `python3 -c "import random; random.seed(583); print(random.sample(range(1, 2**31), 12))"`: the first 2 are pilots, the other 10 are final.
  - Spread-out seeds are used because the core's generator is `java.util.Random` (`SimUtils.java:38`), whose first numbers are related for neighbouring seeds.
- **The tuning runs use the same 30/5 minutes as the final runs,** so the tuned values fit the final setting.
- **Means for the rule:** each setting's mean failure rate and mean service time over its 9 runs (3 phone counts × 3 pilot seeds), all weighted equally. Failure rate = failed / (done + failed), as in `summary.sh`.
- **Ablation phone counts:** D-7 planned 400, 1200 and 2000, which are now outside the range. They become 200, 600 and 1000.

**Size:** 27 settings for FADING_BANDIT (3 h × 3 F × 3 BETA) and 3 for PLAIN_BANDIT (3 BETA), each run 9 times, so **270 runs** (R-2).

### C-12: BETA can be set with `-Dlearner.beta`

- **Files** (in `sim_project/.../phone_edge_cloud/` only):
  - `FadingBandit.java:15` and `MultiArmedBanditHelper.java:12`: `BETA` is now read from `-Dlearner.beta`, with default 1. It is package-visible so that the orchestrator can print it.
  - `SampleEdgeOrchestrator.java:98` and `:102`: the "Learner …" line in `run.log` now includes `BETA=`.
- **Why:** D-11.4.
- **Check:** V-11. The default is the old value, so every earlier result still holds.

### C-13: Phone range 100 to 1000, step 100

- **File:** `term_project/config/default_config.properties` lines 16-18: `min_number_of_mobile_devices` 200 → 100, `max_number_of_mobile_devices` 2000 → 1000, `mobile_device_counter_size` 200 → 100. `CONFIG.md` line 20 is updated to match.
- **Why:** D-11.1.

### C-14: `run.sh` passes extra Java options

- **What:** `scripts/run.sh` adds `${JOPTS:-}` to the Java command, e.g. `JOPTS="-Dlearner.h=30 -Dlearner.F=2 -Dlearner.beta=0.5"`.
- **Why:** each tuning run needs its own h, F and BETA. With `JOPTS` unset, the command is the same as before.

### V-11: The BETA setting changes nothing unless it is used

- **Runs:** `runs/V11_beta_setting/{default,beta1,beta025}`, the 5 learners at 200 phones, seed 20261023, after C-12 and C-14. The config is the same as `runs/V10_warmup_fix/learners5`.
- **No option:** 40 of 40 files are identical to V-10.
- **`-Dlearner.beta=1`:** 40 of 40 files are identical to V-10.
- **`-Dlearner.beta=0.25`:** 25 of 40 files differ, so the setting reaches both learners. For example, FADING_BANDIT moves from 1.10% failed and 3.14 s to 1.03% and 2.90 s. This is one seed, so it is not a result.
- **`run.log`** prints the BETA each learner actually used.
- **`FadingBandit` self-check:** still passes.

### C-15: Tuning scripts `tune.sh` and `pick.py`

- **`scripts/tune.sh <folder> <runs in parallel>`:**
  - It makes one run folder per setting, phone count and pilot seed: `<folder>/<setting>/n<phones>_s<seed>/`, for example `FADING_BANDIT_h30_F2_b0.25/n1000_s20261023`.
  - Each folder holds our config, set to one phone count and one policy.
  - It runs the 1000-phone runs first, so the long runs do not end up last.
  - It skips runs whose results already exist, so it can be started again after a stop.
  - Each finished run writes its exit code to `done.txt`.
- **`scripts/pick.py <folder>`:**
  - It prints, for each learner, every setting's mean failure rate and service time, overall and per phone count, and marks the D-11.3 winner.
  - **Guard:** it stops with an error if a run's `run.log` does not show the h, F and BETA its folder name says.
- **A bug in the first launch, fixed:**
  - In `tune.sh`, `shift 2` removed the seed **and the first Java option**: in `sh -c`, the folder is `$0`, not `$1`.
  - Seen in the first minutes of `run.log`: PLAIN_BANDIT printed BETA=1.0 instead of 0.25, and FADING_BANDIT printed h=60 instead of 30.
  - The runs were stopped before any of them finished, the folder was deleted, and `shift 2` became `shift`. A dry test with `echo` showed all options arriving. After relaunch, every `run.log` shows the folder's own settings.
  - The guard in `pick.py` was added because of this bug.

### R-2: The tuning runs

- **Folder:** `runs/T1_tuning/`. Command: `caffeinate -i bash scripts/tune.sh runs/T1_tuning 7` (`caffeinate` keeps the Mac awake).
- **Inputs:** D-11, with code after C-12 and config after C-13.
- **Started:** 2026-10-24 15:07. **Finished:** 2026-10-25 00:26, so 9.3 h of wall time, against the 6-8 h estimate.
- **Outcome:** all 270 runs ended with exit code 0. `pick.py`'s settings guard passed on every run.
- **Full table:** `runs/T1_tuning/pick_output.txt` (from `python3 scripts/pick.py runs/T1_tuning`).

**What the D-11.3 rule picks:**

| Learner | Winner | Mean failed | Mean service | Lowest mean failed (any setting) | Safe settings |
|---|---|---|---|---|---|
| PLAIN_BANDIT | BETA = 0.25 | 5.28% | 5.03 s | 5.18% (BETA = 0.5) | 3 of 3 |
| FADING_BANDIT | h = 60 s, F = 4, BETA = 0.25 | 3.15% | 4.97 s | 2.55% (h = 120, F = 8, BETA = 0.25) | 17 of 27 |

**What each knob of our learner does** (the mean over the 9 settings that share the value):

| Knob | Values: mean failed / mean service |
|---|---|
| h | 30 s: 3.83% / 5.08 s; 60 s: 3.64% / 4.99 s; 120 s: 3.67% / 5.01 s |
| F | 2: 5.12% / 4.92 s; 4: 3.29% / 5.07 s; 8: 2.73% / 5.09 s |
| BETA | 0.25: 3.61% / 4.97 s; 0.5: 3.69% / 5.02 s; 1: 3.84% / 5.09 s |

- **F is the strong knob.** A bigger F means fewer lost tasks and a little more waiting. All 9 settings with F = 2 fall outside the safe limit. They lose 10.9-12.6% of tasks at 1000 phones, against 5.1-6.9% with F = 4 or 8.
- **h and BETA matter little.** Their means move by at most 0.23 points and 0.12 s.
- **The winner's lead is small.** Among the 17 safe settings, mean service runs from 4.97 to 5.15 s.
  - Against the runner-up (h = 60, F = 8, BETA = 0.25), run by run on the same seed: the winner is 0.06-0.23 s faster at 1000 phones but loses 1.4-1.6 points more tasks. At 200 and 600 phones they are within 0.04 s and 0.16 points.
- **BETA wins at the lowest value tried, for both learners.** The best BETA may lie below 0.25. Its effect is small, though: for our learner, the run-by-run gap between BETA 0.25 and 0.5 is at most 0.14 s, with mixed sign.
- **Pilot comparison of the two winners** (not a result: pilot seeds, 3 runs per point). Our learner minus the plain bandit:
  - at 1000 phones: −0.6 to −0.8 s and −5.9 to −8.0 failure points;
  - at 600 phones: +0.5 to +0.6 s and +0.2 to +0.5 points;
  - at 200 phones: about equal.
- **Cost, measured with 7 in parallel:** the mean run took 60 s at 200 phones, 685 s at 600 and 1863 s at 1000, so the time grows with about the square of the phone count.
  - That is about 1.9 times D-11's single-run estimate at 1000 phones, because 7 parallel runs share 4 fast cores.
  - New estimate for the main experiment (7 policies × 10 final seeds × 100-1000 phones): about 20 h of wall time. The ablation (3 variants × 10 seeds × 200, 600, 1000) adds about 3 h.
- **Not frozen yet:** freezing the values is the next decision (Pending).

### C-16: `make_patch.sh` remakes `ORIGIN_DIFFS.patch`

- **What:** new `sim_project/make_patch.sh`. It diffs our 8 changed files against their originals at `83969dd`, the same pairs as in C-9. Command: `bash make_patch.sh > ORIGIN_DIFFS.patch`.
- **Why:** C-12 changed two of the copied files, so the patch had to be made again. A script makes it the same way every time.
- **Check:** the new patch was compared with the old one.
  - The only real changes are C-12's BETA lines, now 242 lines added and 45 removed.
  - In a few places `diff` lined up identical `}` lines differently from the first version. That changes no code.

### D-12: Try BETA = 0.1 before freezing

- **Question (2026-10-25):** R-2's winners both use BETA = 0.25, the lowest value tried, so the best BETA may lie lower. Freeze now, or first try a lower BETA?
- **User's choice (2026-10-26):** "First try BETA below 0.25 (e.g. 0.1) for both learners, then apply the same rule."
- **What that means:**
  - BETA = 0.1 is added for every setting: 9 h × F pairs for FADING_BANDIT and 1 for PLAIN_BANDIT, so 10 settings × 9 runs = **90 runs** (R-3).
  - The pilot seeds, phone counts, code and config are the same as in R-2.
  - The D-11.3 rule is then applied to all 4 BETA values (0.1, 0.25, 0.5, 1) together.
- **Rejected:** freezing R-2's winners now.
- **Not added:** BETA = 0, which means no unsure bonus at all. The user named 0.1.

### C-17: `tune.sh` gets BETA = 0.1

- **What:** in `scripts/tune.sh`, the BETA list `0.25 0.5 1` became `0.1 0.25 0.5 1`. Nothing else changed.
- **Why:** D-12. Run again on the same folder, the script skips R-2's 270 finished runs and makes only the 90 new ones.
- **Check:**
  - SHA-256 fingerprints of R-2's 810 config files, taken before the relaunch, all still match after it, even though the script copied the configs again. The fingerprints are kept in `runs/T1_tuning/r2_configs_before_r3.sha256`. Check with `shasum -c` inside that folder.
  - The job list has 360 lines, and only the 10 new settings started.
  - Every new `run.log` shows `BETA=0.1` with its own h and F.
  - The compiled code is the build of 2026-10-24 15:02, the same one R-2 used.

### R-3: Tuning runs for BETA = 0.1

- **Folder:** `runs/T1_tuning/*_b0.1/`, next to R-2's runs, so that `pick.py` sees all 4 BETA values at once.
- **Command:** `caffeinate -i bash scripts/tune.sh runs/T1_tuning 7`.
- **Started:** 2026-10-26 16:42. **Finished:** 2026-10-26 20:15, so 3.6 h.
- **Outcome:** all 90 runs ended with exit code 0. `pick.py`'s settings guard passed on all 360 runs.
- **Full table:** `runs/T1_tuning/pick_output_r3.txt`. R-2's table stays in `pick_output.txt`.

**What the D-11.3 rule picks over all 4 BETA values:**

| Learner | Winner | Mean failed | Mean service | R-2's winner, for comparison |
|---|---|---|---|---|
| PLAIN_BANDIT | BETA = 0.1 | 5.21% | 4.94 s | BETA = 0.25: 5.28%, 5.03 s |
| FADING_BANDIT | h = 60 s, F = 4, BETA = 0.1 | 3.09% | 4.94 s | h = 60, F = 4, BETA = 0.25: 3.15%, 4.97 s |

- **h and F of the winner are unchanged.** Only BETA moved down again.
- **BETA wins at the lowest value tried again, for both learners.** Mean over the 9 h × F settings of our learner:

  | BETA | Mean failed | Mean service |
  |---|---|---|
  | 1 | 3.84% | 5.086 s |
  | 0.5 | 3.69% | 5.024 s |
  | 0.25 | 3.61% | 4.970 s |
  | 0.1 | 3.55% | 4.917 s |

  Each step down gains about 0.05 s (about 1%) and 0.06-0.15 failure points. The trend is steady and has not levelled off, so BETA = 0 (no unsure bonus at all) might be better still.
- **Where the gain comes from,** our winner run by run, BETA 0.1 minus 0.25:
  - at 200 and 600 phones: −0.11 to −0.13 s, and up to −0.17 failure points;
  - at 1000 phones: +0.11 to +0.22 s.

  So a smaller bonus helps light and middle crowds and costs a little in the heavy crowd, where conditions change more and trying other doors pays off.
- **Pilot comparison of the two new winners** (not a result). Our learner minus the plain bandit:
  - 1000 phones: −0.4 to −0.8 s and −6.8 to −7.0 failure points;
  - 600 phones: +0.35 to +0.54 s, and −0.3 to +0.7 points;
  - 200 phones: −0.01 to +0.08 s and +0.2 to +0.3 points.
- **Cost:** with 7 in parallel, the mean run took 56 s at 200 phones, 667 s at 600 and 2240 s at 1000.
- **Not frozen yet:** freezing BETA = 0.1, or first trying BETA = 0, is the user's decision (Pending).

### D-13: The tuned values are frozen

- **User's choice (2026-10-27):** "Freeze the tuned values: our learner h = 60, F = 4, BETA = 0.1; the professor's bandit BETA = 0.1."
- **Frozen values:**

  | Learner | h | F | BETA |
  |---|---|---|---|
  | FADING_BANDIT, and its 3 ablation variants | 60 s | 4 | 0.1 |
  | PLAIN_BANDIT | — | — | 0.1 |

- **Where they come from:** the D-11.3 rule ("fast among safe") applied to all 360 tuning runs of R-2 and R-3.
- **Rejected:** first trying BETA = 0, one more round of 90 runs, about 3.5 h. Expected gain: at most 1-2% in service time. It would have shown whether the unsure bonus helps at all.
- **Known limitation, carried into the presentation:** BETA is frozen at the lowest value tried, and lower values kept being slightly better (R-3). BETA = 0 is untested.
- **From here on:** no final seed has been used yet. Every final and ablation run uses these values (C-18).

### C-18: The frozen values become the code defaults

- **Files** (in `sim_project/.../phone_edge_cloud/` only):
  - `FadingBandit.java:15`: the BETA default 1 → 0.1;
  - `MultiArmedBanditHelper.java:12`: the BETA default 1 → 0.1.

  Their comments now say the value is frozen (D-13). The h and F defaults (`SampleEdgeOrchestrator.java:93-94`) were already 60 and 4, so they are unchanged.
- **Why:** a final run with no options then uses the frozen values, so a forgotten option cannot slip in. `run.log` still prints the values each run used.
- **Older runs:** runs made before C-18 used BETA = 1 by default. To redo one with the current code, add `JOPTS=-Dlearner.beta=1`. Old policies (the 5 rules) do not use BETA, so they are unaffected.
- **Other updates:** `ORIGIN_DIFFS.patch` was remade with `make_patch.sh`; the only change is these two lines. `IMPLEMENTATION.md` was updated.
- **Check:** the `FadingBandit` self-check passes, and V-12.

### V-12: With no options, the code now runs the frozen values

- **Runs:** `runs/V12_frozen_defaults/*`, after C-18, **with no Java options at all**:
  - FADING_BANDIT and PLAIN_BANDIT;
  - 200 and 600 phones;
  - pilot seed 20261023;
  - each with the config of the matching tuning run.
- **Compared with:** the tuning runs that were given these values explicitly: `runs/T1_tuning/FADING_BANDIT_h60_F4_b0.1/n{200,600}_s20261023` and `runs/T1_tuning/PLAIN_BANDIT_b0.1/n{200,600}_s20261023`.
- **Result:** all 4 pairs are identical (`same.sh`: 8 of 8 files each, 0 differ). Every `run.log` prints `h=60.0 s, F=4.0, BETA=0.1` (ours) or `BETA=0.1` (PLAIN_BANDIT).
- **So:** the code defaults are the frozen values (D-13), and final runs need no learner options.

### D-14: The final experiment plan and the evaluation criteria

- **Asked on 2026-10-27, before any final run.** The user asked for a plan for all remaining runs, with notes and logging focused on explainability and on the certainty of the environment. The plan was approved by the user. The full plain-language version is in `EXPERIMENT.md`, written before the first final run.
- **The user also said: "stop before the final runs".** Everything up to the launch is prepared and checked. These wait for the user's go-ahead:
  - the Java pin;
  - the read-only freeze;
  - the launch itself.

**Chosen by the user:**

| Question | Choice | Rejected options |
|---|---|---|
| D-14.1 "Certainty of the environment" | **Both:** (a) prove the software and machine setup is fixed and repeatable; (b) prove every scenario number is explained and checked | (a) only; (b) only |
| D-14.2 Main evaluation criteria | **Failed % and service time, always side by side.** Extra measures: door shares, failure reasons, network delays, per-app results | failed % first; one combined score |
| D-14.3 Statistics | **Mean ± 95% CI over the 10 seeds, plus a paired Wilcoxon signed-rank test** of ours vs each rival at each phone count | CI only; mean and spread only |
| D-14.4 Ablation phone counts | **All 10 (100-1000)**, so the ablation lines can go on the same graphs | 200, 600 and 1000. This replaces D-11's "picked by Claude" ablation counts |

**Picked by Claude, part of the approved plan:**
- **Runs:** 7 main policies + 3 ablation versions, × 10 phone counts × 10 final seeds = **1000 runs**.
  - Each run is its own Java program (one policy, one phone count, one seed), so nothing can leak between runs.
  - Order: seed by seed, the largest phone count first; 7 in parallel.
  - No learner options are passed: the frozen defaults apply (C-18).
- **Statistics details:**
  - CI = mean ± 2.262 × sd ÷ √10;
  - the exact two-sided Wilcoxon test over all 2^10 sign patterns, with zero differences dropped and tied ranks averaged;
  - Holm correction over the 6 rivals at each phone count and measure, and over the 3 ablation versions;
  - each test is reported with the median difference and the number of seeds where ours was better.
- **Failed %** = failed ÷ (done + failed), as in `summary.sh`. **Service time** = SimLogger's mean over successful tasks.
- **Excluded:** orchestrator overhead, because it is wall-clock time and so not repeatable.
- **Environment (a):**
  - SHA-256 fingerprints of the sources, classes, libraries, config, scripts and the JDK files, taken before and after the runs; they must be equal;
  - `brew pin openjdk@21` during the runs (it is not pinned today);
  - code, libraries, config and scripts read-only during the runs;
  - 3 golden reruns before the runs and 10 random reruns after, all byte-identical;
  - a `meta.txt` in every run folder.
- **Scenario (b):** automatic checks of the config values, the expected task count (±3%), the same workload per (phone count, seed), the door rules of each fixed rule, and the bookkeeping. `EXPERIMENT.md` §5 and §7 have the pass rules.
- **Plots:** they need matplotlib, which is not installed. They are a separate later step, and downloading packages needs the user's OK at that time. Tables and statistics use the Python standard library only.

**Log entries this plan will make:** C-19, C-20, V-13, R-4, V-14, V-15, R-5.

### C-19: The base config lists our 7 policies

- **File:** `term_project/config/default_config.properties`, line 41: `orchestrator_policies` changed from tutorial2's `RANDOM,MOBILE_UTIL_HEURISTIC,EDGE_UTIL_HEURISTIC` to `RANDOM,MOBILE_UTIL_HEURISTIC,EDGE_UTIL_HEURISTIC,NETWORK_BASED,UTILIZATION_BASED,PLAIN_BANDIT,FADING_BANDIT`. `CONFIG.md` §1 is updated to match.
- **Why:** so that the base config says what the study runs (D-5).
- **Effect on runs:** none. `final.sh`, like `tune.sh`, writes one policy into each run folder's own copy.

### F-14: The overall task count moves with the random app mix, not with errors

- **Found on 2026-10-27,** while testing `check_runs.py` (C-20) on `runs/T1_tuning`. D-14 planned this check: the number of counted tasks must be within ±3% of phones × 1500 s × 0.2067 tasks/s. The tuning runs were −1.6% to +4.7% off. The worst case was 200 phones, pilot seed 1959278633: +4.7% for all 27 settings, since every setting there faces the same tasks.
- **Why, from the task generator** (`IdleActiveLoadGenerator.java:76-136`):
  - Each phone draws its app at random: AR 30%, Health 30%, Infotainment 40% (lines 81-98). With 200 phones, the actual mix is rarely exactly 60/60/80 phones.
  - The apps make very different numbers of tasks per phone in the 1500 counted seconds: AR 500, Health 333.3, Infotainment 150.
  - So a few extra AR phones push the total up by several percent. From the app table, the mix alone gives a standard deviation of about 47% ÷ √phones: 4.7% at 100 phones, 3.3% at 200 and 1.5% at 1000. So with nothing wrong, about half of the seeds would break ±3% at 100 phones, and about one in three at 200. At 200 that is just what the pilot seeds showed: 1 of 3.
- **A better test removes the mix:** divide each app's task count by what one phone of that app makes. This gives the number of phones on each app, and the three must add up to the phone count. On the tuning runs this sum is +0.07% to +0.49% from the phone count, at every (phone count, seed).
- **The remaining small gap is explained too:**
  - Active and idle periods have fixed lengths, and a phone's first active period starts at a random time between 10 s and 10 s + active (lines 107-110).
  - AR (60 s cycle) and Infotainment (60 s cycle) fit the 1500 s window exactly, 25 cycles.
  - Health (90 s cycle) does not, and its start times cover only the first 60 s of the cycle. Computed exactly, a Health phone is active 1004.2 s of the window instead of 1000 s: +0.42%, or +0.13% over all phones.
  - The rest is the randomness of task arrivals (Poisson). Its standard deviation for this test is √(Σ share ÷ tasks per phone ÷ phones), which is 0.46% at 200 phones.
- **So:** the scenario makes exactly the tasks it should. The ±3% rule was too tight for few phones. It is replaced, before any final run, by the per-app test (C-20). This changes one pass rule of D-14. It was proposed by Claude and **accepted by the user on 2026-10-27**: "Accept the per-app task-count check (F-14) in place of the ±3% rule." The user also said: "Still do not launch the final runs."

### C-20: Four scripts for the final runs

No simulator file changes. `sim_project/make_patch.sh`, run into a scratch file, gives a file identical to `ORIGIN_DIFFS.patch` (242 lines added, 45 removed, as after C-16).

| File | What it does |
|---|---|
| `scripts/env_manifest.sh <prefix>` | Writes `<prefix>.sha256`: the SHA-256 fingerprint of every file in `sim_project`, `config` and `scripts`, and of every file of the real Java folder behind `/opt/homebrew/opt/openjdk@21`. The list is sorted, so two environments are the same exactly when their lists are identical. Also writes `<prefix>.txt`: Java, macOS, kernel, machine, pinned formulae, in words |
| `scripts/final.sh <folder> <parallel>` | The final runs (D-14): 10 policies × 10 phone counts × 10 final seeds, one Java run each, no learner options. **Refuses to start** unless `<folder>/ENVIRONMENT_before.sha256` exists and today's environment matches it file for file. Order: seed by seed (D-11 order), 1000 phones down to 100. Each run gets its own config copy (only the phone count and policy lines changed), and a `meta.txt` with policy, phones, seed, the Java line, the environment fingerprint, start, end and exit code. Runs with results are skipped, so the same command resumes after a stop. `done.txt` logs each finished run |
| `scripts/check_runs.py <folder> [--final]` | Every check of `EXPERIMENT.md` §5 and §7. Prints PASS or FAIL per check and exits with 1 on any FAIL. `--final` also requires all 1000 runs, each with a `meta.txt`, and one Java line and one fingerprint across them |
| `scripts/analyze.py <folder>` | The statistics of D-14, standard library only. Writes `<folder>/analysis/summary.csv` (every measure per setting and phone count: mean, sd, 95% CI with t for the number of seeds), `tests.csv` (exact Wilcoxon of FADING_BANDIT against each rival, Holm over the 6 rivals or the 3 ablation versions, median difference, seeds where ours was better) and `report.txt` (the same as tables). `--self-test` checks the test, the CI and Holm on known answers |

- **Measures in `analyze.py`:**
  - main: failed % (failed ÷ (done + failed)) and service time;
  - extra: processing time, network delay, shares sent to phone, edge and cloud, each failure reason as % of tasks, WLAN, MAN, WAN and GSM delays, and failed % and service time per app.
- **Task count check, changed against D-14 (F-14):**
  - the per-app test is a pass/fail check: the phones counted from each app's tasks must add up to the phone count;
  - the allowed gap is 3 standard deviations of the task arrival randomness plus 0.5%, so ±2.4% at 100 phones, ±1.9% at 200 and ±1.1% at 1000;
  - the overall count against phones × 310 is printed, as information only.
- **Why:** D-14 asked for these tools. `EXPERIMENT.md` §5 and §7 are updated to match.
- **Check:** V-13.

### V-13 (part 1): Dry pre-flight, before the go-ahead

Made on 2026-10-27 in `runs/V13_preflight/`. No final seed is used, nothing is pinned or made read-only, and `runs/F1_final` does not exist yet.

| Check | Result |
|---|---|
| Environment record | `ENVIRONMENT_dry.{txt,sha256}`: 435 files (101 in `sim_project`, 322 Java, 12 config and scripts). The list's own SHA-256 is `0f16e583…dc2d528`. Java 21.0.13.0.2 (Homebrew build of 2026-10-22), not pinned. MacBook Air M4 (Mac16,12), macOS 26.5.1. It takes 1.3 s |
| Learner self-check | "FadingBandit self-check passed" (`fadingbandit_selfcheck.txt`) |
| Golden reruns, pilot seed 20261023, 200 phones (`golden/`, `golden_compare.txt`) | V-12's FADING_BANDIT: 8 of 8 files identical. V-12's PLAIN_BANDIT: 8 of 8. V-10's `old5` (the 5 rules): 40 of 40. Wall time 25 s, 25 s and 54 s |
| `check_runs.py` on `runs/T1_tuning` | 360 runs: every check PASS. The per-app task count is +0.07% to +0.49% off (allowed ±1.1% to ±1.9%) |
| `check_runs.py` can fail | A scratch copy of one run with one number raised by 10% (Infotainment done count): 2 FAILs, both pointing at the changed file ("edge + cloud + phone = all", and "209.2 phones" for 200). Exit code 1 |
| `analyze.py --self-test` | passed: R's paired example W+ = 40, p = 0.0390625; all 10 on one side p = 2/1024; a tie case counted by hand; the CI of 1..10; Holm on [0.01, 0.04, 0.03] = [0.03, 0.06, 0.06] |
| `analyze.py` on real runs | A scratch folder linking 3 tuning settings. Hand recount with `awk` of FADING_BANDIT h = 60, F = 4, BETA = 0.1 at 1000 phones (3 seeds): failed % mean 6.64262, half-width 0.878312 (t = 4.303 for 3 seeds), service 7.96791 s. Identical to `summary.csv` |
| `final.sh` refuses without a fingerprint list | prints what to run first, exit 1, creates nothing |
| `final.sh` refuses when the environment differs | a list with one extra line: prints that line, exit 1, no run folder made |
| `final.sh` job list | Checked with a scratch copy that has the guard and the run step removed: 1000 jobs, all different. Seeds in D-11 order, 1000 phones down to 100. Each config differs from the base in exactly the 3 lines. The XML files are identical, and nothing ran |
| `ORIGIN_DIFFS.patch` | still current (C-20) |

- **A slip, corrected:** my first golden-rerun command split its folder list the bash way, but the shell was zsh. So it ran nothing, copied nothing, and created only 3 empty, misnamed folders inside `runs/V13_preflight/golden/`. They were deleted, and the reruns were made again under bash. No reference folder was touched.
- **Part 2, at the go-ahead,** before the launch:
  1. `scripts/env_manifest.sh runs/F1_final/ENVIRONMENT_before`;
  2. the simulator and Java lines of that list must equal those of `ENVIRONMENT_dry.sha256`, so that these golden reruns count. Config and scripts lines may differ: the scripts were edited after the dry record. Command: `diff <(grep -v -E '  (config|scripts)/' runs/V13_preflight/ENVIRONMENT_dry.sha256) <(grep -v -E '  (config|scripts)/' runs/F1_final/ENVIRONMENT_before.sha256)`;
  3. `brew pin openjdk@21`;
  4. `chmod -R a-w` on `sim_project/{src,bin,lib}`, `config` and `scripts`;
  5. a test that saving a file fails.

### V-13 (part 2): The environment is recorded and frozen

- **The user said on 2026-10-27: "go until 5"**, which means steps 1 to 4 of the part 2 list, and not step 5, the launch. Done at 09:28-09:31.

| Step | Command | Result |
|---|---|---|
| 1. Record | `sh scripts/env_manifest.sh runs/F1_final/ENVIRONMENT_before` | 435 files. The list's own SHA-256 is `dd36e83b7ec136426f9da6c872149c847768eba99da52faca250f33b19f05a79`. Java 21.0.13.0.2. At this moment nothing was pinned yet (`ENVIRONMENT_before.txt` says so) |
| 2. Same as the dry record? | the `diff` in part 1 | Simulator and Java: 423 of 423 lines identical to `ENVIRONMENT_dry.sha256`. So part 1's golden reruns were made in the final environment. Config and scripts: only `scripts/check_runs.py` differs. It was edited after the dry record (C-20's per-app limit) |
| 3. Pin Java | `brew pin openjdk@21` | `brew list --pinned` shows `openjdk@21`. A `brew upgrade` now skips it |
| 4. Read-only | `chmod -R a-w sim_project/src sim_project/bin sim_project/lib config scripts` | 143 items, 0 still writable. Saving refused for a config file, `FadingBandit.java`, `final.sh` and `colt.jar`, and creating a file in `scripts/` was refused too |

- **The freeze changed nothing that counts:** a new record, `runs/F1_final/ENVIRONMENT_frozen.{txt,sha256}`, is identical file for file to `ENVIRONMENT_before.sha256`. Pinning and read-only change no file's content. `ENVIRONMENT_frozen.txt` shows the pin.
- **Self-check** after the freeze: "FadingBandit self-check passed".
- **To undo after the runs** (V-14):
  - the permissions before the freeze are in `runs/F1_final/permissions_before.txt`: 106 files at 644 and 37 folders at 755; *[Corrected in C-36, 2026-12-04: the 37 items at 755 are 35 folders and 2 scripts, `scripts/run.sh` and `scripts/same.sh` (checked in `permissions_before.txt`).]*
  - restore them with `while read m f; do chmod "$m" "$f"; done < runs/F1_final/permissions_before.txt`;
  - then `brew unpin openjdk@21`.
- **Not done:** the launch (R-4). It waits for the user.

### R-4: The final runs

- **Go-ahead from the user, 2026-10-27:** "Go: launch the final runs (step 5, R-4) with caffeinate -i bash scripts/final.sh runs/F1_final 7, in the background. Log the start in R-4."
- **Launched:** 2026-10-27 10:11:26, from Claude Code as a background job: `caffeinate -i bash scripts/final.sh runs/F1_final 7`. Its console output goes to `runs/F1_final/console.log`, which also gets the end time and exit code.
- **Before the launch:**
  - no Java program was running;
  - 68 GB of disk were free;
  - `openjdk@21` was pinned;
  - `runs/F1_final` held only the records of V-13 part 2.
- **Power:** at the launch the Mac was **on battery (86%, about 9 h left)**. The user was warned that the runs need a charger.
- **The guard passed:** `final.sh` wrote a fresh record, `runs/F1_final/.environment_now.sha256`. It is identical to `ENVIRONMENT_before.sha256` (SHA-256 `dd36e83b…`). So nothing changed between the freeze (09:31) and the launch.
- **Jobs:** `runs/F1_final/jobs.txt` has 1000 lines. Order: seed by seed (D-11 order), 1000 phones down to 100.
- **First 7 runs, checked at launch:**
  - seed 245858420, 1000 phones;
  - RANDOM, MOBILE_UTIL_HEURISTIC, EDGE_UTIL_HEURISTIC, NETWORK_BASED, UTILIZATION_BASED, PLAIN_BANDIT and FADING_BANDIT;
  - `run.log` shows `h=60.0 s, F=4.0, BETA=0.1` for FADING_BANDIT and `BETA=0.1` for PLAIN_BANDIT.
- **Expected end:** after 26-30 h, so around 2026-10-28 12:00-16:00, if the machine stays awake and powered.
- **Progress:** `grep -c . runs/F1_final/done.txt` counts the finished runs. `grep -vc ' exit=0 ' runs/F1_final/done.txt` counts the failed ones.
- **If the runs stop:** the same command continues; finished runs are skipped. Every stop and restart is logged here, with its time and reason.
- **Stop 1, 2026-10-27 10:29:36 (the user's request):**
  - **Why:** the user said "so stop and we will resume later". The Mac was on battery, which fell from 86% to 75% in the first 16 minutes, so it would have run out within about 2 hours.
  - **How:** the background job was stopped from Claude Code. By 10:29:40, no Java program, `final.sh`, `xargs` or `caffeinate` was left running. The stop is also noted in `console.log`.
  - **Finished: 1 run.** RANDOM, 1000 phones, seed 245858420 (10:11:32-10:27:31, exit 0, 8 result files). `check_runs.py`, run on this one run through a scratch link, gives every check PASS. The per-app task count is +0.30% off (allowed ±1.11%). Failed 28.01%, service time 5.92 s, doors 33.2 / 33.5 / 33.3%.
  - **Interrupted: 7 runs,** all at 1000 phones and seed 245858420: EDGE_UTIL_HEURISTIC, MOBILE_UTIL_HEURISTIC, NETWORK_BASED, UTILIZATION_BASED, PLAIN_BANDIT, FADING_BANDIT and FADING_BANDIT_NO_FADE.
    - Each has an empty `out/`, a partial `run.log` and no `meta.txt`.
    - Since each has no result file, the resume makes it again from the start. `run.sh` overwrites `run.log` and `time.txt`, so nothing was deleted or moved.
    - A stopped run cannot leave half results behind: SimLogger writes the result files only at the end of a run.
  - **Not started: 992 runs.** Their folders hold only their config copies.
  - `done.txt` has only the finished run. The stopped workers wrote no false "failed" lines.
  - **The freeze stays on during the pause:** Java is pinned and the files are read-only. So the resume's guard can check the environment against the same `ENVIRONMENT_before`.
  - **To resume:**
    1. plug in the charger;
    2. run the same command: `caffeinate -i bash scripts/final.sh runs/F1_final 7`;
    3. log the restart here.
- **Restart 1, 2026-10-27 13:24:31 (the user said "continue"):**
  - **Before:**
    - the Mac was on the charger (AC power, battery at 71% and charging);
    - no Java program was running;
    - Java was still pinned, and 0 files were writable;
    - 67 GB were free.
  - **Command:** the same one, `caffeinate -i bash scripts/final.sh runs/F1_final 7`, as a background job from Claude Code. `console.log` notes the restart.
  - **The guard passed:** the new `.environment_now.sha256` is identical to `ENVIRONMENT_before.sha256`. So nothing changed during the pause.
  - **Resume behaved as designed:**
    - the finished RANDOM run was skipped: its `run.log` is untouched since 10:27:31;
    - the 7 interrupted runs started again from the start at 13:24:35-36, with new `run.log` files;
    - the learners print the frozen values, and FADING_BANDIT_NO_FADE prints `h=Infinity`, as it should.
  - **Expected end:** after about 26-30 h, so around 2026-10-28 15:30-19:30, if the Mac stays on power and awake. With the lid closed it sleeps and the runs pause.
- **New estimate, 2026-10-27 18:10 (the estimate above was too early):**
  - **Data:** 103 runs had finished since the restart.
  - **Fitted run time:** a power 2.05 of the phone count, so the square rule holds. A 1000-phone run takes about 2775 s with 7 at once, not the 1300-2100 s of R-2/R-3. *[Corrected in C-36, 2026-12-04: the 2775 s is a value from the fitted curve, not a measured mean. The tuning runs at 1000 phones took a mean of 1863 s (R-2) and 2240 s (R-3), and 1430-2935 s run by run (`runs/T1_tuning/*/n1000_*/time.txt`, "real"), so "1300-2100 s" is wrong at both ends.]*
  - **Why slower:** in the afternoon other apps (an Arc tab, ChatGPT, Claude, macOS downloads) used about 4 of the 10 cores, so each Java run got about 2/3 of a core.
  - **Result:** about 36 h of running time left, which ends around 2026-10-29 06:00 without pauses.
- **Pause 1, 2026-10-27 18:21:55 (the user said "freeze for now then we will continue at night"):**
  - **How:** `pkill -STOP -x java` froze only the 7 Java runs, all 7 now in state `T` with 0% CPU.
    - `xargs`, the worker shells, `run.sh` and `caffeinate` were not touched. They just wait for their Java run.
    - Nothing was killed, so no run is lost or started over. `console.log` notes the pause.
  - **State at the pause:** 107 runs finished, 0 failed. Seed 245858420 is complete (all 100 runs).
    - Corrected on 2026-10-28: this line first said 104. That was the count at 18:10, not at the pause.
    - 3 more runs had finished before 18:21:55: MOBILE_UTIL_HEURISTIC and EDGE_UTIL_HEURISTIC (18:12) and FADING_BANDIT (18:18), all at 1000 phones and seed 617280462.
  - **Frozen mid-run (seed 617280462):**
    - FADING_BANDIT_NO_FADE, _NO_FAIL and _NO_WIPE at 1000 phones;
    - RANDOM, MOBILE_UTIL_HEURISTIC, EDGE_UTIL_HEURISTIC and NETWORK_BASED at 900 phones.
  - **Effect on results: none.** The simulator counts simulated time, not clock time.
    - Only the wall-clock records of these 7 runs include the pause: `start`/`end` in `meta.txt` and the elapsed time in `time.txt`. *[Half wrong: `meta.txt` includes the pause, but the "real" time in `time.txt` stops at the freeze, so it is too low for these runs. Found in C-26.]*
    - Neither is used in the analysis: orchestrator overhead is excluded, D-14.
  - **To continue:** `pkill -CONT -x java`.
- **Continue 1, 2026-10-28 01:03:49:**
  - **The user's request:** "start the runs and do as much as you can until 7.30 then freeze again".
  - **Before:** the 7 frozen runs were still in state `T`. The Mac was on AC power with the battery at 92%. `caffeinate -i` from the original job was still running.
  - **Done:** `pkill -CONT -x java`. 3 s later all 7 were running again at 95-98% CPU each, from the point where they were frozen.
  - `console.log` notes the continue.
- **Pause 2 timer, set 2026-10-28 01:04 (background job from Claude Code):**
  - **When:** it checks the wall clock every 20 s. So even if the Mac sleeps, it freezes at the first check after 2026-10-28 07:30:00, not later by the sleep time.
  - **What:** it runs `pkill -STOP -x java` every second for 15 s. The repeat also freezes a run that `xargs` starts in the gap after another one ends.
  - **Record:** it notes "pause 2" in `console.log`.
  - **Continue afterwards:** `pkill -CONT -x java` again.
  - The outcome is logged below when it fires.
- **Pause 2, 2026-10-28 07:30:07 (the timer above):**
  - **Done:** the timer ended with exit 0. At 07:30:34 all 7 Java runs were in state `T` with 0% CPU. `console.log` notes the pause.
  - **Overnight (01:03:49-07:30:07, 6.4 h):** 203 runs finished, 0 failed. In total that is 310 of 1000, 0 failed.
    - Seeds 617280462 and 1497152357 are now complete. So 3 seeds of 10 are complete.
    - Measured by work (the square of the phone count, as fitted above), 32.5% is done.
  - **Pace:** about 3.2% of the work per hour overnight, against about 2.3% per hour on the afternoon of 10-27, when other apps were busy.
    - About 67.5% is left, so about 21 h of running at the night pace, or about 29 h at the afternoon pace.
  - **Frozen mid-run (seed 304403160):**
    - FADING_BANDIT_NO_WIPE at 1000 phones;
    - MOBILE_UTIL_HEURISTIC, EDGE_UTIL_HEURISTIC, NETWORK_BASED, UTILIZATION_BASED, PLAIN_BANDIT and FADING_BANDIT at 900 phones.
  - The Mac was on AC power, battery 100%.
  - **To continue:** `pkill -CONT -x java`.
- **Stop 2, not planned, some time after 2026-10-28 07:30:07:**
  - **What happened:** the Claude Code session that ran the job ended. When it ended, the whole job ended with it: `final.sh`, `xargs`, the worker shells, `caffeinate` and the 7 frozen Java runs.
  - **Found on 2026-10-29 00:43:** no Java run and no `final.sh` was left. The exact end time is not known.
  - **Lost:** only the 7 frozen runs of Pause 2.
    - Each has an empty `out/`, a `run.log` last written 07:29:43-07:30:05, and no `meta.txt`.
    - So they start over, as after Stop 1.
  - **Kept:** `done.txt` has 310 lines, all `exit=0`. The killed workers wrote no false lines.
  - **Lesson:** a frozen run lives only as long as the session that started it. A pause that must survive closing Claude has to be a full stop instead.
- **Restart 2, 2026-10-29 00:44:00 (the user said "continue until 9 am"):**
  - **Before:**
    - Java was still pinned;
    - the Mac was on AC power with the battery at 100%;
    - 61 GB were free.
  - **Writable files:** a check found 5 writable files in `sim_project`: `make_patch.sh`, `LICENSE`, `ORIGIN_DIFFS.patch`, `COPY_MANIFEST.sha256` and `build.sh`.
    - These sit at the top of `sim_project`, outside the read-only set (`src`, `bin`, `lib`, `config`, `scripts`), so they were never made read-only.
    - None changed after `ENVIRONMENT_before`, and the guard covers their content anyway.
  - **Command:** the same, `caffeinate -i bash scripts/final.sh runs/F1_final 7`, as a background job from Claude Code. `console.log` notes "restart 2".
  - **The guard passed:** `.environment_now.sha256` is identical to `ENVIRONMENT_before.sha256`.
  - **Resume behaved as designed:**
    - the 7 lost runs started again at 00:44, with new `run.log` files;
    - finished runs were skipped. For example, `FADING_BANDIT_NO_FADE/n1000_s304403160/run.log` is untouched since 07:27:53;
    - the learners print `BETA=0.1` and `h=60.0 s, F=4.0, BETA=0.1`.
  - **Other load:** another job of the user (a Rust/npm job under its own `caffeinate`) was using about 1 core. That only slows the runs; results do not change.
- **Pause 3 timer, set 2026-10-29 00:45 (background job from Claude Code, same as the Pause 2 timer):** at the first 20-s check after 2026-10-29 09:00:00 it runs `pkill -STOP -x java` every second for 15 s and notes "pause 3" in `console.log`. The outcome is logged below when it fires.
- **Pause 3, 2026-10-29 09:00:18 (the timer above):**
  - **Done:** the timer ended with exit 0. At 09:00:45 all 7 Java runs were in state `T` with 0% CPU.
    - `final.sh`, `xargs` and `caffeinate` are still alive, waiting.
    - `console.log` notes the pause.
  - **Overnight (00:44:00-09:00:18, 8.3 h):** 213 runs finished, 0 failed. In total that is 523 of 1000, 0 failed.
    - Seeds 304403160 and 1215800529 are now complete. So 5 seeds of 10 are complete.
    - Seed 1375532850 has 23 of 100.
    - Measured by work (the square of the phone count), 55.2% is done.
  - **Pace:** about 2.7% of the work per hour. That is a bit below the 3.2% per hour of the night before: 7 runs started over (Stop 2), and the user's other job used about 1 core.
    - About 44.8% is left, so about 14-19 h of running.
  - **Frozen mid-run (seed 1375532850, all at 800 phones):** NETWORK_BASED, UTILIZATION_BASED, PLAIN_BANDIT, FADING_BANDIT, FADING_BANDIT_NO_FADE, _NO_FAIL and _NO_WIPE.
  - The Mac was on AC power, battery 100%.
  - **To continue:** `pkill -CONT -x java`. This works only while this Claude session lives (see Stop 2).
- **Continue 2, 2026-10-30 00:54:11 (the user said "continue until 9 am"):**
  - **Before:** this time the session had stayed open. `final.sh`, `xargs` and `caffeinate` were alive, and the 7 frozen runs were still in state `T`, 15-16 h after they started. `done.txt` still had 523 lines, 0 failed. The Mac was on AC power, battery 100%.
  - **Done:** `pkill -CONT -x java`. 3 s later all 7 ran again at 96-99% CPU, from the point where they were frozen. So nothing was lost this time.
  - `console.log` notes "continue 2".
- **Pause 4 timer, set 2026-10-30 00:54 (background job from Claude Code, same as the Pause 2 and 3 timers):** at the first 20-s check after 2026-10-30 09:00:00 it runs `pkill -STOP -x java` every second for 15 s and notes "pause 4" in `console.log`. The outcome is logged below when it fires.
- **Pause 4, 2026-10-30 09:00:01 (the timer above):**
  - **Done:** the timer ended with exit 0. At 09:00:27 all 7 Java runs were in state `T` with 0% CPU.
    - `final.sh`, `xargs` and `caffeinate` are still alive, waiting.
    - `console.log` notes the pause.
  - **Overnight (00:54:11-09:00:01, 8.1 h):** 221 runs finished, 0 failed. In total that is 744 of 1000, 0 failed.
    - Seeds 1375532850 and 1299745596 are now complete. So 7 seeds of 10 are complete.
    - Seed 630657802 has 44 of 100.
    - Measured by work (the square of the phone count), 78.0% is done.
  - **Pace:** about 2.8% of the work per hour. About 22% is left, so about 7-10 h of running.
  - **Frozen mid-run (seed 630657802):**
    - UTILIZATION_BASED, PLAIN_BANDIT, FADING_BANDIT, FADING_BANDIT_NO_FADE, _NO_FAIL and _NO_WIPE at 600 phones;
    - RANDOM at 500 phones.
  - The Mac was on AC power, battery 100%.
  - **To continue:** `pkill -CONT -x java`. This works only while this Claude session lives (see Stop 2).
- **Stop 3, not planned, some time after 2026-10-30 09:00:01:**
  - **What happened:** the Claude Code session ended again, and the job ended with it, as in Stop 2.
  - **Found on 2026-11-05 00:58:**
    - no Java run, `final.sh` or `xargs` was left;
    - the user's `pkill -CONT -x java` in the terminal therefore found nothing to continue;
    - `done.txt` still had 744 lines, all `exit=0`.
  - **Lost:** only the 7 frozen runs of Pause 4. Each has an empty `out/`, a `run.log` last written 08:59:54-09:00:01 on 10-30, and no `meta.txt`.
- **Restart 3, 2026-11-05 00:58:52 (the user said "start for the night"):**
  - **Before:**
    - Java was still pinned;
    - 0 writable files in the read-only set;
    - 66 GB were free.
  - **The Mac was on battery:** 45% and discharging.
    - Under full load it may last about an hour (Stop 1: 86% to 75% in 16 min).
    - Then macOS puts it to sleep, which pauses the runs as a closed lid does. They continue once it is charged and awake.
    - The user was told to plug in the charger.
  - **Command:** the same, `caffeinate -i bash scripts/final.sh runs/F1_final 7`, as a background job from Claude Code. `console.log` notes "restart 3". No freeze timer was set: the user asked only to start for the night.
  - **The guard passed:** `.environment_now.sha256` is identical to `ENVIRONMENT_before.sha256`.
  - **Resume behaved as designed:**
    - the 7 lost runs started again at 00:58;
    - finished runs were skipped. For example, `EDGE_UTIL_HEURISTIC/n600_s630657802/run.log` is untouched since 10-30 08:56:52;
    - the learners print `BETA=0.1`, `h=60.0 s, F=4.0, BETA=0.1` and, for FADING_BANDIT_NO_FADE, `h=Infinity`.
  - **Left:** about 22% of the work, so about 7-10 h of running on power.
- **End, 2026-11-05 08:05:11:**
  - **Finish:** `final.sh` printed "all runs finished: 1000 recorded, 0 failed" and ended with exit 0. `caffeinate` ended with it.
  - **Restart 3 alone** (00:58:52-08:05:11, 7.1 h): 256 runs finished. The Mac was on the charger by the end, battery at 100%.
  - **Quick count (not yet the V-14 checks):**
    - `done.txt` has 1000 lines for 1000 different runs, all `exit=0`;
    - all 1000 run folders have a `*_ALL_APPS_GENERIC.log` and a `meta.txt`;
    - each of the 10 seeds has 100 runs;
    - no Java run is left.
  - **Stops and restarts in R-4:**
    - Stop 1 (battery);
    - Pauses 1-4 (`SIGSTOP`, at the user's request or by timers the user asked for);
    - Stops 2 and 3, when the Claude Code session ended.
  - **Work lost to stops:** each stop cost only the 7 runs that were in progress. Those were rerun from the start, so every result comes from one whole, uninterrupted simulation. *[True for the killed runs only: 14 runs were frozen by `SIGSTOP` (Pause 1 and Pause 3) and continued later. Found in C-26.]*
  - **Freeze:** still on (Java pinned, files read-only) until V-14.

### V-14: After-run checks on the 1000 final runs

- **The user's go-ahead (2026-11-05):** "Start V-14".
- **Environment after the runs = environment before, PASS:**
  - **Command:** `sh scripts/env_manifest.sh runs/F1_final/ENVIRONMENT_after`, run at 2026-11-05 10:24:32.
  - **Result:** `ENVIRONMENT_after.sha256` (435 files) is byte-for-byte identical to `ENVIRONMENT_before.sha256`. Its SHA-256 is the same: `dd36e83b7ec136426f9da6c872149c847768eba99da52faca250f33b19f05a79`.
  - **Meaning:** no source, class, library, config, script or Java file changed between the launch and the end.
  - **Differences in `ENVIRONMENT_*.txt`:** only the date, the file name, and "pinned: openjdk@21". The pin was set after `ENVIRONMENT_before` was written; see V-13 part 2 and `ENVIRONMENT_frozen`.
- **Result checks:** `python3 scripts/check_runs.py runs/F1_final --final`. The output is saved as `runs/F1_final/check_runs_final.txt`.
  - It checked 1000 runs. 13 checks PASS, 2 FAIL (exit 1). *[Miscounted: `check_runs_final.txt` has 14 checks, 12 PASS and 2 FAIL. Corrected in C-25.]*
  - **PASS:**
    - base config as documented;
    - 8 result files per run;
    - `meta.txt` matches the folder, exit 0;
    - one Java and one fingerprint for all runs;
    - `run.log` shows the folder's seed, policy and phones;
    - each run uses the base config;
    - edge + cloud + phone = all;
    - failure reasons add up;
    - phone path has no network;
    - tasks per app add up to the phone count. The worst case is -0.79% / +1.13% at 100 phones, within ±2.44%, and every phone count is inside its limit;
    - learner values as intended;
    - all 1000 final runs present.
  - **The 2 FAILs were examined.** Both come from how EdgeCloudSim's `SimLogger` files unfinished tasks at the end of a run. Neither is a wrong run or a different workload. The check rules (C-20) were stricter than what the result files mean.
- **FAIL 1, "door rules hold":** 200 problems. They are all 100 NETWORK_BASED runs and all 100 UTILIZATION_BASED runs: each shows tasks on the phone line.
  - **What they are:** every one of these tasks is **unfinished**. On the phone line both policies have 0 done and 0 failed in all 200 runs. The unfinished count is 1-411 per run, at most 0.195% of all tasks.
  - **Why:**
    - at the end of a run, `SimLogger.java:715-725` files each unfinished task by its `vmType`;
    - a task that is still uploading was never given a VM, so its `vmType` keeps Java's default value 0;
    - 0 is `MOBILE_VM`, the first value of `VM_TYPES` (`SimSettings.java:49-56`);
    - so a task stuck in the network is filed under "phone".
  - **Known since F-9.** It is listed in IMPLEMENTATION.md section 7. The code is the same in the original EdgeCloudSim clone.
  - **So the door rules do hold for every task that reached a door:** NETWORK_BASED and UTILIZATION_BASED never processed or failed a task on the phone. The C-20 rule should have counted only done + failed.
- **FAIL 2, "same workload for every policy":** 2 problems, both PLAIN_BANDIT at 1000 phones.
  - Seed 245858420: 310241 tasks, while the other 9 settings have 310240.
  - Seed 1215800529: 309558, while the other 9 have 309557.
  - **Where:** in both cases the extra task is in AUGMENTED_REALITY (150843 vs 150842, and 151863 vs 151862). The other apps are equal.
  - **Why:**
    - `recordLog` (`SimLogger.java:1100-1104`) skips every warm-up task, that is, every task created in the first 5 minutes, when it finishes or fails;
    - the end-of-run loop over unfinished tasks (`SimLogger.java:715-725`) has no such skip;
    - so a warm-up task that is **still unfinished at the end** (minute 30) is counted, but only in that run;
    - every policy gets the same tasks with the same warm-up flags (C-10), so this is the only way one setting can count more.
  - **Meaning:** in these 2 runs PLAIN_BANDIT left one warm-up AR task unfinished for more than 25 minutes. The 9 other settings finished or failed that task, so they did not count it.
  - **Same in the original:** the original EdgeCloudSim has the same loop.
  - **The workload is the same:** every setting still gets the same tasks. Only the count of unfinished tasks differs.
- **Proof of FAIL 2, 2026-11-05 10:29-10:52 (the user said "Prove FAIL 2 first"):**
  - **Folder:** `runs/V14_fail2_proof/`.
  - **Copy:** `sim_diag/` is a copy of `sim_project/src` and `lib`, identical (`diff -r`), plus one change, saved as `diag.patch` (27 lines). The change is in `SimLogger`'s end-of-run loop over unfinished tasks only:
    - it prints each **warm-up** task still unfinished at the end, with its status and `LogItem.toString` (task, phone, datacenter, host, VM, `vmType`, app, start time);
    - it then prints how many there were, out of all unfinished tasks.
  - **The copy only prints,** so it changes nothing that is counted. It was built with the same pinned Java (`build.sh`, 51 classes).
    - The real `sim_project` was not touched. Its `bin` still matches `ENVIRONMENT_before`.
  - **Runs:** `SIM=sim_diag sh scripts/run.sh` on 4 runs, in parallel, each with the config files copied from its `F1_final` folder:
    - PLAIN_BANDIT, 1000 phones, seeds 245858420 and 1215800529 (the 2 FAILs);
    - FADING_BANDIT, same phones and seeds, as controls.
    - All exit 0. The learners print the frozen values.
  - **Check 1, the print changes nothing: PASS.** `scripts/same.sh` against each `F1_final` run gives "compared 8 files, 0 differ" for all 4 runs (line 7 of ALL_APPS, the wall clock, ignored as always).
  - **Check 2, the extra task is a warm-up task left unfinished: PASS.**
    - **PLAIN_BANDIT, seed 245858420:** prints "1 of 1724 unfinished". 1724 is the unfinished count in its result file. The task:
      - task 8264, phone 1, an AR task (`taskType` 0);
      - created at 56.8 s, so in the warm-up (< 300 s);
      - status PROCESSING on a **cloud** VM (`vmType` 2, datacenter 1000, host 14, VM 112), still processing at 1800 s;
      - so it was on that cloud VM for about 29 minutes.
    - **PLAIN_BANDIT, seed 1215800529:** prints "1 of 1865 unfinished". The task:
      - task 40592, phone 727, AR;
      - created at 219.8 s;
      - PROCESSING on cloud VM 115 (host 14).
  - **Check 3, the controls: PASS.** FADING_BANDIT prints "0 of 2199" and "0 of 2375" warm-up tasks unfinished at the end.
  - **Conclusion:**
    - PLAIN_BANDIT's +1 is exactly one warm-up AR task, which it sent to an overloaded cloud VM (see F-10) and which was still processing when the run ended;
    - the end-of-run loop counts it, but `recordLog` would have skipped it;
    - the other settings finished or failed that task, so they did not count it;
    - FAIL 2 is bookkeeping, as explained above, not a different workload.
- **Effect on the results: none on the main measures.**
  - **Failed % and service time:** they use only done and failed tasks after warm-up (D-14), and these two effects touch only unfinished tasks.
  - **The door shares in `analyze.py`** ("sent to phone/edge/cloud %") divide by done + failed + unfinished.
    - So NETWORK_BASED and UTILIZATION_BASED would show up to 0.195% "sent to phone", which is really stuck in the network.
    - The extra PLAIN_BANDIT task changes a share by 1 in 310,000.
    - This is to be decided at R-5: report the shares over done + failed, or footnote them.
- **Not changed:** `check_runs.py` is unchanged. It is still frozen, and changing a pre-set check after seeing the results would hide what happened. The 2 FAILs stay on record, with the reasons above. Whether to accept them is the user's decision.
- **The user's decision, 2026-11-05 (after the proof of FAIL 2):** "Accept, go V-15".
  - Both FAILs are accepted as explained bookkeeping effects of `SimLogger`, not as wrong runs.
  - The 1000 final runs count as valid results. `check_runs.py` stays as it is.
- **Freeze:** still on. In the D-14 plan the freeze is undone only after the reruns (V-15), so that V-15 runs in the same frozen environment.

### V-15: 10 random final runs, rerun, give identical results

- **The user's go-ahead (2026-11-05):** "Accept, go V-15".
- **Folder:** `runs/V15_reruns/`. It is separate, so nothing in `runs/F1_final/` was overwritten.
- **Environment first:** `sh scripts/env_manifest.sh runs/V15_reruns/ENVIRONMENT_v15` gives a fingerprint list identical to `ENVIRONMENT_before.sha256`. So the reruns used the same frozen environment as the final runs.
- **The draw (fixed seed, so anyone can repeat it):**
  - **Method:** `random.Random(20261105).sample(runs, 10)`. `runs` is the list of the 600 final runs with 600 phones or fewer, sorted by (policy, phones, seed). The draw seed is the date of the draw. The exact script and the result are in `draw.txt`.
  - **Drawn:**
    - FADING_BANDIT_NO_FADE at 200/304403160, 400/630657802, 600/617280462 and 600/630657802;
    - FADING_BANDIT at 500/245858420;
    - PLAIN_BANDIT at 100/245858420, 200/617280462 and 500/1375532850;
    - MOBILE_UTIL_HEURISTIC at 100/630657802 and 300/245858420.
  - The draw was kept as it came out, with no redraw. A redraw would be choosing.
- **Runs:** each drawn run got its own folder, with the 3 config files copied from its `F1_final` folder.
  - Each ran as `sh scripts/run.sh phone_edge_cloud <folder> <seed>` from the real, frozen `sim_project`, 7 at a time with `xargs -P 7`, from 11:25:01 to 11:32:24.
  - All 10 exited with 0. The learners print the frozen values: `BETA=0.1`, `h=60.0 s, F=4.0, BETA=0.1`, and `h=Infinity` for FADING_BANDIT_NO_FADE.
- **Comparison:** `scripts/same.sh runs/F1_final/<policy>/n<N>_s<seed> runs/V15_reruns/<policy>_n<N>_s<seed>` for each run, saved in `compare.txt`.
  - **Result: 10 of 10 identical, 80 of 80 result files.** Line 7 of ALL_APPS (wall clock and decision time, never repeatable; D-14) is ignored, as always.
- **Meaning:** a final result is fully set by its seed and the frozen environment. Running it again gives the same numbers to the last digit.
  - This also confirms that the pauses (`SIGSTOP`) and restarts in R-4 changed no result. *[Overstated: the 10 reruns include one restarted run (NO_FADE, 600 phones, seed 630657802) but none of the 14 runs frozen by `SIGSTOP`, which are all at 800-1000 phones. So restarts were checked, freezes were not. Found in C-26.]*
  - The proof of FAIL 2 in V-14 adds 4 more identical runs at 1000 phones.
- **Freeze:** still on. In the D-14 plan the next step is to undo it (permissions back from `permissions_before.txt`, `brew unpin openjdk@21`). It waits for the user's go-ahead.

### C-21: The freeze is undone

- **The user's go-ahead (2026-11-05):** "Undo the freeze".
- **Before:** the 143 items in `runs/F1_final/permissions_before.txt` were read-only: 106 files at 444 and 37 folders or scripts at 555. Java (`openjdk@21`) was pinned.
- **Done:**
  1. `while read m f; do chmod "$m" "$f"; done < runs/F1_final/permissions_before.txt`, the restore command written down in V-13 part 2;
  2. `brew unpin openjdk@21`.
- **Checked:**
  - **Permissions:** all 143 items again have exactly the mode in `permissions_before.txt` (106 at 644, 37 at 755). Java is no longer pinned: `brew list --pinned` is empty.
  - **Contents:** `sh scripts/env_manifest.sh runs/F1_final/ENVIRONMENT_unfrozen` gives a fingerprint list identical to `ENVIRONMENT_before.sha256` (435 files). So the undo changed permissions only, not one byte of content.
- **From now on:** code, config and scripts can be edited again, and Homebrew may upgrade Java.
  - Any such change comes after all final runs, V-14 and V-15. It must be logged.
  - A new run would then need its own environment record. `final.sh` would refuse to add runs to `runs/F1_final`, because its guard compares against `ENVIRONMENT_before`.

### R-5: Analysis of the final runs (tables and tests)

- **The user's go-ahead (2026-11-05):** "Start R-5".
- **Commands:**
  - `python3 scripts/analyze.py --self-test`: "self-test passed";
  - `python3 scripts/analyze.py runs/F1_final`: 1000 runs, 10 settings, 10 phone counts, 10 seeds.
  - `analyze.py` is unchanged since C-20, and its statistics are exactly those fixed in D-14.
- **Output, in `runs/F1_final/analysis/`:**
  - `summary.csv`: every measure, with mean, sd and 95% CI, per setting and phone count;
  - `tests.csv`: 180 tests;
  - `report.txt`: the same as readable tables.
- **Hand recount, FADING_BANDIT at 1000 phones: PASS.**
  - **Method:** a separate `awk` line, not `analyze.py`, read line 2 of the 10 `ALL_APPS` files. Failed % = failed / (done + failed) and service time = field 5, both per seed. Then mean, sd and 2.262 × sd / √10.
  - **Failed %:** mean 5.9039, sd 0.4211, half-width 0.3012. `summary.csv`: 5.90393, 0.421134, 0.30124.
  - **Service time:** 7.8121 s, sd 0.2665, half-width 0.1907. `summary.csv`: 7.81209, 0.266548, 0.190663.
  - The two agree to the last printed digit.
- **Test p-values checked by hand:**
  - With 10 seeds, the smallest possible two-sided Wilcoxon p is 2/1024 = 0.00195. It happens when all 10 seeds agree on the direction.
  - Holm over 6 rivals: 6 × 0.00195 = 0.0117, which prints as `0.012`. Over 3 for the ablation: 0.0059, which prints as `0.006`.
  - These match the report. So `0.012*` (or `0.006*`) means "every one of the 10 seeds agrees". *[Not always true: 4 tests break this rule. Corrected in C-25.]*
- **How to read service time:** it is the average over **successful** tasks only (D-14). So a policy that fails many tasks can look fast. For example, RANDOM fails 27-28% at 900-1000 phones and has a low average there.
- **What the results show** (failed % and service time side by side; "better/worse" means Holm p < 0.05):

| Rival | Failed %: FADING_BANDIT is... | Service time: FADING_BANDIT is... |
|---|---|---|
| RANDOM | better at all 10 phone counts | better 100-800; worse 900-1000 (RANDOM fails 27-28% there) |
| MOBILE_UTIL_HEURISTIC | worse at all 10: it fails only 0.17-0.27%, keeping about 76% of tasks on the phone | better 100-900, by 4.9 to 1.0 s; worse at 1000 by 0.33 s *[median; the mean gap is 0.24 s, C-25]* |
| EDGE_UTIL_HEURISTIC | worse 100-500; tie at 600; better 700-1000 | worse 100-500; better 600-1000 |
| NETWORK_BASED | better 100-300; tie at 400; worse 500-600; tie at 700; better 800-1000 | better 100-400; worse 500-700; tie at 800; better 900-1000 |
| UTILIZATION_BASED | worse 100-500; tie at 600; better 700-1000 | worse 100-500; better 600-1000 |
| PLAIN_BANDIT | worse 100-600 (by 0.17-0.67 points); tie at 700; better 800-1000 (by 4.2-6.9 points) *[Corrected in C-36, 2026-12-04: both ranges are medians of the 10 seed differences (`tests.csv`, ours minus PLAIN: +0.1710 to +0.6646 and -4.149 to -6.929 points, which round to 0.17-0.66 and 4.1-6.9, not 0.67 and 4.2). The mean gaps are 0.16-0.69 and 4.0-6.8 points (`summary.csv`). As C-25 point 5 says, a slide should say which one it shows.]* | better at 100; tie at 200; worse 300-700; better 800-1000 |

  - **In one line:** FADING_BANDIT is strongest under heavy load (800-1000 phones). There it beats every rival on both measures, except MOBILE_UTIL on failed % (all loads), and RANDOM and MOBILE_UTIL on service time at the top loads. At light load, simple edge-first rules and PLAIN_BANDIT are better. *[Overstated: at 800 phones ours does not beat NETWORK_BASED on service time (no significant difference), and "strongest" has no defined meaning when the two measures disagree. MOBILE_UTIL is better on both measures at 1000. Incomplete at light load. Corrected in C-25.]*
  - **EDGE_UTIL and UTILIZATION_BASED are identical up to 600 phones.** At light load both always choose the edge, so their fallbacks (the phone or the cloud) are never used. They split from 700 phones on.
- **Ablation** (FADING_BANDIT against its versions; Holm over 3):
  - **NO_FADE (never forgets):** *[Corrected in C-35, 2026-12-04: NO_FADE turns off only the fading (h = infinity). The wipe at each new place stays on (`SampleEdgeOrchestrator.java:92-96`), so it never fades old notes, but it does clear its edge and cloud notes at each new place (V-16, finding D).]* ours is worse at 100-500 on both measures, and better from 700-800 on. Fading pays off under heavy load. *[Ranges made exact in C-25.]*
  - **NO_FAIL (does not count failures):** ours has a much lower failed % at every load, for example 5.9% against 12.1% at 1000 phones. NO_FAIL has a shorter service time from 800 phones on, because it fails more tasks and averages over the rest. *[Corrected in C-36, 2026-12-04: "because" was not tested. NO_FAIL fails about twice as many tasks there, and only successful tasks are timed (C-25 point 7).]* *[Ours has the shorter service time at 100-700; C-25.]*
  - **NO_WIPE (no reset when the phone moves to a new place):** it is about equal to ours at 100-300. *[At 100 phones ours is slightly better on failed %; C-25.]* From 400 phones on, ours is **worse** on both measures: 0.05-0.59 points of failed % and 0.03-0.22 s of service time. *[Corrected in C-36, 2026-12-04: these are medians of the 10 seed differences (`tests.csv`). The mean gaps are 0.04-0.55 points and 0.03-0.25 s (`summary.csv`). As C-25 point 5 says, a slide should say which one it shows.]*
    - So in this scenario the wipe part of the algorithm costs a little instead of helping.
    - This is reported as found. The algorithm is not changed after the final runs: that would be tuning to the test data. It can only be a note for future work.
- **Door shares: a choice for the user.** `analyze.py` divides the "sent to phone/edge/cloud %" shares by done + failed + **unfinished**. Unfinished tasks that are still uploading are filed under "phone" (V-14, F-9), so NETWORK_BASED, UTILIZATION_BASED and EDGE_UTIL show 0.008-0.119% "phone". *[Corrected in C-36, 2026-12-04: the range is 0.008-0.154% (the highest is NETWORK_BASED at 100 phones), and for EDGE_UTIL this "phone" share comes only from unfinished tasks up to 600 phones. At 700 phones 1 of its 10 runs really uses the phone (0.053% at 700 after C-22), and from 800 phones all 10 do. Read from `runs/F1_final/analysis_C20/summary.csv` (before C-22) and `runs/F1_final/analysis/summary.csv` (after C-22: the 0.053%).]* Dividing by done + failed instead gives exactly 0.000% there. It moves every other share by less than 0.26 points (checked at 100, 600 and 1000 phones for the 7 main policies).
  - **Option A:** keep `analyze.py` as it is and footnote the shares.
  - **Option B:** change the 3 share lines to use done + failed (to be logged as C-22) and run the analysis again.
  - **The user chose option B** ("do the python plots. and option B"). See C-22.
- **Plots:** made after the user's request (C-23).

### C-22: Door shares count only tasks that reached a door

- **The user's choice (2026-11-05):** "option B".
- **Why:** an unfinished task that is still uploading has no door yet, but `SimLogger` files it under "phone" (V-14 FAIL 1, F-9). Counting it made 3 rules that never use the phone show up to 0.119% "phone". *[Corrected in C-36, 2026-12-04: up to 0.154% (NETWORK_BASED at 100 phones). The 3 rules are NETWORK_BASED, UTILIZATION_BASED, and EDGE_UTIL up to 600 phones. At 700 phones 1 of EDGE_UTIL's 10 runs really uses the phone (0.053% at 700 after C-22), and from 800 phones all 10 do. Read from `runs/F1_final/analysis_C20/summary.csv` (before C-22) and `runs/F1_final/analysis/summary.csv` (after C-22).]*
- **Change, `scripts/analyze.py`, 1 line plus a comment:** "sent to phone/edge/cloud %" is now `100 * sum(L[i][:2]) / sum(a[:2])`, that is, (done + failed) at that door divided by (done + failed) overall. Before it was `[:3]`, which also counted unfinished tasks.
- **Run again:** `--self-test` passed, then `python3 scripts/analyze.py runs/F1_final`. The previous output is kept as `runs/F1_final/analysis_C20/` for comparison.
- **Checked against the previous output:**
  - `summary.csv` has the same 2400 rows. 274 rows changed, all of them "sent to phone/edge/cloud %" rows.
  - The largest move of a share is 0.261 points.
  - NETWORK_BASED and UTILIZATION_BASED now show 0.0% "phone" at every phone count.
  - EDGE_UTIL shows 0.0% up to 600 phones and up to 26.6% at 1000 phones, where its rule really uses the phone.
  - `tests.csv` is byte-identical. The tests use only failed % and service time.

### C-23: Plots of the final results

- **The user's request (2026-11-05):** "do the python plots". This was also the OK to download matplotlib, since R-5 had said that plots need it.
- **Download, from PyPI:** a project virtual environment `term_project/.venv` (Python 3.15.0, 124 MB), made with `python3 -m venv .venv` and `.venv/bin/python -m pip install --only-binary=:all: matplotlib`.
  - This installed matplotlib 3.11.2 and what it needs: numpy 2.5.4, pillow 13.0.0, contourpy, cycler, fonttools, kiwisolver, packaging, pyparsing, python-dateutil and tzdata.
  - The exact versions are frozen in `term_project/requirements-plots.txt`. Only ready-built packages were used, nothing compiled.
  - The system Python and the simulator are not affected.
- **New script, `scripts/plots.py`:** `.venv/bin/python scripts/plots.py runs/F1_final`.
  - It reads only `analysis/summary.csv`, so every point on a figure is a number in that table.
  - It writes `.png` and `.pdf` files into `runs/F1_final/analysis/plots/`:
    1. `1_failed`: failed % per phone count, the 7 main policies. The scale is logarithmic, because the values run from 0.2% to 28%.
    2. `2_service`: service time of successful tasks per phone count, the 7 main policies.
    3. `3_ablation`: FADING_BANDIT against its 3 versions, failed % and service time in two panels, each with its own scale.
    4. `4_doors`: where the tasks went (phone, edge or cloud) at 100, 600 and 1000 phones, from the C-22 shares.
- **Design:**
  - **Error bars:** the 95% CI over the 10 seeds.
  - **Colours:** from the dataviz skill's reference palette, checked with its validator. The 7 main colours pass colour-blind separation for neighbouring lines.
    - Three colours are light on white, so every line also has its own marker shape, and the tables exist as a text view.
  - **Ablation:** ours is blue, and the 3 versions are red with different line styles and markers. Each line is also labelled at its end.
  - **Doors:** one blue from light to dark, phone to edge to cloud, near to far.
  - **Footnote** on figures 1 and 2: EDGE_UTIL and UTILIZATION_BASED overlap up to 600 phones, because their choices are identical there (R-5).
- **Checked:** every figure was opened and looked at. A first draft had crowded x-axis labels and a clipped footnote; both were fixed before this entry.

### C-24: A dated backup copy of the project

- **The user's go-ahead (2026-11-23):** "Yes, steps 1–3", for step 1 of the plan after the project audit: "back up".
- **Why:** the project was not under version control and had no backup. One disk failure or one wrong command could lose everything, including the 1000 final runs, which take about 35 hours of wall time to make again.
- **Done (2026-11-23 10:03):**
  - `COPYFILE_DISABLE=1 tar -czf backups/term_project_2026-11-23.tar.gz --exclude='term_project/.venv' term_project`, run in `CMPE583/`.
  - `shasum -a 256` of it is in `backups/term_project_2026-11-23.tar.gz.sha256`: `c866af905b5d68dcdac82be6c6254352d4e1afc7f40bf2bcbded73ec38f3b810`.
  - The archive is 24,372,547 bytes (24.4 MB, or 23.2 MiB as `ls -lh` shows), with 23,168 entries.
  - **It was taken at 10:03, before the C-24, C-25 and C-26 text edits of the same day.** So it does not contain those entries, `EXPERIMENT.md` §9 or the new `IMPLEMENTATION.md` §7. So a second archive was made after them (below).
  - `.venv` is left out on purpose. It is 124 MB and is made again from `requirements-plots.txt` (C-23). A copied venv does not work in another place anyway.
- **Checked:**
  - **Entry count:** the archive has the same number of entries (23,168) as `term_project` without `.venv`.
  - **Restore test:** the archive was unpacked into a scratch folder, and `diff -rq` against `term_project` reported no difference.
- **Limit:** `CMPE583/backups/` is on the same disk as the project. It protects against a wrong edit, but not against a disk failure. A second copy on another disk or a cloud drive is for the user to make, since it sends the files to another place.
- **Project files changed:** none. The only new things are the archive and its checksum, both outside `term_project`.
- **Second archive (2026-11-23, after the C-24 to C-26 edits):** `backups/term_project_2026-11-23b.tar.gz`, made with the same command and also without `.venv`. Its SHA-256 is in `term_project_2026-11-23b.tar.gz.sha256`; it cannot be written here, because this file is inside the archive. It was checked the same way: same entry count, and a restore with no difference.

### C-25: Correction of the R-5 claims, and two caveats about PLAIN_BANDIT

- **The user's go-ahead (2026-11-23):** "Yes, steps 1–3", for step 2: "fix the claims".
- **Why:** a full audit after R-5 rebuilt every number from the 1000 runs, and all of them were right. But some **sentences** around the numbers said more than the numbers show.
- **How it was done:**
  - The R-5 entry is not rewritten. Each wrong sentence keeps its place and gets a short *[Corrected in C-25]* note, and the corrections are here.
  - Every number in points 1-7 was read again from `runs/F1_final/analysis/summary.csv` and `tests.csv` on 2026-11-23. Points 8-10 name their own sources. Means are over the 10 seeds. "Better/worse" means Holm p < 0.05, as in R-5.
  - No run, script or table was changed.

**1. The headline.**

- **Before:**
  - Pending line: "FADING_BANDIT is strongest at 800-1000 phones."
  - R-5 "In one line": "FADING_BANDIT is strongest under heavy load (800-1000 phones). There it beats every rival on both measures, except MOBILE_UTIL on failed % (all loads), and RANDOM and MOBILE_UTIL on service time at the top loads."
- **What is wrong with it:**
  - At 1000 phones, MOBILE_UTIL_HEURISTIC is better than ours on **both** measures:
    - failed %: 0.267% against 5.904%; ours was better on 0 of 10 seeds;
    - service time: 7.576 s against 7.812 s; ours was faster on only 2 of 10 seeds (Holm p 0.020).
  - At 800 phones, ours and NETWORK_BASED show no significant difference in service time: 5.443 s against 5.459 s (Holm p 1.0). So "beats every rival on both measures" is not true there.
  - The R-5 sentence did list MOBILE_UTIL as an exception, but the Pending line dropped the exceptions.
  - No rule was fixed before the runs for weighing failed % against service time, so "strongest" has no defined meaning when the two measures disagree.
- **Corrected headline:** "From 800 phones on, FADING_BANDIT fails fewer tasks than every rival except MOBILE_UTIL."
  - Ours fails 3.05%, 4.44% and 5.90% at 800, 900 and 1000 phones.
  - The next best rival fails 5.29%, 9.02% and 8.70% (NETWORK_BASED at 800, EDGE_UTIL at 900 and at 1000). All of these differences are significant.
  - MOBILE_UTIL keeps about 76% of the tasks on the phone and fails only 0.17-0.27% at every load. But it is slower than ours from 100 to 900 phones: by 4.85 s at 100, shrinking to 1.04 s at 900. At 1000 phones it is better on both measures.
  - Energy is not measured, so it cannot be weighed for or against keeping tasks on the phone.
  - **There is no single winner.** Which policy is "best" depends on how much one failed task is worth against one second of waiting.
- **Service time at 800-1000:** ours is faster than every rival, except:
  - NETWORK_BASED at 800, where there is no significant difference;
  - RANDOM at 900-1000, which looks fast only because it fails 27-28% of the tasks; *[Corrected in C-36, 2026-12-04: "only because" was not tested. RANDOM fails 27-28% of its tasks there, and failed tasks are not timed; how much of its low average this explains was not measured (C-25 point 7; ABSTRACT.md, Service time).]*
  - MOBILE_UTIL at 1000.

**2. The reading rule for `0.012*` and `0.006*`.**

- **Before** (R-5): "`0.012*` (or `0.006*`) means every one of the 10 seeds agrees."
- **This is false for 4 tests.** Each printed the smallest p value, but one seed went the other way:

| Test | Seeds on which ours was better | Raw p | Holm p |
|---|---|---|---|
| PLAIN_BANDIT, failed %, 200 phones | 1 of 10 | 4/1024 | 0.012 |
| EDGE_UTIL, failed %, 500 phones | 1 of 10 | 6/1024 | 0.012 |
| UTILIZATION_BASED, failed %, 500 phones | 1 of 10 | 6/1024 | 0.012 |
| NO_FAIL, service time, 400 phones (ablation) | 9 of 10 | 4/1024 | 0.006 |

- **Why it happens:**
  - Holm multiplies the k-th smallest p by (number of tests + 1 − k): × 6 for the smallest p among 6 rivals, × 3 for the fourth.
  - Holm's p values also never go down from one rank to the next: each one is at least as large as the one before it.
  - So once one test at a phone count gets 2/1024 × 6 = 0.0117, a weaker test there (raw p 4/1024 or 6/1024) also ends at 0.0117: either by its own multiplier (6/1024 × 2) or by being lifted to the value before it. It prints as the same `0.012`.
  - In the ablation (3 versions) the same happens with 2/1024 × 3 = 0.0059, printed `0.006`. That is how NO_FAIL's raw 4/1024 at 400 phones prints as `0.006`.
- **Correct rule:** to know whether all seeds agree, read the column "seeds ours better" in `tests.csv` (10 of 10, or 0 of 10). Do not read it from the p value.

**3. Light load (100-500 phones), rival by rival.**

- **Before** (R-5): "At light load, simple edge-first rules and PLAIN_BANDIT are better."
- **What the tables actually show at light load:**
  - **EDGE_UTIL and UTILIZATION_BASED:** better than ours on both measures at 100-500.
  - **PLAIN_BANDIT:** fails fewer tasks than ours at 100-600. On service time it is not better everywhere: ours is faster at 100, there is no significant difference at 200, and PLAIN_BANDIT is faster at 300-700.
  - **NETWORK_BASED:** **worse** than ours on both measures at 100-300. At 400 there is no significant difference on failed %, and ours is faster. At 500 it is better than ours on both measures.
  - **RANDOM:** worse than ours on both measures at every light load.
  - **MOBILE_UTIL:** fails fewer tasks at every load, but is 3.7-4.9 s slower at 100-500.

**4. "Tie" means "no significant difference", not "equal".**

- The R-5 table calls Holm p ≥ 0.05 a "tie". This means only that the 10 seeds do not show a clear difference. It does not show that the two are equal.
- **Two "ties" deserve a closer look:**
  - **PLAIN_BANDIT, failed %, 700 phones:** PLAIN fails fewer tasks on 9 of 10 seeds (means 1.75% against our 2.25%, median gap 0.77 points), yet Holm p is 0.129. This "tie" leans clearly towards PLAIN.
  - **EDGE_UTIL and UTILIZATION_BASED, failed %, 600 phones:** the mean favours ours (1.78% against 2.32%), the median slightly favours them (by 0.06 points), and the seeds split 5 to 5. This is a real "no clear difference".

**5. The MOBILE_UTIL service-time gap at 1000 phones.**

- The R-5 table says "worse at 1000 by 0.33 s". That is the **median** of the 10 differences.
- The mean gap is 0.24 s (7.812 s against 7.576 s).
- Both are true; a slide should say which one it shows.

**6. Ablation ranges, made exact.**

- **NO_FADE (never forgets):** *[Corrected in C-35, 2026-12-04: only the fading is off; the wipe at each new place stays on (V-16, finding D).]*
  - failed %: ours is worse at 100-500, there is no significant difference at 600, and ours is better at 700-1000;
  - service time: ours is worse at 100-600, there is no significant difference at 700, and ours is better at 800-1000.
  - (R-5 said "worse at 100-500 on both measures", but on service time it is also worse at 600.)
- **NO_FAIL (does not count failures):**
  - failed %: ours is lower at every load, on 10 of 10 seeds each time;
  - service time: ours is shorter at 100-700, by a small 0.01-0.08 s (median), and NO_FAIL is shorter at 800-1000.
  - At 800 the service-time result is borderline: Holm p 0.049, with ours faster on 2 of 10 seeds.
- **NO_WIPE (no reset after a move):**
  - At 100 phones, ours is slightly **better** on failed %: 0.761% against 0.789%, ours better on 7 of 10 seeds, Holm p 0.027.
  - At 200-300 phones there is no significant difference on failed %. At 100-300 there is none on service time.
  - From 400 phones on, ours is worse on both measures, as R-5 said.

**7. Service time and survivors (a caveat for ours too).**

- R-5 warns that RANDOM looks fast because it fails many tasks. The same caveat applies, more mildly, to ours against MOBILE_UTIL at 800-900 phones.
- There, ours is faster but fails 3.05-4.44% of the tasks, against MOBILE_UTIL's 0.24%. If the failed tasks are the slow ones, part of our service-time lead comes from leaving them out.
- This was not measured, so a slide claiming a service-time win should say "successful tasks only".

**8. Caveat: PLAIN_BANDIT's BETA was probably not tuned on its own scale.**

- **Both learners were tuned over the same BETA values:** 0.1, 0.25, 0.5 and 1 (D-11, R-3). D-11 called this "fairness". It is equal on paper, but the two scores are on very different scales:
  - **Ours:** the score is service time ÷ phone-alone time (`SampleEdgeOrchestrator.java:280-282`). It has no unit.
    - A success scores about 0.5-0.8 at 100 phones and about 2 at 1000 phones.
    - A failure scores F = 4.
  - **PLAIN_BANDIT:** the score is service time ÷ task length in MI (`MultiArmedBanditHelper.java:152`).
    - The mean task lengths are 8,000-20,000 MI (`applications.xml`). Each task's length is drawn at random around that mean.
    - So its scores are about 0.0001-0.001.
    - For the same task, our score is 4000 × (task length ÷ the app's mean length) times larger: about 4000 times for a typical task.
- **What BETA does in PLAIN** (`MultiArmedBanditHelper.java:96`):
  - BETA sets the size of an "unsure bonus", which is subtracted from each door's cost. The lowest cost wins.
  - The bonus grows with √BETA, not with BETA itself.
  - The bonus is zero for tasks of 20,000 MI or more, which is about a quarter of the tasks.
  - For PLAIN's short and medium tasks, even BETA = 0.1 gives a bonus that is large next to the differences between its door scores.
- **What the tuning showed** (`runs/T1_tuning/pick_output_r3.txt`):
  - **Service time:** PLAIN's was still falling at the low edge of the grid: 5.25, 5.10, 5.03 and 4.94 s for BETA = 1, 0.5, 0.25 and 0.1.
  - **Failed %:** no clear direction: 5.89%, 5.18%, 5.28% and 5.21%.
  - **This is only a weak sign.** Our learner was also still improving at BETA = 0.1 (R-3), though by less: about 0.17 s across the grid, against PLAIN's 0.31 s.
  - **Where PLAIN gained:** at 200 and 600 phones, where it already beats ours. At 1000 phones its results showed no trend over BETA (13.0-14.3% failed, 8.45-8.72 s).
- **PLAIN's phone share is not a sign of too much trying.** PLAIN sends 38.0% of the tasks to the phone at 100 phones, more than RANDOM's 33.3%. So its scores favour the phone.
  - A possible reason: dividing by task length makes the network delay of short tasks look large on the edge and the cloud, while the phone has no network delay. This was not tested.
- **What this means:**
  - The PLAIN_BANDIT code is a faithful copy of `sample_app5`, which uses the same units, so the copy is not wrong.
  - But PLAIN's BETA was probably larger than its best value. A better BETA would most likely help PLAIN at light and middle load. Whether it would close our lead under heavy load is unknown.
  - *[Checked in D-15 / R-6: the best value on the pilot seeds is BETA = 0.01. Its gains are at 200-600 phones only: 0.23 s at 200, and 31% fewer failures at 600. The net over all loads is 0.06 s. At 1000 phones a smaller BETA makes PLAIN worse, so our heavy-load lead stays, and grows on the pilot seeds.]* *[Corrected in C-36, 2026-12-04: only 200, 600 and 1000 phones were tried (R-6), so "200-600" means at 200 and at 600 phones; 300-500 phones were not run.]*
  - This is stated as a limitation. A small check with smaller BETA values for PLAIN, on the pilot seeds only and kept apart from the final tables, is for the user to decide (step 4 of the plan). The final runs are not touched either way.

**9. Caveat: why PLAIN_BANDIT fails so much at 1000 phones.**

- **Where the failures are:** at 1000 phones, 12.09 of PLAIN's 12.69 failed-% points are "no VM room" **on the phone itself**.
  - The phone's own VM was full when the task arrived; almost all of these are AUGMENTED_REALITY tasks.
  - PLAIN sends 51.1% of the tasks to the phone at 1000 phones.
  - For ours, "no VM room" is 1.31 points, also all on the phone.
  - **How this was read:** the door of each such failure is the last field of lines 3, 4 and 5 (edge, cloud, phone) of `*_ALL_APPS_GENERIC.log`. The door is set before the rejection (`SampleMobileDeviceManager.java`, the `vmType` lines before line 454), so this is not the "unfinished on the phone" filing quirk of F-9.
  - *(The first version of this point said "the edge server it picked was full". That was wrong, and was corrected during the check of C-25.)*
- **One possible cause** is PLAIN's failure score, inherited from `sample_app5` (F-1). A failure is scored as a fixed 1.25, 2 or 2.75 s (AR, Health, Infotainment; `MultiArmedBanditHelper.java:141-149`), divided by the task length like a success.
  - An AR task run on the phone takes about 20,000 ÷ 4000 = 5 s, so a failed AR task scores about 4 times **better** than a successful one there.
  - At 1000 phones, each fixed failure score is also below the mean success time of its app (for AR, 1.25 s against 13.5 s).
  - So a failure can make its door look better, not worse, and this may keep PLAIN sending tasks to a full phone.
- **Another possible cause** is that PLAIN keeps one shared notebook for all phones (F-1, D-4).
- **Neither cause was tested.** A slide should only say: "most of PLAIN's failures under heavy load are tasks sent to an already full phone".

**10. A miscount in V-14.**

- V-14, its Pending line and `IMPLEMENTATION.md` §6 said "13 checks PASS, 2 FAIL" (13 of 15).
- `runs/F1_final/check_runs_final.txt` has 14 checks: **12 PASS and 2 FAIL**. V-14's own list of passed checks also has 12 items.
- The 2 FAILs and their explanation are unchanged; only the count was wrong.
- Short correction notes were added at those places.

- **Files changed by C-25:**
  - `LOG.md`: 6 short *[Corrected in C-25]* notes in R-5, 1 note in V-14 and 1 in its Pending line (point 10), this entry, and the Pending lines;
  - `IMPLEMENTATION.md`: a note in the §6 V-14 row (point 10), and the C-25 row in §8;
  - the project memory note.
  - No code, script, config, run or table changed.

### C-26: What happened during the experiment, and the full limitations list

- **The user's go-ahead (2026-11-23):** "Yes, steps 1–3", for step 3: the limitations list and "What happened".
- **Why:**
  - `EXPERIMENT.md` was written before the runs (pre-registration) and had no place to say how the experiment actually went, including the 2 points where it differed from the plan.
  - `IMPLEMENTATION.md` §7 "Known limitations" was out of date: its first line still said "Pilot seeds only so far". It also missed several limits that the audit found.
- **Changes:**
  - **`EXPERIMENT.md`:** a new §9 "What happened", added at the end and dated 2026-11-23. §1-§8 are not touched, so the plan stays exactly as it was before the runs. §9 covers:
    - the run schedule;
    - the 2 deviations: 2 check FAILs that were accepted (V-14), and a door-share change made after the results were seen (C-22);
    - what was added beyond the plan;
    - what did not change;
    - where the results are.
  - **`IMPLEMENTATION.md` §7:** rewritten as the full limitations list. Almost every line names its log entry or source file.
  - **`IMPLEMENTATION.md` §8:** the C-24, C-25 and C-26 rows.
  - **`LOG.md`:**
    - notes in R-4 (Pause 1, and the "uninterrupted" sentence at its end) and in V-15, marked "Found in C-26": 14 runs were frozen partway, and V-15 did not rerun any of them;
    - this entry;
    - the Pending lines, including "The freeze stays on", which now reads "The freeze was undone afterwards (C-21)". The out-of-date first line is removed, and the old items are kept.
- **New numbers used in them, all measured on 2026-11-23 from the 1000 final runs:**
  - **Total run time:**
    - **Wall time:** the "real" times in `time.txt` add up to 237.5 hours over the 1000 runs.
    - **CPU time:** the "user" times add up to 230.8 hours, or 233.2 hours with system time.
    - **14 runs were frozen partway** (Pause 1 and Pause 3) and continued later. Their "real" time stops at the freeze, so the true wall-time total is about 3.5 hours higher, about 241 hours.
  - **Unfinished tasks:** 0.08% to 1.25% of all tasks per run. They are left out of failed % (D-14).
  - **Counting unfinished tasks as failed instead:** the mean order of ours against a rival changes in only one place, NETWORK_BASED at 400 phones. That pair already shows no significant difference.
  - **Tuning budget:** 36 settings for ours and 4 for PLAIN_BANDIT, counted from the folders in `runs/T1_tuning`.
    - The 4 threshold rules keep the professor's published thresholds (75%, 90%, 5 Mbps) and were not tuned.
    - RANDOM has no setting to tune.

### D-15: A check of PLAIN_BANDIT's BETA on its own scale (pilot seeds, report only)

- **The user's choices (2026-11-23):** "Yes, cost it first", then "6 values, report only".
- **Why:** C-25 point 8. PLAIN's scores are about 4000 times smaller than ours for a typical task, but it was tuned on our BETA grid of 0.1-1. So its BETA = 0.1 was probably too large. This check measures how much that matters.
- **Written before any of these runs**, so the plan cannot be bent to fit the result.
  - It was drafted at 10:29:05, 36 s before the runs started, and inserted unchanged into this log at 12:09, after they ended. *[Corrected in C-35, 2026-12-04: not fully unchanged. One rationale sentence differs from the draft (changed at or after the insertion at 12:09 and before backup c of C-33; the exact time was not recorded): the draft says "The gaps between its door scores are about 0.0001"; this log says the scores themselves are about 0.0001-0.001 (C-25 point 8). The plan, the values and the reading rule are unchanged (diff of the draft against this entry, V-16, finding J).]*
  - The draft is kept as `runs/T2_plain_beta/D-15_as_drafted_before_runs.md` (file time 10:29:05), with its SHA-256 in the `.sha256` file next to it.

**What is run**

- **Setting:** PLAIN_BANDIT with BETA = 0.01, 0.001, 0.0001, 0.00001, 0.000001 and 0.
  - Rough size of PLAIN's "unsure bonus" for a typical task, from about 0.004 at 0.01, down to about 0.00004 at 0.000001, and none at 0.
  - Its scores are about 0.0001-0.001 (C-25 point 8), so the gaps between door scores are of that size or smaller.
  - With BETA = 0 the learner just takes the door that looks best. This is safe in the code: each door starts with one made-up result already counted (`MultiArmedBanditHelper.java`, `initialize`, K = 1), so nothing is divided by zero.
- **Same design as R-3:**
  - the 3 pilot seeds, 20261023, 1155279005 and 1959278633;
  - 200, 600 and 1000 phones;
  - 9 runs per BETA value, so 54 runs.
- **Folder:** `runs/T2_plain_beta/`, with the 7 parallel slots used before. The 4 old PLAIN folders of `runs/T1_tuning` are linked into it, read-only, so that `pick.py` sees all 10 values at once. `T1_tuning` itself is not changed.
- **Not used:** the 10 final seeds. `runs/F1_final` and its tables and figures are not touched. Our learner is not tuned again.

**How the result is read**

- **Winner:** the D-11.3 rule ("fast among safe", `pick.py`), over all 10 PLAIN values:
  - the 4 old values: 1, 0.5, 0.25 and 0.1;
  - the 6 new values.
- **Pilot comparison, as in R-3:** our frozen learner (h = 60, F = 4, BETA = 0.1, from `runs/T1_tuning`) minus PLAIN's winner, per phone count, on the same pilot runs. This uses 3 seeds and no test, so it is a sign, not a result.
- **Report only:**
  - The result goes into a separate "sensitivity, pilot seeds" table in a new log entry (R-6) and next to the PLAIN limitation (IMPLEMENTATION.md §7).
  - PLAIN_BANDIT with BETA = 0.1 stays the rival in every final table, test and figure.
  - Adding a "PLAIN tuned again" setting on the final seeds is **not** part of this decision; only the user can ask for it later.
- **What will be written, in either case:**
  - **If the winner is still 0.1,** or a new value is no better by the rule: PLAIN's BETA was not the problem, and the limitation is weakened.
  - **If a new value wins:** the limitation is confirmed, with the size of the change and the pilot comparison at each phone count. In particular: whether our heavy-load lead over PLAIN on the pilot seeds remains.

**Expected cost:** about 1.8-2.3 hours with 7 runs at a time, about 5 MB of disk. The Mac must stay on the charger with the session open.

### C-27: Tools for the D-15 check

- **Why:** D-15 needs PLAIN_BANDIT runs with 6 new BETA values, and `pick.py` must be able to read them.
- **Changes:**
  1. **New `scripts/tune_plain_beta.sh`.** It is `tune.sh` with only PLAIN_BANDIT and the 6 D-15 values: the same pilot seeds, phone counts, config edits, order (1000 phones first), skip-if-done and `done.txt`. `done.txt` now also records the time.
     - It also links the 4 old PLAIN folders of `runs/T1_tuning` into the new folder. These are links only, and nothing in `T1_tuning` is changed.
  2. **`scripts/pick.py`, 1 line:** the settings guard now also reads numbers in Java's scientific notation, because Java prints BETA = 0.0001 as `1.0E-4`. Without this, the guard would stop with a false "settings mismatch".
- **Checked:**
  - **`pick.py` on `runs/T1_tuning`:** the output is byte-identical before and after the change (`cmp`), so old results read exactly as before.
  - **The new pattern** reads `BETA=1.0E-5` as 1e-5, and `h=60.0`, `F=4.0`, `BETA=0.1` as before.
- **`tune.sh`, `final.sh`, `analyze.py` and all simulator code:** unchanged.

### R-6: The D-15 runs (PLAIN_BANDIT BETA on its own scale, pilot seeds)

- **The user's go-ahead (2026-11-23):** "6 values, report only".
- **Environment record before the runs:** `sh scripts/env_manifest.sh runs/T2_plain_beta/ENVIRONMENT_before`, with 437 files listed. Compared with `runs/F1_final/ENVIRONMENT_before.sha256`:
  - **Identical:** every simulator file (sources, classes, libraries), every config file, and the whole Java installation (`openjdk version "21.0.13.0.2"`).
  - **Different:** only 4 script files, each already logged:
    - `analyze.py` (C-22);
    - `plots.py`, which is new (C-23);
    - `pick.py` (C-27);
    - `tune_plain_beta.sh`, which is new (C-27).
  - None of these 4 is used while the simulator runs.
  - So the simulated world of these runs is the one of the final runs.
- **Power:** on the charger (AC power), with the battery at 99%.
- **Command:** `caffeinate -i bash scripts/tune_plain_beta.sh runs/T2_plain_beta 7`, as a background job from Claude Code. It started at 2026-11-23 10:29:41, and the times are in `runs/T2_plain_beta/console.log` and `done.txt`.
- **End:** 2026-11-23 12:08:28, so 1 h 39 min. All 54 runs ended with exit 0 ("all runs finished: 54 recorded, 0 failed").
  - The run times of the 54 runs add up to 11.4 hours (`time.txt`, "real"), and 11.4 ÷ 7 ≈ 1 h 38 min, which matches the wall time.
  - *(A first version said 17.7 hours. That sum wrongly included the old linked BETA folders 0.1, 0.25 and 0.5; found by the check of R-6.)*
  - The folder holds 5.0 MB.
- **Sleep during the runs:** the Mac's power log shows one sleep, 2 seconds long, at 11:09:46, when the lid was briefly closed ("Clamshell Sleep", on AC power). The simulator counts simulated time, so this changes no result.
- **Checks:**
  - **Environment after the runs:** `sh scripts/env_manifest.sh runs/T2_plain_beta/ENVIRONMENT_after` gives a fingerprint list byte-identical to `ENVIRONMENT_before.sha256`. Nothing changed during the runs.
  - **Settings:** `pick.py`'s guard passed on all 90 runs, the 54 new ones and the 36 linked old ones. Every `run.log` shows the BETA its folder names. For example, the BETA = 0.0001 runs print `BETA=1.0E-4`.
- **Result (`runs/T2_plain_beta/pick_output.txt`; pilot seeds; failed % / service time):**

| PLAIN_BANDIT BETA | Mean failed | Mean service | 200 phones | 600 phones | 1000 phones | D-11.3 rule |
|---|---|---|---|---|---|---|
| 1 (old) | 5.89% | 5.25 s | 0.79% / 3.06 s | 2.61% / 3.97 s | 14.27% / 8.72 s | safe |
| 0.5 (old) | 5.18% | 5.10 s | 0.75% / 2.94 s | 1.77% / 3.91 s | 13.02% / 8.45 s | safe |
| 0.25 (old) | 5.28% | 5.03 s | 0.72% / 2.84 s | 1.53% / 3.74 s | 13.57% / 8.52 s | safe |
| **0.1 (old; used in the final runs)** | 5.21% | 4.94 s | 0.67% / 2.65 s | 1.39% / 3.68 s | 13.58% / 8.49 s | safe |
| **0.01** | 5.40% | **4.88 s** | 0.65% / 2.42 s | 0.96% / 3.60 s | 14.58% / 8.64 s | **WINNER** |
| 0.001 | 5.77% | 4.91 s | 0.65% / 2.30 s | 0.95% / 3.61 s | 15.71% / 8.82 s | safe |
| 0.0001 | 7.34% | 5.23 s | 0.67% / 2.25 s | 0.98% / 3.62 s | 20.38% / 9.80 s | too many failures |
| 0.00001 | 9.28% | 5.85 s | 0.70% / 2.24 s | 6.04% / 5.31 s | 21.10% / 10.00 s | too many failures |
| 0.000001 | 9.33% | 5.82 s | 0.73% / 2.20 s | 5.06% / 5.05 s | 22.21% / 10.22 s | too many failures |
| 0 | 15.68% | 7.94 s | 8.14% / 4.92 s | 17.13% / 8.75 s | 21.77% / 10.15 s | too many failures |

- **What the rule picks:** BETA = 0.01.
  - Over all 9 runs, it is 0.06 s faster on average than BETA = 0.1, but has 0.18 points more failures.
  - That 0.06 s is a net figure: the gains at 200 and 600 phones minus the loss at 1000.
  - That is within the rule's 1-point "safe" limit (lowest mean failed 5.18%, limit 6.18%), so the faster value wins.
  - **The net change is small. Per phone count it is not:**
- **Where it helps and where it hurts:**
  - **Helps at 200 and 600 phones:**
    - at 200: 2.42 s against 2.65 s, which is 0.23 s or about 9% faster;
    - at 600: 0.96% / 3.60 s against 1.39% / 3.68 s, which is about 31% fewer failures.
  - **Hurts at 1000 phones:** 14.58% / 8.64 s against 13.58% / 8.49 s, which is 1.0 point more failures and 0.14 s slower.
- **Smaller still is worse, above all under heavy load:**
  - from BETA = 0.0001 down, PLAIN fails 20-22% at 1000 phones;
  - with BETA = 0 it fails 15.68% overall, and 8.14% even at 200 phones.
    - In the BETA = 0 runs, 7 of the 9 runs sent 100% of their tasks to one single door, the edge or the phone. The other 2 sent 83-90% to one door.
    - This fits a learner with no unsure bonus that keeps the first door that looks best. That it misses the door getting crowded was not tested.
- **Pilot comparison, as in R-3:** our frozen learner (h = 60, F = 4, BETA = 0.1; `runs/T1_tuning`) minus PLAIN, run by run over the 3 pilot seeds.

| Phones | Ours minus PLAIN at BETA = 0.01 | Ours minus PLAIN at BETA = 0.1 (as in R-3) |
|---|---|---|
| 200 | +0.21 to +0.28 points; +0.25 to +0.30 s | +0.20 to +0.27 points; −0.01 to +0.08 s |
| 600 | +0.72 to +0.86 points; +0.52 to +0.57 s | −0.29 to +0.72 points; +0.35 to +0.54 s |
| 1000 | **−7.73 to −8.25 points; −0.48 to −0.93 s** | −6.83 to −7.00 points; −0.38 to −0.79 s |

  (Minus means ours is lower, that is, better. 3 seeds and no test: a sign, not a result.)

- **What this means, in D-15's own words:**
  - **This is D-15's second case: a new value wins.** So the limitation is **confirmed**: BETA = 0.1 was not PLAIN's best value.
  - **The net size is small:** 0.06 s over all loads.
  - **The gain is only at light and middle load, and there it matters:** *[Corrected in C-36, 2026-12-04: only 200, 600 and 1000 phones were tried (table above), so "light and middle load" means 200 and 600 phones.]*
    - **At 200 phones, service time:** with BETA = 0.1, ours and PLAIN are about equal on the pilot seeds (ours minus PLAIN −0.01 to +0.08 s), and the final tables show no significant difference there (C-25 point 3). With BETA = 0.01, PLAIN is faster on all 3 pilot seeds, by 0.25-0.30 s. So a re-tuned PLAIN would probably turn that "no significant difference" into a PLAIN win.
    - **At 600 phones, failed %:** PLAIN's lead over ours roughly doubles on the pilot seeds, from a mean of 0.35 to 0.78 points.
  - **Our heavy-load lead does not shrink; it grows.** At 1000 phones PLAIN does worse with BETA = 0.01, and worse still with smaller values. So PLAIN's BETA is **not** why ours wins under heavy load.
- **What C-25 point 8 got half wrong:**
  - It argued that PLAIN's bonus was "too large" because its scores are tiny. That holds at light load, where a smaller bonus helps.
  - Under heavy load, taking the bonus away makes PLAIN fail more. A likely reason, not tested, is that the bonus keeps PLAIN trying other doors as crowds change. At 1000 phones, smaller BETA values also send more tasks to the phone: 52% at BETA = 0.1, 57% at 0.01, and 87-97% at 0.0001 and below. Most of PLAIN's heavy-load failures are tasks sent to a full phone (C-25 point 9).
  - Our own learner showed the same pattern in R-3: a smaller BETA helped at 200 and 600 phones and cost a little at 1000.
- **Report only (D-15):**
  - PLAIN_BANDIT with BETA = 0.1 stays the rival in every final table, test and figure.
  - `runs/F1_final` and its analysis were not touched.
  - This table is the "sensitivity, pilot seeds" result. It is referred to from IMPLEMENTATION.md §7 and C-25 point 8.

### C-28: Figure 5, the trade-off between failed tasks and service time

- **The user's go-ahead (2026-11-23):** "Yes, figures", for step 5 of the plan, starting with the trade-off plot.
- **Why:** C-25 point 1 says there is no single winner. Which policy is "best" depends on how much one failed task is worth against one second of waiting. One picture should show this, so the audience sees it without reading two separate line charts.
- **Change, `scripts/plots.py`:** a new block at the end draws `runs/F1_final/analysis/plots/5_tradeoff.{png,pdf}`.
  - **Panels:** 3, side by side, for 600, 800 and 1000 phones. All 3 share the same axes, so points can be compared across panels.
  - **What each point is:** one of the 7 main policies.
    - **Across (log scale):** failed %, because the values run from 0.2% to 28%.
    - **Up:** service time of successful tasks.
    - **Bars:** the 95% CI over the 10 seeds on each measure.
  - **Lower-left is better on both measures.** An arrow labelled "better on both" shows the direction.
  - **Look:** the same colours and markers as figures 1-2. Ours has a bigger marker and is drawn on top. The legend shows the markers only.
  - **Footnote:** at 600 phones EDGE_UTIL and UTILIZATION_BASED make the same choices, so their points coincide (R-5).
  - **Data:** every point is a row of `analysis/summary.csv`, as in C-23. No new numbers.
- **Checked:**
  - **First draft fixed:** it put the log scale on the wrong axis (service time, with % labels). It was fixed before this entry, and the final figure was opened and looked at.
  - **Figures 1-4 unchanged:** made again by the same run, their PNG files are byte-identical to the copies taken before the change.
  - **Title "no policy is best on both" holds in all 3 panels:**
    - MOBILE_UTIL always has the lowest failed %;
    - the lowest service time belongs to PLAIN_BANDIT at 600, to ours at 800, and to RANDOM at 1000 (RANDOM fails 28% there).

### C-29: "No VM room" failures split by door

- **The user's go-ahead (2026-11-23):** "A, B, C + polish". Figure A, the failure reasons, needs to show which door was full.
- **Why:** `summary.csv` had only the total "no VM room". C-25 point 9 found that PLAIN_BANDIT's heavy-load failures are on the **phone**, not the edge. A figure must show this from the tables, not from a side calculation.
- **Change, `scripts/analyze.py`, 2 lines:** 3 new measures, "failed: no VM room on phone / edge / cloud %". Each is field 9 of the door's own line in `*_ALL_APPS_GENERIC.log`, divided by done + failed.
  - That field is `failedTaskDueToVmCapacityOn{Edge,Cloud,Mobile}` (SimLogger.java:1164-1172).
  - The door is set before the rejection, so this is not the "unfinished on the phone" filing quirk of F-9.
- **Run again:** `--self-test` passed, then `python3 scripts/analyze.py runs/F1_final`.
- **Checked against the output before the change** (copy in the session scratchpad):
  - **`tests.csv`:** byte-identical.
  - **`summary.csv`:** all 2400 old rows are present and unchanged. 300 rows were added (3 measures × 10 settings × 10 phone counts). The new rows sit before the per-app rows, so the old rows moved down in the file but were not changed.
  - **The 3 door parts add up to the total "no VM room"** in all 100 cells.
  - **Where these failures happen:**
    - on the phone for ours, PLAIN, RANDOM and EDGE_UTIL (from 700 phones), and for the 3 ablation versions;
    - on the edge only for NETWORK_BASED, up to 5.79% at 1000 phones;
    - never on the cloud.

### C-30: Figures 6-8, the failure reasons, every test in one grid, and results per app

- **The user's go-ahead (2026-11-23):** "A, B, C + polish".
- **New blocks in `scripts/plots.py`**, each drawn as `.png` and `.pdf` in `runs/F1_final/analysis/plots/`:
  - **`6_fail_reasons`: why tasks failed** (A), at 100, 600 and 1000 phones.
    - **Layout:** a grid of numbers. Each row is a main policy; the first column is its failed %, and the other columns split it by reason.
    - **Shading:** one neutral gray ramp, darker for more, scaled within each panel (failures differ about 100-fold between loads). The number in each cell carries the value.
    - **5 reasons are shown:** no VM room on the phone, no VM room on the edge, moved away, WLAN bandwidth and WAN bandwidth. The other 4 are 0 in every run and are left out.
    - **Why gray:** the first draft was stacked bars in categorical colours 1-5. The check below found that each of those colours already means a **policy** in the other figures; blue, which means "ours", meant "phone full" there. So the figure was redrawn without colour.
  - **`7_tests`: every main test in one grid** (B), from `tests.csv`.
    - **Layout:** 6 rivals × 10 phone counts, one panel per measure.
    - **Each cell** shows "+" (ours better), "=" (no significant difference) or "−" (ours worse), by Holm p < 0.05 and the sign of the median difference. The symbol and the fill (blue, gray, red: the dataviz diverging pair) both carry the meaning, so colour is never the only cue.
    - **Counts:** 27 / 5 / 28 for failed % and 37 / 2 / 21 for service time, the same as the audit's tally.
  - **`8_per_app`: failed % per app** (C), one panel each for augmented reality, health and infotainment.
    - **Lines:** the same as figure 1.
    - **Scale:** log, from 0.1% to 50%, the same in all 3 panels.
    - **MOBILE_UTIL is below the scale** for Health (0.00036-0.0013%) and Infotainment (0.015-0.027%). Its range is written in those panels.
      - A first draft stretched the scale down to 0.001% to show it, which squeezed the other 6 policies into one tangle (found by the check below).
    - **Footnote:** as in figure 1, EDGE_UTIL and UTILIZATION_BASED overlap up to 600 phones.
- **Checked:**
  - **Every figure was opened and looked at.**
  - **2 drafts were fixed before this entry:**
    - In figure 8, the old tick set could not label values below 0.1%, and "100" ran into "200".
    - In figures 3 and 8, the same "100 200" crowding was fixed by labelling every 200 phones.
  - **An independent check by 3 read-only checkers:** data, tests and captions, and a look at every figure.
    - **Confirmed as correct:**
      - the new `analyze.py` field and door lines, recomputed from raw logs for a sample of cells;
      - all old summary rows unchanged, and `tests.csv` byte-identical;
      - the left-out reasons are 0 in all 1000 runs;
      - every figure 7 cell matches `tests.csv`;
      - figures 1-4 plot the same data as before;
      - the PDFs use TrueType fonts.
    - **Fixed after the check:**
      - figure 6 colours (above);
      - figure 8 scale and its missing overlap note (above);
      - 3 caption sentences for figure 3, which were one-sided or too strong (C-31);
      - the figure 8 footnote wording.

### C-31: Polish of figures 1-4, and a caption file

- **The user's go-ahead (2026-11-23):** "A, B, C + polish". The polish items come from the 2026-11-23 audit. Each change and its reason:
  1. **Ours drawn thicker and on top:** line width 2.6 instead of 1.6, and a bigger marker. This applies in figures 1, 2, 3 and 8, so the eye finds our line first. Only the style changed, not the data.
  2. **Figure 2 got a second footnote:** "Only successful tasks are timed: a policy that fails many tasks (RANDOM at 900-1000) can look fast." This is the survivorship caveat of R-5 and C-25.
  3. **Figure 4 has thinner gaps between the bar parts:** 0.8 instead of 2. With the wide gap, PLAIN's 1.2% cloud share at 1000 phones was hidden; it now shows.
  4. **Editable fonts in the PDFs:** `pdf.fonttype = 42`. The PDFs now embed TrueType fonts, not Type 3 (checked with `pdffonts`), so the text can be edited and searched on slides.
  5. **Figure 3's phone-count labels:** 200, 400, …, 1000. Before, "100" and "200" ran together.
- **New file:** `runs/F1_final/analysis/plots/CAPTIONS.md`, with one caption per figure (1-8) and the common definitions. The figure 3 caption was corrected after the check: the failure count raises failed tasks 1.5-2.2 times *[Corrected in C-36, 2026-12-04: about 1.6-2.2 times. NO_FAIL's mean failed % is 1.55 times ours at 200 phones (the lowest) and 2.21 times at 700 (the highest), from `summary.csv`.]*, about double only from 600 phones; fading costs a little at light load; and the wipe costs a little from 400 phones on. The definitions are:
  - failed % (unfinished left out);
  - service time (successful tasks only);
  - the 95% CI;
  - the policy names.
- **Not changed:**
  - Every plotted number is the same as before. Figures 1-4 read the same `summary.csv` rows.
  - The figure 3 legend and its end labels both stay, as the dataviz rule wants for 4 or fewer lines. The audit had suggested dropping one.

### C-32: Related work

- **The user's go-ahead (2026-11-23):** "Yes, related work" (step 6 of the plan).
- **New file:** `RELATED_WORK.md`. It has:
  - a one-line positioning for the slide;
  - a one-slide table with 9 works and ours;
  - a short text on each work and how ours differs;
  - honesty notes;
  - 17 references.
- **How it was checked:**
  1. **Gathering.** 7 agents gathered and checked the bibliographic data of each paper against its Crossref record or arXiv page, and read the text where they could get it.
  2. **Skeptic round.** 7 more agents re-checked all claims as skeptics: 181 claims, 53 flagged (9 wrong, 39 misleading, 5 unverifiable). All were addressed. A short list follows below.
  3. **Second check.** 2 agents checked whether every fix had landed and whether the new claims were right. They found 13 more points, all fixed. Among them:
     - the light-load sentence now uses C-25's wording;
     - the score is relative to the app's **average** task alone on the phone (D-9), not each task's own;
     - the tuning cost is about 90 run-hours, not 13 h;
     - "most mobility failures are dropped" was never measured, so it is now worded that way;
     - CONFIG.md and RELATED_WORK.md now list the same 4 wrong details.

  Every paper's "Read" note says honestly how much of it was read: full, abstract or code.
- **What the check changed, among others:**
  - **ALTO [4] does not forget old results.** It only gives newly seen vehicles extra exploration. So it does not support our forgetting idea, as CONFIG.md §7 had said.
  - **Sisyphus [7] is a sampling-based bandit, not discounted UCB.** Its fading is per play of that server.
  - **Bozorgchenani et al. [8] propose two separate methods, not one.**
  - **DeepEdge [10] already used EdgeCloudSim with up to 2400 devices and 40 seeds.** So "many seeds and phones" is not new.
  - **TOD [6] has deadline failures.**
  - **Our learner's memory is 8 numbers per phone, not 6.**
  - **The wipe clears only the edge and cloud lines.** It is not a selling point (C-25).
  - **The slide line now uses the C-25 headline,** not the vague "not best everywhere".
- **What it changes in our claims:**
  - **Forgetting is not new.** TOD [6], Sisyphus [7] and [8] used it for offloading before. What is new is the combination (clock-time fading, clearing edge and cloud at a new place, failures at a fixed cost) and the test in EdgeCloudSim with a phone door, against the professor's bandit and the tutorial rules, with an ablation.
  - **Our learner is "a clock-time variant of discounted UCB"** (note added in D-7.6).
  - **Our learner is not a "per app type" bandit:** one notebook per phone, and each phone runs one app.
  - **These closer works were found only now, after the final runs.** They change no number and no run.
- **Changed elsewhere:**
  - a *[Corrected in C-32]* note in D-7.6;
  - a *[Updated in C-32]* note under CONFIG.md §7: 4 of its details were weak or wrong, and RELATED_WORK.md replaces its paper list;
  - the Pending lines.
- **Not changed:** code, configs, runs, analysis, figures.
- **Work files:** the research and verification records are in the session scratchpad (`rw_research.json`, `rw_verify.json`). They are not kept in the project.

### C-33: A third backup copy, after C-32

- **The user's go-ahead (2026-11-23):** "Back up, then abstract".
- **Why:** the newest backup (C-24, 10:24) did not hold anything made later that day: D-15 to R-6 (the PLAIN BETA check, 54 runs), the figures (C-28 to C-31) and the related work (C-32).
- **Done (2026-11-23 14:16):**
  - `COPYFILE_DISABLE=1 tar -czf backups/term_project_2026-11-23c.tar.gz --exclude='term_project/.venv' term_project`, run in `CMPE583/`. This is the same command as C-24.
  - SHA-256: `42b7a69f0fd0d86c8a6064db89a32539ab5f142da41bba66bab92d3fc4c85cc3`, also in `term_project_2026-11-23c.tar.gz.sha256`. `shasum -c` says OK.
  - Size 25,804,485 bytes, with 24,011 entries.
- **Checked:**
  - **Entry count:** 24,011, the same as `term_project` without `.venv`.
  - **Restore test:** unpacked into a scratch folder; `diff -rq --no-dereference` against `term_project` reported no difference. The scratch copy was then deleted.
- **What it covers:** everything up to and including C-32. This entry is written after the archive, so it is not inside it.
- **Limits:**
  - **Absolute links.** `runs/T2_plain_beta/` holds 4 links to `runs/T1_tuning/PLAIN_BANDIT_b*`, and they are absolute paths. A copy restored somewhere else still points at the original folders, but those folders are inside the archive too.
  - **Same disk.** As with C-24, the archive is on the same disk as the project. A second copy elsewhere is the user's step.
- **Project files changed:** none, apart from this entry.

### C-34: Abstract, contributions and glossary drafted (3 versions, for the user to choose from)

- **The user's go-ahead (2026-11-23):** "Back up, then abstract" (step 7 of the plan).
- **New file:** `ABSTRACT_DRAFTS.md`. It holds 3 versions, each with title options, an abstract of 199-200 words and 4 contributions:
  - **A. Problem first:** starts from the phone's choice;
  - **B. Result first:** starts from the 800-phone finding;
  - **C. Question first:** starts from "does it help, and which parts matter?".

  It also has a shared glossary of 25 terms.
- **How it was checked:**
  - Each draft was fact-checked by a separate agent against `tests.csv`, `summary.csv`, C-25 and RELATED_WORK.md, and corrected. The checks found 11, 13 and 13 problems.
  - **The usual faults:** a service-time win said without "successful tasks only"; light load reported without PLAIN's lower failed % at 100-600 phones; the negative wipe result missing; "pre-registered", which is not true in the strict sense, because no outside registry was used.
  - The glossary check corrected 5 entries: Wilcoxon (it had described a sign test), Holm (its correction holds within one phone count and measure only), F, wipe, and edge server.
- **The user's choice (2026-11-23):** "A. Problem first".
  - **`ABSTRACT.md`:** version A, unchanged from its fact-checked text, plus the glossary.
  - **`ABSTRACT_DRAFTS.md`:** all 3 versions, kept for the record.
  - **Title (the user's choice, 2026-11-23):** "Phone, Edge or Cloud? A Forgetting Bandit for Task Offloading, Tested in EdgeCloudSim".
- **Not changed:** code, configs, runs, results.

### V-16: Cross-check of the whole project (2026-12-04)

- **The user's request (2026-12-04):** "Cross check everything and validate".
- **Data and environment, all PASS:**
  - **Environment:** the fingerprint now equals the final runs' for code, libraries, config and Java. Only the 4 logged scripts differ.
  - **Patch and self-checks:** `ORIGIN_DIFFS.patch` is unchanged, and both self-checks pass.
  - **Backups:** all 3 backup checksums are OK.
  - **Project against backup c:** identical, apart from C-33 and C-34.
  - **Rebuilds:** `analyze.py` and `plots.py`, rerun from the 1000 raw runs into a scratch folder, give byte-identical `summary.csv`, `tests.csv` and all 8 PNGs. `check_runs.py --final` gives the same output as V-14.
  - **Independent recount:** new code (numpy, brute-force exact Wilcoxon) matches 180 of 180 tests and 200 of 200 mean and CI cells.
- **Documents:**
  - **How:** 7 checker agents, each followed by a skeptic.
  - **Count:** 137 findings; 30 refuted, 107 confirmed (1 high, 24 medium, 82 low). The main ones were re-checked by hand.
  - **Report:** `CROSSCHECK_2026-12-04.md`.
  - **Most important:**
    - (A) PLAIN_BANDIT beats ours on both measures at 300-600 phones, and NETWORK_BASED at 500-600. The abstract, RELATED_WORK.md §1, the Pending lines and 2 captions leave this out.
    - (B) Our lead over PLAIN from 800 phones on comes from AR only. PLAIN fails fewer Health and Infotainment tasks at almost every load.
    - (C) Edge and cloud failures caused by moving almost never reach a decision: they are dropped, or wiped at the next choice. They are 31-78% of our failed tasks, so "every lost task scores 4" overstates. *[Corrected in C-35, 2026-12-04: "almost never" was not measured. By the code, most of these notes are dropped, or wiped at the phone's first choice from the new place, before they reach a decision; how many do was not counted (C-35, finding C).]*
    - (D) NO_FADE keeps the wipe, so "it never forgets" (figure 3 caption) is wrong.
  - **Also:** statistics wording in EXPERIMENT.md §2; the WAN limit is 25 transfers, not 25 phones; "the cloud mostly fails" is true only for RANDOM and UTILIZATION_BASED; CONFIG.md's AR "60%" should be about 40%; D-15's "inserted unchanged" is not exact; the assistant's own chat summaries had the same omissions.
- **Changed:** nothing, apart from this entry and the new report file. The fixes are proposals for the user to decide on.

### C-35: Findings A-K of the cross-check corrected (text only)

- **The user's choice (2026-12-04):** "Fix A–K now" (V-16, `CROSSCHECK_2026-12-04.md` §3).
- **Why:** the numbers were all right, but some sentences said more, or other things, than the numbers and the code show (V-16).
- **Not changed:** code, configs, runs, `summary.csv`, `tests.csv`, the figure images, `plots.py`, `ABSTRACT_DRAFTS.md` (it keeps the drafts as written).
- **Backup a, before any edit (2026-12-04 14:53):** `backups/term_project_2026-12-04a.tar.gz`. It covers everything up to V-16, including C-34. SHA-256 `b64c29cf8b3c59f52aee93e7410d451adc96117b550f5ce40ca979cc83569caf`; 25,834,775 bytes; 24,014 entries; `shasum -c` OK; restore test: no difference. It holds the full old text of every file changed here.
- **How it was done:**
  1. **Fact sheet.** Every number used was read again from `summary.csv`, `tests.csv` and, for the cloud loss shares, the raw `*_ALL_APPS_GENERIC.log` files (cloud line, failed ÷ (finished + failed), mean over seeds). The code facts were read again from the Java files.
  2. **Six editor agents, one per file** (ABSTRACT, RELATED_WORK, CAPTIONS, EXPERIMENT, IMPLEMENTATION, CONFIG). They all followed one written spec: the user's rules, the edit convention, the facts and a task list per file.
  3. **A skeptic agent per file** checked the diff against the data, the code and the spec. **One more agent** compared the same facts across all files.
  4. **The main session** read every finding and applied the fixes it accepted. It also wrote the LOG.md notes itself.
  - **Checker results:** 1 must-fix, 22 should-fix, 34 small. The must-fix: a CONFIG.md note said "2000 phones was never run", but R-1 timed stock tutorial2 at 2000 phones. It now says that our experiments never used 2000 phones.
- **Edit convention:**
  - **Deliverables, corrected in place:** `ABSTRACT.md`, `RELATED_WORK.md`, `runs/F1_final/analysis/plots/CAPTIONS.md`. Their old sentences are listed below, and the full old files are in backup a.
  - **Records, wrong text kept:** `EXPERIMENT.md`, `IMPLEMENTATION.md`, `CONFIG.md` and this log keep the wrong text. Each gets a *[Corrected in C-35, 2026-12-04: ...]* note, *[Added in C-35, 2026-12-04]* for items that were missing, or *[Updated in C-35, 2026-12-04: ...]* where a status line was brought up to date.
- **What was corrected, by finding:**
  - **A (light load):** PLAIN_BANDIT also beats ours on both measures at 300-600 phones, and NETWORK_BASED at 500-600. PLAIN_BANDIT fails fewer tasks at 100-600. Corrected in: the abstract, contribution 4, glossary rows FADING_BANDIT and PLAIN_BANDIT, RELATED_WORK.md §1, the captions of figures 1 and 5, and the Pending R-5 line (note).
  - **B (augmented reality only):** against PLAIN_BANDIT, ours' lead from 800 phones on comes from augmented reality tasks. PLAIN_BANDIT fails fewer Health and Infotainment tasks at almost every load (means; no per-app test was run). Added to: contribution 4, the PLAIN_BANDIT glossary row, RELATED_WORK.md §1, the captions of figures 1 and 8, and the Pending R-5 line (note).
  - **C (tasks lost by moving):** such a failure is reported for the place the task was sent from. Its note is dropped if the phone has already chosen from another place; otherwise the phone's first choice from the new place wipes it. So, by the code, most of these notes never reach a decision; how many do was not measured. They are 31-78% of our failed tasks. Corrected in: the abstract ("scores lost tasks"), contribution 2, glossary rows Failure score F and Wipe / page, the RELATED_WORK.md table and §4.4, and notes in IMPLEMENTATION.md §4.8 and §7.
  - **D (NO_FADE keeps the wipe):** the figure 3 caption, the Ablation glossary row, notes in R-5 and C-25 point 6, and a note in the IMPLEMENTATION.md §4.8 ablation table.
  - **E (NO_FAIL is faster on successful tasks at 800-1000 phones, where it fails about twice as many):** the figure 3 caption, contribution 4, the Failure score F glossary row, and a note on the IMPLEMENTATION.md §7 survivorship limitation.
  - **F (the cloud "mostly fails" only for RANDOM, 81.5%, and UTILIZATION_BASED, 75.3%, at 1000 phones):** ours loses 21.1% and NETWORK_BASED 1.9%. Corrected in: the Cloud glossary row, notes in IMPLEMENTATION.md §4.5 and §7, and a note under F-10 (measured with RANDOM).
  - **G (statistics wording):** notes after the confidence-interval and Wilcoxon sentences in EXPERIMENT.md §2.
  - **H (IMPLEMENTATION.md):** notes on "25 or more phones" (it is cloud transfers), "This is discounted UCB" (a clock-time variant) and "mostly dropped" (never measured).
  - **I (CONFIG.md):** notes on the AR share (about 40% on average; 60% only while active), the WLAN and WAN rows ("users" are transfers; the WLAN fails at 101 or more), and the 2000-phone numbers (1000-phone numbers added).
  - **J (LOG.md):** a note in D-15: one rationale sentence differs from the stored draft, and the plan is unchanged. The draft was checked against its `.sha256` and diffed against the entry. Also: notes on the Pending R-5 line, the Pending V-16 line (kept as written, with an update note) and the Pending "Not in any backup yet" line; a new Pending backup line; a note on the V-16 (C) bullet ("almost never" was not measured); a note on the D-11 "Phone range" line (F).
  - **K (EXPERIMENT.md §9.4):** added the C-29 door split (an extra explanatory measure, not a deviation), the R-6 PLAIN BETA check, all 8 figures and the later write-up work. Also marked the PLAIN BETA sentence as updated after R-6: that update had not been logged at the time (V-16, appendix row 154). Before it, the sentence ended "..., so it was probably not tuned well;" (backup term_project_2026-11-23b).
- **Changed beyond the per-file task list (same A-K facts, found by the editors or checkers):**
  - `ABSTRACT.md`: glossary rows WAN and WLAN ("users" are transfers, not phones; the WLAN counts edge transfers only, and cloud transfers count on the WAN); the FADING_BANDIT row's try-first rule stated exactly (V-16 appendix row 111, the same fact as finding L); the "Where used" cells of FADING_BANDIT (C-25 point 3 and C-35 added) and PLAIN_BANDIT (figure 8 and C-35 added).
  - `RELATED_WORK.md`: §1 "What we test": the wipe helps slightly at 100 phones (failed % only) and costs a little on both measures from 400 phones on (appendix rows 84 and 96; the same fact as the abstract and contribution 4); §1 bullet 1: MOBILE_UTIL beats ours on both measures at 1000 phones.
  - `CONFIG.md`: a §4 note on "With 25 users at one access point, the cloud door fails" and the line above it ("users" are cloud transfers in progress, not phones).
  - `IMPLEMENTATION.md`: the §4.5 "Counting users" note (transfers, not phones); the §4.5 WiFi note (fails at 101 or more transfers); the `_NO_FADE` table note (D); the §7 survivorship note (E).
  - `EXPERIMENT.md`: a §9.6 note pointing to V-16 and C-35.
  - `CAPTIONS.md`: "Besides MOBILE_UTIL" in the new figure 1 bullet; figure 3's "no fading" item says that ours halves old notes every 60 s.
- **Old text of the in-place edits** (the new text is in the files):
  - **`ABSTRACT.md`:**
    - line 4: "The abstract and the contributions below are the fact-checked text of version A, unchanged." This was kept, and a C-35 note was added after it.
    - the abstract: "scores every lost task as a fixed 4"; "At 100-500 phones, two edge-first rules beat ours on both measures, and PLAIN_BANDIT lost fewer tasks up to 600." It is still 199 words.
    - contribution 2: "Second, every lost task gets a fixed score of 4, on a scale where 1 is the app's average task time alone on the phone."
    - contribution 4: "At 100-500 phones the two edge-first rules beat ours on both measures, and PLAIN_BANDIT fails fewer tasks up to 600 phones. Removing the failure cost raised lost tasks at every load."
  - **`ABSTRACT.md` glossary:**
    - WLAN: "all phones at the same access point share its speed. When it is too crowded, the task fails for lack of WLAN bandwidth."
    - Cloud: "That link is what fails in a crowd, so by 1000 phones the cloud door mostly fails."
    - WAN: "Each user gets less speed when more phones at the same access point use it. With 25 or more users at one access point, the model's speed table runs out and the task counts as failed."
    - Failure score F: the same text without the two new sentences (moving; NO_FAIL speed).
    - Wipe / page: "Our learner keeps its edge and cloud notes on a separate 'page' for each place. When the phone moves to a new place, it starts a fresh page: [...] Late edge and cloud results from the old place are thrown away, but late phone results are still kept."
    - Ablation: "NO_FADE (never forgets)".
    - FADING_BANDIT: "tries each door once first, then uses UCB [...]; at light load (100-500 phones), EDGE_UTIL and UTILIZATION_BASED beat it on both measures, so there is no single winner." Where used: "All figures (blue, drawn on top); LOG.md C-25 point 1 (corrected headline)".
    - PLAIN_BANDIT: "It fails fewer tasks than ours at 100-600 phones; at 1000 phones, most of its failures are tasks sent to a phone that was already full." Where used: "Figures 1, 2, 5, 6, 7; IMPLEMENTATION.md §5; LOG.md C-25 points 8-9".
  - **`RELATED_WORK.md`:**
    - §1: "which the ablation found helps only at 100 phones"; "At light load (100-500 phones), the two edge-first rules (EDGE_UTIL, UTILIZATION_BASED) are better on both measures. PLAIN fails fewer tasks (100-600 phones), but it is faster only at 300-700 phones." Also new text after "every rival except MOBILE_UTIL".
    - §2 table: "edge/cloud failures reported after the phone has sent from a new place are dropped".
    - §4.4: "Notes sent from a place the phone has left are dropped (D-8). [...] How many are dropped this way was never measured."
  - **`CAPTIONS.md`:** figure 1: no light-load bullet and no B sentence (the old line "From 800 phones on, ours fails fewer tasks than every other rival." is kept); figure 3: "**no fading:** it never forgets;" and no NO_FAIL service-time sub-bullet; figure 5: "MOBILE_UTIL always fails the fewest tasks, but it is slower than ours up to 900 phones." and no "beaten on both" bullet; figure 8: no B bullets.
- **Left open on purpose:** 56 of the 82 low findings of V-16 (21 were fixed here; 5 more were only about the assistant's chat answers and were answered in chat). For example "1.5-2.2", the 95% confidence-interval glossary row, "BETA 0.01 helps at 200-600", RANDOM "only because", stale file lists. The abstract paragraph has no augmented-reality qualifier, and it no longer says that PLAIN_BANDIT lost fewer tasks at 100-200 phones, because it is at 199 of 200 words; contribution 4 and the PLAIN_BANDIT glossary row carry both. Also left: the CONFIG.md §4 "Where" cells still cite old code line numbers (347-363, 366-382); the code is now at 368-385 and 387-399.
- **Backup b, after these edits (2026-12-04 15:33):** `backups/term_project_2026-12-04b.tar.gz`, made with the same command as backup a. SHA-256 `96b4f99b79285003b790d1a64131820e247dc0afc657168ce25cee1555a4949e`; 25,840,251 bytes; 24,014 entries, the same as `term_project` without `.venv`; `shasum -c` OK; restore test: no difference. It covers all of C-35 except this bullet, which was written after the archive. Same disk as the project; a second copy elsewhere is the user's step.

### C-36: The remaining low findings of the cross-check corrected (text only)

- **The user's choice (2026-12-04):** "Fix low findings": the low rows of the V-16 appendix (`CROSSCHECK_2026-12-04.md` §4) that C-35 left open.
- **Why:** as in C-35. The numbers in the tables were right, but some sentences were stale, unclear, or said a little more than the data and the code show.
- **Not changed:** code, configs, runs, `summary.csv`, `tests.csv`, the figure images, `plots.py`, `ABSTRACT_DRAFTS.md` (it keeps the drafts as written), and the text of the C-35 and V-16 entries.
- **State before any edit:** backup b (C-35), `backups/term_project_2026-12-04b.tar.gz`. It holds the old text of every line changed here in `term_project`; only its LOG.md has C-35's last bullet (Backup b) still as "see below", because that bullet was filled in after the archive. The memory file is the assistant's own notes, outside `term_project`, and is in no backup.
- **How it was done:**
  1. **Fact sheet.** Extra numbers were read again from `summary.csv`, `tests.csv`, `analysis_C20/summary.csv` (the tables from before C-22), the raw `*_ALL_APPS_GENERIC.log` files, the `time.txt` files of the tuning runs, and the Java code.
  2. **Seven editor agents, one per file** (ABSTRACT, RELATED_WORK, CAPTIONS, EXPERIMENT, IMPLEMENTATION, CONFIG, LOG), all following one written spec: the user's rules, the C-35 edit convention, the known errors in the proposed fixes, and the rows for each file.
  3. **A skeptic agent per file** checked each diff against the data, the code and the spec. **One more agent** compared the same facts across all files.
  4. **The main session** read every finding, applied the fixes it accepted, made a few more changes (listed below), and changed the memory file itself.
  5. **A final check by 2 agents** (the deliverables; the records and this entry) against the pre-edit copies and the data: 0 must-fix. Its should-fix points were applied: this entry's record of rows 149 and 179, the wording on backup b, and three bookkeeping places this entry had not listed. So were 4 of its 6 small points (figure 2 and figure 4 captions, the [2] sentence, the V-10 source in an IMPLEMENTATION.md note); the other 2 are under "Left as it is".
  - **Checker results:** 3 must-fix, all fixed before this entry was written:
    - an `EXPERIMENT.md` §9.1 note used the fitted 2775 s as if it were a measured time. It was rewritten and moved to the "Every event is logged in LOG.md R-4" line;
    - a `CONFIG.md` §7 note said that only our phone and cloud settings match sample_app3. Its `edge_devices.xml` and its network lines match ours too;
    - the notes on R-5 "Door shares" and C-22 "Why" named only `analysis_C20/summary.csv`. One of their numbers (0.053% at 700 phones) comes from `analysis/summary.csv`. Both files are now named.
- **Edit convention:** as in C-35. Deliverables (`ABSTRACT.md`, `RELATED_WORK.md`, `CAPTIONS.md`) are corrected in place; their old text is below. Records keep the wrong text and get *[Corrected in C-36, 2026-12-04: ...]*, *[Added in C-36, 2026-12-04: ...]* or, on a status line, *[Updated in C-36, 2026-12-04: ...]* notes. Inside the fenced folder tree of `IMPLEMENTATION.md` §1, notes do not render: the new tree lines were added inside the block, and the note naming them is directly below it.
- **What was corrected, by appendix row** (row = line number in `CROSSCHECK_2026-12-04.md`):
  - **`ABSTRACT.md` (in place):** 110 and 151 (contribution 1: what the network-model fix repairs); 109 (glossary rows Door and the other rules: which rules use 2 doors, and that our RANDOM uses 3); 113 (95% confidence interval: plain meaning); 114 (Service time: no untested "only because" for RANDOM); 115 and 116 ("Where used" cells); 148 (Failure score F: "about 1.6-2.2"). The line-4 note lists the 11 glossary rows changed.
  - **`RELATED_WORK.md` (in place):** 143 (§3.1: R-6 tried only 200, 600 and 1000 phones); 144 (line 6: how reference [2] was checked).
  - **`CAPTIONS.md` (in place):** 150 (what PLAIN_BANDIT is); 148 (figure 3: "about 1.6-2.2"; row 179 quotes the same line, but its own fix, the NO_FAIL service-time sentence, was already made in C-35, finding E); 147 and 178 as one fix (figure 3, fading: means with sizes); 149 (figure 3, the wipe: sizes, and the 100-phone result); 145 (colours of figure 4; figure 6's gray sentence narrowed).
  - **`CONFIG.md` (notes):** 117, 119, 120, 122, 123, 124, 125, 126, and the old code line numbers in the §4 WLAN and WAN "Where" cells (left open in C-35).
  - **`EXPERIMENT.md` (notes):** 152, 155, 156, 157, 158.
  - **`IMPLEMENTATION.md` (notes; 8 lines added to the §1 tree):** 127, 128 with 165, 130 with 163, 131 with 164, 132, 133, 134, 135, 136, 137, 138, 139, 140 with 162.
  - **`LOG.md` (notes):** 148 (C-31), 162 (C-25 point 8 and the Pending "PLAIN BETA check" line), 166 (R-5 "Door shares", C-22 "Why"), 167 (R-5 table and NO_WIPE bullet), 168 (V-13), 169 (Pending "Final runs": Stop 1, not a pause), 171 (Pending "Results before C-10").
  - **Memory file** (`project_edge_offloading_term_project.md`, outside `term_project`): rows 99-105 (stale status lines, the pilot seeds line, the "0.012*" reading rule).
- **Wrong numbers in the proposed fixes, found before writing** (the right values were used):
  - Row 149: the direction was right, but the proposal's percentages used NO_WIPE as the base (ours fails 3-14% more tasks and is 1-3.6% slower). With ours as the base, as "fails fewer than ours" needs: NO_WIPE fails 3-12% fewer tasks than ours from 400 phones on (0.04-0.55 points), and its successful tasks are about 1-3.5% faster (0.03-0.25 s).
  - Row 147: "0.76 s" is 0.75 s. At 1000 phones NO_FADE takes 8.5669 s and ours 7.8121 s, a gap of 0.7548 s.
  - Row 148: "1.5-2.2" is 1.55-2.21 (1.554 at 200 phones, 2.208 at 700), so "about 1.6-2.2".
  - Row 152: "1300-2100 s" is wrong at both ends. The tuning runs at 1000 phones took 1430-2935 s, run by run (`runs/T1_tuning/*/n1000_*/time.txt`, "real"); the means were 1863 s (R-2) and 2240 s (R-3). The 2775 s in R-4 is a value from the fitted curve.
  - Row 133: only ours' 6.6% was measured again after the C-10 fix (V-10). PLAIN_BANDIT's 16.1% is the F-13 table's value and was never rerun.
  - Row 134: the proposal left out the ablation versions' extra counts: NO_FADE +27, NO_WIPE +41, NO_FAIL +157 (V-10 table).
  - Row 126: our run length is not tutorial2's (C-2).
  - Row 167: the proposal's gaps hold for NO_WIPE only. For PLAIN_BANDIT in the R-5 table the mean gaps are 0.16-0.69 points (100-600 phones) and 4.0-6.8 points (800-1000).
  - Row 166: "0.008-0.154%" is right, but for EDGE_UTIL only up to 600 phones. From 700 phones it really uses the phone: in 1 of 10 runs at 700, in all 10 from 800.
- **Changed beyond the per-file task list (same facts, found by the checkers or the main session):**
  - `ABSTRACT.md`: the UCB and BETA glossary row ("only at light and middle load" became "at 200 and 600 phones but worse at 1000"); the "Where used" cells of PLAIN_BANDIT, MOBILE_UTIL and the other rules now list every figure that shows them (checked in `scripts/plots.py`: figures 1, 2 and 4-8 draw all 7 policies, figure 7 as rivals).
  - `EXPERIMENT.md` §9 (the PLAIN caveat) and LOG.md R-6 ("The gain is only at light and middle load"): notes that only 200, 600 and 1000 phones were tried.
  - `LOG.md`: R-4 (the 2775 s and "1300-2100 s"); R-5 NO_FAIL bullet ("because" was not tested); C-25 point 1 (RANDOM "only because" was not tested).
  - `IMPLEMENTATION.md` §4.9: "byte-identical" means identical apart from line 7 of each `*_ALL_APPS_GENERIC.log`, which `scripts/same.sh` ignores.
  - `CONFIG.md` intro: the values not explained in the file are named (among them each place's x_pos).
  - `CAPTIONS.md` figure 2: the RANDOM sentence no longer states a cause (the same fact as row 114).
  - Bookkeeping: an *[Updated in C-36]* note on the Pending "Cross-check (V-16)" line; a new Pending line for backup `term_project_2026-12-04c`; a new C-36 row in `IMPLEMENTATION.md` §8.
- **Code line numbers in `CONFIG.md` §4:** the new notes give 368-385 for the WLAN code and 387-404 for the WAN code in `phone_edge_cloud/SampleNetworkModel.java`. C-35 wrote "387-399": that is the WAN download function alone; 401-404 is the upload function, which calls it. Both are right; the C-35 text is unchanged.
- **Reference [2] (row 144), checked 2026-12-04:** `EdgeCloudSim/doc/EdgeCloudSim_ModellingGuide.pdf` in our clone. Its title page reads "Modelling and Simulation of Edge Computing Environments", by Cagatay Sonmez, October 2025; `pdfinfo` gives a creation date of 2025-10-22. Both match [2]. The C-32 record does not mention a separate check of [2], so `RELATED_WORK.md` line 6 now dates this check to C-36.
- **Figure 4 (row 145):** not redrawn. Text option: its caption now says that the door shades are one blue ramp and that the middle shade, the blue of ours elsewhere, means the edge there (`plots.py` DOORS: phone `#86b6ef`, edge `#2a78d6`, cloud `#104281`).
- **Old text of the in-place edits** (the new text is in the files; whole files in backup b):
  - **`ABSTRACT.md`:**
    - line 4: no C-36 note (the C-35 note is unchanged).
    - contribution 1: "It includes a fix to tutorial3's network model, which ignored results travelling back to the phone."
    - Door: "Most of the professor's rules use only 2 of the 3 doors."
    - Failed %, Where used: "Figures 1, 5, 6, 8; CAPTIONS.md common definitions; EXPERIMENT.md §2".
    - Service time: "RANDOM looks fast at 900-1000 phones only because it fails 27-28% of them." Where used: "Figures 2 and 5; CAPTIONS.md; EXPERIMENT.md §2".
    - 95% confidence interval: "Put simply, it shows how far the average could plausibly move if we repeated the whole experiment with new seeds." Where used: "Error bars in Figures 1, 2, 3, 5; summary.csv; EXPERIMENT.md §2".
    - Wilcoxon signed-rank test, Where used: "Figure 7 (every test in one grid); tests.csv; EXPERIMENT.md §2".
    - UCB and the exploration bonus (BETA): "A later check on the pilot seeds found 0.01 better for PLAIN_BANDIT, but only at light and middle load."
    - Failure score F: "that learner fails 1.5-2.2 times as many tasks as ours".
    - FADING_BANDIT, Where used: "All figures (blue, drawn on top); LOG.md C-25 point 1 (corrected headline) and point 3 (light load); LOG.md C-35 (V-16 findings A, B)".
    - PLAIN_BANDIT, Where used: "Figures 1, 2, 5, 6, 7, 8; ..."; MOBILE_UTIL, Where used: "Figures 1, 2, 5, 8; ...".
    - The other rules: "Fixed rules with the professor's published thresholds, not tuned. RANDOM picks each door 1/3 of the time." Where used: "Figures 1, 2, 4, 5, 8 (overlap footnote); ...".
  - **`RELATED_WORK.md`:**
    - line 6: "Every reference below was matched against its DOI record (Crossref) or its arXiv page."
    - §3.1: "That helps PLAIN at 200-600 phones but hurts it at 1000, so our heavy-load lead stays."
  - **`CAPTIONS.md`:**
    - PLAIN_BANDIT: "**PLAIN_BANDIT** is the UCB bandit of the professor's sample_app5."
    - figure 3: "**Switching off the failure count** raises failed tasks 1.5-2.2 times at every load"; "**Fading costs a little at light load and helps under heavy load:**"; "failed %: ours is worse at 100-500 phones and better from 700;"; "service time: ours is worse at 100-600 and better from 800."; "the learner without it is slightly but significantly better on both measures, so the wipe costs a little. [...] At 100 phones the wipe helps slightly on failed %."
    - figure 2: "Only successful tasks are timed. So RANDOM, which fails 27-28% at 900-1000 phones, looks fast there."
    - figure 4: no colour bullet.
    - figure 6: "Gray is used, not colour, because each colour already means a policy in the other figures."
- **Left as it is, on purpose:**
  - The softer wipe wording elsewhere ("hurt slightly" in the abstract, "costs a little" in contribution 4, the Wipe glossary row, `RELATED_WORK.md` and `IMPLEMENTATION.md` §7). In points it is small: 0.04-0.55. Only the figure 3 caption gives the sizes.
  - LOG.md C-25 point 8, "A better BETA would most likely help PLAIN at light and middle load": the D-15 / R-6 bullet right below it, with its C-36 note, already corrects it.
  - `ABSTRACT_DRAFTS.md`: the drafts still say "1.5-2.2" and "only because"; it is the archive of the drafts as written.
  - Rows 173-177 were about the assistant's chat answers, not files.
  - From the final check: the figure 3 caption calls the wipe's cost significant with no "slightly"; it gives the sizes, so no adjective is needed there. The new `scripts/tune_plain_beta.sh` line in the `IMPLEMENTATION.md` §1 tree is out of line with the other descriptions (2 columns), because the name is longer than the others and the old lines must not change.
- **Backup c, after these edits (2026-12-04 16:30):** `backups/term_project_2026-12-04c.tar.gz`, made with the same command as backups a and b. SHA-256 `6fde6aca09d5bd12f41077ee21b9324b5f18acb9b0af6c4e9f8998b56b8faa4c`; 25,848,639 bytes; 24,014 entries, the same as `term_project` without `.venv`; `shasum -c` OK; restore test: no difference. It covers all of C-36 except this bullet, which was written after the archive. Same disk as the project; a second copy elsewhere is the user's step.

### C-37: A post-hoc estimate of the phone's energy (analysis only, 2026-12-07)

- **Why:** on 2026-12-07 the user asked why battery use was never measured. Answer from the records: EdgeCloudSim has no phone energy model (tutorial2's README mentions energy, but its code computes none), and D-14.2 offered only failed %, service time or one combined score; energy was never an option. MOBILE_UTIL's result made the gap visible. Of two options (estimate from the existing result files, or add energy logging and rerun the 1000 runs, about 35 h), the user chose the estimate ("Tahmini hesapla").
- **What:** new `scripts/energy.py` (standard library; `--self-test` checks a hand-computed example). Output: `runs/F1_final/analysis/energy/energy.csv` and `energy_report.txt`.
- **Model:** K. Kumar and Y.-H. Lu, "Cloud Computing for Mobile Users: Can Offloading Computation Save Energy?", IEEE Computer 43(4):51-56, 2010, p. 52, checked in the paper on 2026-12-07: P_c ≈ 0.9 W computing, P_i ≈ 0.3 W idle, P_tr ≈ 1.3 W sending or receiving (equal "for the purpose of this analysis"), example values of a 400-MHz HP iPAQ PDA. A phone task costs P_c × (app's mean length ÷ 4000 MIPS); an edge or cloud task costs P_tr × (service time − processing time) + P_i × processing time, per app and door from the `*_<APP>_GENERIC.log` files. The estimate is also given with each power halved and doubled.
- **Caveats (also in the script header):** an estimate, not a simulation; the powers are a 2010 PDA's, not our phone's; only successful tasks are in the denominator, and lost tasks are charged nothing (lower bound) or as much as a success of the same app and door (upper bound); MAN time of remote-edge tasks counts as radio time; base power, screen and app are left out; no statistical test.
- **Result (base powers, means over 10 seeds, J per successful task):** ours 1.59 at 100 phones, 2.55 at 600, 4.17 at 1000; MOBILE_UTIL 2.57-2.69 at every load; PLAIN_BANDIT 2.22 at 100, 2.04 at 1000; EDGE_UTIL and UTILIZATION_BASED 0.71 at 100, 5.12 and 6.34 at 1000; NETWORK_BASED 2.89-7.07; RANDOM 2.44-4.88. So MOBILE_UTIL uses about 1.6 times ours' energy at 100 phones, about the same at 600-700, and about 0.64 times at 1000. The sign depends on the compute power: with P_c halved MOBILE_UTIL is cheaper than ours at every load, with P_c doubled it is dearer at every load. Ours costs more at heavy load because offloaded tasks wait longer (idle power) and transfers take longer. The upper bound keeps ours below MOBILE_UTIL and PLAIN_BANDIT at 100 phones and above both at 1000 (at 1000 it puts MOBILE_UTIL, 2.69, just under PLAIN_BANDIT, 2.71).
- **Not changed:** no run, config, `sim_project` file, `summary.csv`, `tests.csv` or figure. The slides are outside `term_project` (`CMPE583/structure_figures`).

### C-38: Energy estimate redone with measured 2010s-2020s phone values (analysis only, 2026-12-07)

- **Why:** the user found C-37's 2010 PDA values weak and asked for a deep search for better references ("a phone cannot spend more energy downloading or uploading something than doing the work itself"). Four searches and a report: `CMPE583/reports/Offloading için telefon güç değerleri.md` (notes in `CMPE583/research_notes/`). Its finding: the Kumar & Lu values describe a 400-MHz PDA with no measurement method, the common κ = 10^-28 has no traceable source, and whether offloading saves energy depends on link speed: with the values below, break-even is about 26,700 ÷ R instructions per byte moved (R in Mbps), so our tasks always win above about 28 Mbps and always lose at 1 Mbps. The user's claim therefore holds on fast links, not on a crowded WAN (1.3 Mbps at 25 transfers).
- **What changed:** `scripts/energy.py` now uses a whole-phone model (C-37's model is kept as the "kl2010" variant): E = P_base × service time + P_cpu × (app's mean length ÷ 4000 MIPS) for a phone task, or P_tx × t_up + P_rx × t_down + 2 × E_tail for an edge or cloud task; t_up and t_down split the logged transfer time by the app's mean upload and download sizes. Values (report's recommended set): P_base 0.15 W (screen off, wakelock, WiFi power-save; Pixel 6-9 power profiles and 2010-2015 measurements), P_cpu 1.5 W above idle (Halpern, Zhu & Reddi, HPCA 2016, Galaxy S4-S6), P_tx 1.5 W and P_rx 1.0 W above the associated baseline (Liu & Choi 2023, Galaxy S10, Wi-Fi 6), E_tail 0.08 J per transfer (about 0.2 s at 0.4 W; Huang 2012, Ding 2013, Saha 2016). Ranges tried one at a time: P_base 0.05-0.3, P_cpu 0.9-3.5, P_tx 1.0-1.6, P_rx 0.6-1.3, E_tail 0.03-0.17; screen on: P_base 0.75 W. `--self-test` passes.
- **Result (main values, means over 10 seeds, J per successful task):** ours 1.96 at 100 phones, 2.90 at 600, 4.60 at 1000; MOBILE_UTIL 5.13-5.23 at every load; PLAIN_BANDIT 3.11 at 100, 4.25 at 1000; EDGE_UTIL and UTILIZATION_BASED 0.64 at 100, 4.78 and 5.13 at 1000; NETWORK_BASED 3.0-5.5; RANDOM 3.7-6.6. MOBILE_UTIL costs 1.14-2.62 times ours' energy, more at every load; this holds in every variant except P_cpu = 0.9 W (0.88-2.01, cheaper than ours only at the heaviest load). PLAIN_BANDIT costs 0.92-1.59 times ours (cheaper only at heavy load). The edge-only rules are the cheapest at light load (0.33 times ours at 100 phones). Ours' energy rises with load because tasks wait longer and transfers slow down.
- **Caveats:** as in C-37 (estimate, not simulation; lower and upper bounds for lost tasks; MAN time counted as radio time; no test), plus: no peer-reviewed measurement of a 2020s phone's single core or 802.11ac transmit exists, so these are 2013-2019 values; the screen state changes P_base most.
- **Not changed:** no run, config, `sim_project` file, `summary.csv`, `tests.csv` or figure.

### C-39: Project published to GitHub (2026-12-12)

- **Why:** the user asked to put the important project files in a new GitHub repository and then delete the local copies: "proje ile alakalı önemli şeyleri githuba repo oluştur oraya yükle sonra da sil". The user chose a public repository with the code, settings, documents and all run results.
- **What:** everything in `term_project/` except `.venv/` (the Python environment) and `.DS_Store` files, plus a new `README.md` and `.gitignore`. Not included (they were never part of `term_project/`): the slides, the talk script, the research notes and the rehearsal recordings.
- **One change:** the 4 links `runs/T2_plain_beta/PLAIN_BANDIT_b{0.1,0.25,0.5,1}` pointed to an absolute path on this Mac. They now point to `../T1_tuning/PLAIN_BANDIT_b*`, the same folders, so they work in any copy. No result file changed.
- **Commit e-mail:** GitHub's no-reply address of the account, so no personal e-mail is published.

### Pending

- **Tuned values:** frozen (D-13, C-18).
- **Final runs:** started 2026-10-27 10:11:26, paused at 10:29:36 (battery) *[Corrected in C-36, 2026-12-04: this was Stop 1 in R-4, not a pause like Pauses 1-4, where the runs were only frozen. The user asked to stop because the Mac was on battery. 1 run had finished; the 7 runs in progress were stopped and made again from the start at Restart 1.]*, running again from 13:24:31, frozen 18:21:55 (Pause 1, 107 of 1000 done), running again 2026-10-28 01:03:49 (Continue 1), frozen 07:30:07 (Pause 2, 310 of 1000 done, 3 seeds complete), ended by the session's end (Stop 2), running again 2026-10-29 00:44:00 (Restart 2), frozen 09:00:18 (Pause 3, 523 of 1000 done, 5 seeds complete), running again 2026-10-30 00:54:11 (Continue 2), frozen 09:00:01 (Pause 4, 744 of 1000 done, 7 seeds complete), ended by the session's end (Stop 3), running again 2026-11-05 00:58:52 (Restart 3), and **all 1000 finished at 2026-11-05 08:05:11, 0 failed** (R-4 End). The freeze was undone afterwards (C-21).
- **V-14 (2026-11-05):** environment after = before (PASS). Result checks: 12 PASS and 2 FAIL (14 checks; first logged as 13 PASS, corrected in C-25). Both FAILs are explained by how `SimLogger` files unfinished tasks; they are not wrong runs. FAIL 2 is also proved by a rerun with one extra print (`runs/V14_fail2_proof`): results identical, exactly one warm-up AR task stuck on a cloud VM, and 0 for the FADING_BANDIT controls. The user accepted both explained FAILs ("Accept, go V-15").
- **V-15 (2026-11-05):** 10 random final runs (draw seed 20261105), rerun from the frozen code, are identical: 10 of 10 runs, 80 of 80 files.
- **Freeze undone (C-21, 2026-11-05):** permissions restored (143 of 143), Java unpinned, contents unchanged.
- **R-5 (2026-11-05):** tables and tests in `runs/F1_final/analysis/`. The hand recount of FADING_BANDIT at 1000 phones matches. From 800 phones on, FADING_BANDIT fails fewer tasks than every rival except MOBILE_UTIL, which keeps most tasks on the phone and is better on both measures at 1000 phones (headline corrected in C-25). At light load (100-500), EDGE_UTIL and UTILIZATION_BASED are better than ours on both measures, and PLAIN_BANDIT and MOBILE_UTIL fail fewer tasks; MOBILE_UTIL is much slower. In the ablation, removing the wipe makes it slightly better from 400 phones on. *[Corrected in C-35, 2026-12-04: at 100-600 phones PLAIN_BANDIT (300-600) and NETWORK_BASED (500-600) are also better than ours on both measures, and PLAIN_BANDIT fails fewer tasks at 100-600 phones. Against PLAIN_BANDIT, ours' lead from 800 phones on comes from augmented reality only: at 1000 phones ours fails 7.87% of its augmented reality tasks and PLAIN_BANDIT 25.45%, while PLAIN fails fewer Health and Infotainment tasks at almost every load (V-16, findings A and B).]*
- **Door shares (C-22):** now over done + failed (the user chose option B). Analysis rerun; only the share rows changed.
- **Plots (C-23, C-28, C-30, C-31):** 8 figures in `runs/F1_final/analysis/plots/` (png and pdf), with captions in `CAPTIONS.md`, drawn by `scripts/plots.py` with matplotlib in `term_project/.venv`:
  1. failed %;
  2. service time;
  3. ablation;
  4. doors;
  5. trade-off;
  6. failure reasons;
  7. every test in one grid;
  8. per app.
- **"No VM room" split by door (C-29):** 300 new summary rows; tests unchanged.
- **Backup (C-24, 2026-11-23 10:03):** `CMPE583/backups/term_project_2026-11-23.tar.gz` and its `.sha256`; the restore test showed no difference. It was taken before the C-24 to C-26 text edits; `term_project_2026-11-23b.tar.gz` was taken after them. It is on the same disk, so a second copy elsewhere is the user's step.
- **Claims corrected (C-25, 2026-11-23):** in R-5, the headline, the `0.012*` reading rule, the light-load sentence, the meaning of "tie", the MOBILE_UTIL gap at 1000 phones (median against mean), the ablation ranges and a survivorship caveat. Also corrected: the V-14 check count (12 of 14 PASS). Two PLAIN_BANDIT caveats were added: its BETA scale, and its "no VM room" failures, which are on the phone.
- **What happened, and limitations (C-26, 2026-11-23):** `EXPERIMENT.md` §9 and `IMPLEMENTATION.md` §7.
- **PLAIN BETA check (D-15, C-27, R-6, 2026-11-23):** 54 pilot runs, 0 failed, environment unchanged. The best value is BETA = 0.01: better at light and middle load only. It would probably turn the 200-phone service-time tie into a PLAIN win, and it doubles PLAIN's failed-% lead at 600. *[Corrected in C-36, 2026-12-04: only 200, 600 and 1000 phones were tried (R-6), so "light and middle load" means 200 and 600 phones. The doubling is on the 3 pilot seeds only, with no test: PLAIN's failed-% lead over ours at 600 phones went from a mean of 0.35 to 0.78 points.]* At 1000 phones a smaller BETA makes PLAIN worse, so our heavy-load lead over PLAIN is not caused by its BETA. Report only: the final tables are unchanged.
- **Figure 5 (C-28, 2026-11-23):** the trade-off plot, failed % against service time at 600, 800 and 1000 phones.
- **Related work (C-32, 2026-11-23):** `RELATED_WORK.md`, checked by skeptic agents. Forgetting is not new (TOD, Sisyphus, sliding-window UCB); the combination and the EdgeCloudSim test are.
- **Backup (C-33, 2026-11-23 14:16):** `backups/term_project_2026-11-23c.tar.gz`, covering everything up to C-32; the restore test showed no difference. Same disk.
- **Cross-check (V-16, 2026-12-04):** data, tables, figures and environment all pass; 0 mismatches in an independent recount. There are 107 confirmed text findings in `CROSSCHECK_2026-12-04.md`, and the fixes wait for the user's choice. The most important: PLAIN_BANDIT beats ours on both measures at 300-600 phones (NETWORK_BASED at 500-600); the lead over PLAIN from 800 phones on is AR only; mobility failures almost never reach a decision. This qualifies the R-5 line above. *[Updated in C-35, 2026-12-04: the user chose "Fix A–K now", and findings A-K are fixed in C-35; the other low findings stay open. "AR only" means the lead comes from augmented reality tasks only. "Almost never reach a decision" was not measured: by the code, most edge and cloud failures caused by moving never reach a decision, and how many do was not counted.]* *[Updated in C-36, 2026-12-04: the user chose "Fix low findings", and the remaining low findings are fixed in C-36, except those it lists as left on purpose.]*
- **Not in any backup yet:** C-34 (`ABSTRACT.md`, `ABSTRACT_DRAFTS.md`) and V-16 (`CROSSCHECK_2026-12-04.md`). Backup c covers up to C-33. *[Corrected in C-35, 2026-12-04: backup a (`backups/term_project_2026-12-04a.tar.gz`, 2026-12-04 14:53) covers everything up to V-16, C-34 included. Backup b holds the C-35 edits; see the next line.]*
- **Backups a and b (C-35, 2026-12-04):** a = before the C-35 edits, b = after them (details in C-35). Same disk; a second copy elsewhere is the user's step.
- **Backup `term_project_2026-12-04c` (C-36, 2026-12-04):** taken after the C-36 edits (details in C-36). Same disk; a second copy elsewhere is the user's step.
- **Next (the plan of 2026-11-23):** ~~related work~~ (done, C-32), ~~abstract~~ (C-34: version A and its title chosen), slides (Dec 5-11), doc cleanup, rehearsal, and the final freeze on Dec 17.
- **Phone energy (C-37, model redone in C-38, 2026-12-07):** a post-hoc estimate from the existing results, `runs/F1_final/analysis/energy/`; not simulated, not tested. Main values now from measured 2013-2019 phones (C-38); MOBILE_UTIL costs 1.14-2.62 times ours' energy.
- **Not frozen any more (C-21):** files are editable and Java is unpinned. Any edit must be logged, and any new run needs its own environment record.
- **Results before C-10:** V-8's failure rates include F-13's error. Final runs use `sim_project`, so they will not. *[Corrected in C-36, 2026-12-04: the final runs used `sim_project`, which has the C-10 fix, so they do not have F-13's error.]*
