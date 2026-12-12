# How the simulation is built

This document explains **every piece of code** in our term project, in plain words. Read it together with:

- `LOG.md`: **why** each thing was decided (D-n), changed (C-n), found (F-n) or checked (V-n, R-n).
- `CONFIG.md`: what every number in the config means.
- `sim_project/ORIGIN_DIFFS.patch`: the **exact lines** we changed, against the professor's original files.

The study question: a phone has a task to run. It can open one of **three doors**: run the task on the phone itself, send it to an edge server near the phone, or send it to the cloud far away. Which door should it pick so the task finishes fast and is not lost? We compare the professor's rules with two learners. One is the professor's own bandit. The other is ours: it remembers recent results better, punishes lost tasks, and starts a fresh page when the phone moves.

---

## 1. The project folder

The code lives in `term_project/sim_project/`, a standalone project (LOG.md C-9). It does not need the original EdgeCloudSim clone to build or run.

```
term_project/
  config/                  our 3 config files (default_config.properties, applications.xml, edge_devices.xml)
  scripts/run.sh           runs one simulation folder
  scripts/same.sh          compares two result folders file by file
  scripts/summary.sh       one line per policy: failed %, service time, door shares
  scripts/tune.sh          makes and runs all tuning runs (Section 9)
  scripts/pick.py          applies the tuning rule to the tuning runs (Section 9)
  scripts/env_manifest.sh  fingerprints of every file the runs depend on (C-20, Section 10)
  scripts/final.sh         runs the 1000 final runs (C-20, Section 10)
  scripts/check_runs.py    checks the final runs, PASS or FAIL (C-20, Section 10)
  scripts/analyze.py       the statistics: tables and tests (C-20; changed in C-22, C-29)
  scripts/plots.py         the 8 result figures (C-23; figures 5-8 added in C-28, C-30; style in C-31)
  scripts/tune_plain_beta.sh runs the PLAIN_BANDIT BETA check (C-27, LOG.md D-15)
  scripts/energy.py        post-hoc estimate of the phone's energy (C-37)
  requirements-plots.txt   exact versions of matplotlib and its helpers, for plots.py (C-23)
  .venv/                   Python environment with matplotlib, for plots.py (C-23)
  runs/                    every run we made, each with its config, run.log, time.txt, out/
  sim_project/
    src/edu/boun/edgecloudsim/
      core/ cloud_server/ edge_client/ edge_orchestrator/ edge_server/
      mobility/ network/ task_generator/ utils/      <- the professor's core, unchanged except 1 line in utils/SimLogger.java
      applications/phone_edge_cloud/                 <- our app: 8 files
    lib/                   cloudsim-7.0.0-alpha.jar, commons-math3-3.6.1.jar, colt.jar
    build.sh               compiles everything into bin/
    COPY_MANIFEST.sha256   fingerprints of every file at the moment of copying
    ORIGIN_DIFFS.patch     our lines against the professor's originals
    make_patch.sh          remakes ORIGIN_DIFFS.patch after any code change
    LICENSE                GPL-3.0, from EdgeCloudSim
```
*[Added in C-36, 2026-12-04: the 8 lines after `scripts/pick.py` were missing from this tree: 6 scripts (C-20, C-23, C-27), `requirements-plots.txt` and `.venv/` (C-23). The other lines are unchanged.]*

**Where every file came from:**
- **The core packages and LICENSE** come straight from git commit `83969dd` of the EdgeCloudSim clone (`git archive`), so they are exactly the professor's committed code.
- **The 3 libraries** come from the same commit. Their SHA-256 fingerprints match the clone's own `lib/SHA256SUMS`.
- **The other 3 libraries** (weka, mtj, jFuzzyLogic) are left out. Only sample_app4 and sample_app5 use them, and we do not.
- **`COPY_MANIFEST.sha256`** was written right after copying. `shasum -a 256 -c COPY_MANIFEST.sha256` shows what changed since then:
  - in the core, only `utils/SimLogger.java`, our one-line fix (Section 4.9);
  - in our app, `FadingBandit.java`, `MultiArmedBanditHelper.java` and `SampleEdgeOrchestrator.java`, where BETA became a setting (C-12).
- **`ORIGIN_DIFFS.patch`** is remade with `bash make_patch.sh > ORIGIN_DIFFS.patch` after every code change, so it always matches the code.

## 2. Build and run

```bash
sh /Users/ayberkkarataban/CMPE583/term_project/sim_project/build.sh
```

```bash
sh /Users/ayberkkarataban/CMPE583/term_project/scripts/run.sh phone_edge_cloud <run folder> <seed>
```

- **A run folder** holds the 3 config files. `run.sh` writes the results to `<run folder>/out/`, the console to `run.log`, and the wall time and memory to `time.txt`.
- **The seed** is passed as `-Dedgecloudsim.seed`. The same seed gives exactly the same tasks and moves.
- **Learner settings:** `-Dlearner.h=<seconds>`, `-Dlearner.F=<cost>` and `-Dlearner.beta=<bonus strength>`. The defaults are the frozen, tuned values: h = 60, F = 4 and BETA = 0.1 (D-13). BETA applies to both learners; h and F only to ours. Pass them with `JOPTS`, for example `JOPTS="-Dlearner.h=30 -Dlearner.beta=0.5" sh run.sh …`. Every learner run prints the values it used in `run.log`.
- **Older runs:** `SIM=/Users/ayberkkarataban/CMPE583/EdgeCloudSim` makes `run.sh` use the old clone, for runs made before C-9.

## 3. The life of one task

Each phone produces tasks of one app type: AR, Health or Infotainment (`applications.xml`). Here is what happens to each task:

1. **Born.** `SampleMobileDeviceManager.submitTask` (line 344) wraps it as a CloudSim task and notes where the phone is now (its "place", meaning its WiFi access point).
2. **Door chosen.** The orchestrator picks phone, edge or cloud: `SampleEdgeOrchestrator.getDeviceToOffload`, line 109. The door is written on the task at once (line 389).
3. **Server chosen.** `getVmToOffload` (line 211) picks a virtual machine (VM) behind that door that still has room for the task's CPU claim. If none has room, the task is **rejected** (lost). *[Corrected in C-36, 2026-12-04: for the edge and cloud doors, the code checks the upload link before it picks a VM. It first computes the upload delay: WiFi for the edge, the internet link for the cloud. If that delay is 0, the task is rejected for lack of bandwidth and no VM is chosen. `getVmToOffload` runs only when the delay is above 0 (`SampleMobileDeviceManager.java` lines 397-413). The phone door has no upload, so it goes straight to the VM choice. The city-network (MAN) leg to a far edge is checked later, when the local edge forwards the task.]*
4. **Upload.**
   - Phone door: no upload at all.
   - Edge door: the task travels over WiFi (WLAN). If the chosen edge server is at another place, it continues over the city network (MAN).
   - Cloud door: the task travels over the internet link (WAN).
   - If a link is too crowded, its delay is "0", which means **failed**.
5. **Run.** CloudSim runs the task on the VM. Tasks on one VM share its speed (time-sharing).
6. **Download.**
   - The result travels back the same way.
   - If the phone has moved to another place meanwhile, the result cannot reach it, so the task **fails (mobility)**.
   - The phone door has no download.
7. **End.** The task ends (success) or was lost. In both cases the device manager tells SimLogger, which keeps the statistics, and tells the orchestrator, which teaches the learners.

**Service time** = end time − birth time, for successful tasks only. "Failed" counts every lost task. Always read the two together: a policy that loses its slow tasks looks fast.

## 4. File by file

### 4.1 `MainApp.java`: the experiment loop

- **Origin:** tutorial3's `MainApp`. The package and output-folder name are changed.
- **What it does:** it reads the 3 config files, then runs one simulation for every crowd size (200, 400, …) × every policy. *[Corrected in C-36, 2026-12-04: the crowd sizes run from the config's minimum to its maximum in the config's step: 100, 200, …, 1000 in the base config (C-13). Each final run folder sets one phone count and one policy (Section 10).]*
- **Our change (C-8, line 162):** the random numbers are restarted before every simulation. Without it, the 2nd policy in a batch got different tasks than the 1st (F-12). Now every policy at the same crowd size gets exactly the same tasks and moves.

### 4.2 `SampleScenarioFactory.java`: which parts are plugged in

| Part | What we use | From |
|---|---|---|
| Task maker | `IdleActiveLoadGenerator`: phones take turns being active and idle | core |
| Movement | `NomadicMobility`: phones wait at a place, then jump to another | core |
| Network | our `SampleNetworkModel` | tutorial3 + D1 fix |
| Edge servers | `DefaultEdgeServerManager` | core |
| Cloud | `DefaultCloudServerManager` | core |
| Phone processor | our `SampleMobileServerManager` (line 99) | tutorial2 |
| Orchestrator | our `SampleEdgeOrchestrator`, now given the number of phones (line 63) | tutorial3 + ours |
| Device manager | our `SampleMobileDeviceManager` | tutorial3 + tutorial2 + ours |

### 4.3 `SampleMobileServerManager.java`: a processor in every phone

- **Origin:** an exact copy of tutorial2's file (only the package line differs).
- **What it does:** it gives every phone one VM, with the size set in the config: 1 core at 4000 MIPS.
- **Load lookup:** `getAvgHostUtilization` (line 134) tells how busy a phone is. MOBILE_UTIL_HEURISTIC uses it.

### 4.4 `SampleMobileDeviceManager.java`: the task's journey

This file is a small "event machine". Each step of the journey is an event scheduled for a future time.

| Event | Meaning | From |
|---|---|---|
| `UPDATE_MM1_QUEUE_MODEL` (BASE+1) | every 5 s: refresh the MAN queue numbers | tutorial3 |
| `REQUEST_RECEIVED_BY_CLOUD` (+2) | upload to the cloud finished, so run it | tutorial3 |
| `REQUEST_RECEIVED_BY_EDGE_DEVICE` (+3) | upload to the local edge finished, so run it | tutorial3 |
| `REQUEST_RECEIVED_BY_REMOTE_EDGE_DEVICE` (+4) | MAN relay to a far edge finished, so run it | tutorial3 |
| `REQUEST_RECEIVED_BY_EDGE_DEVICE_TO_RELAY_NEIGHBOR` (+5) | the local edge forwards the task over the MAN | tutorial3 |
| `RESPONSE_RECEIVED_BY_MOBILE_DEVICE` (+6) | result arrived at the phone, so the task ends | tutorial3 |
| `RESPONSE_RECEIVED_BY_EDGE_DEVICE_TO_RELAY_MOBILE_DEVICE` (+7) | far-edge result came back over the MAN; now the WiFi leg | tutorial3 |
| `REQUEST_RECEIVED_BY_MOBILE_DEVICE` (+8, line 74) | **run the task on the phone itself** | tutorial2 (C-4) |

**The four paths:**
- **Phone:** chosen → `REQUEST_RECEIVED_BY_MOBILE_DEVICE` (no delay) → runs on the phone's VM → ends at once in `processCloudletReturn` (line 132). There is no network and no mobility check, exactly as in tutorial2.
- **Local edge:** WiFi up → run → WiFi down → end.
- **Far edge:** WiFi up → MAN up → run → MAN down → WiFi down → end. The orchestrator may pick any edge server (D-3), so this happens often.
- **Cloud:** WAN up → run → WAN down → end.

**Every outcome is reported twice: to SimLogger and to the orchestrator** (C-7). `reportToOrchestrator(task, success)` (line 467) is called right after each of the 11 SimLogger calls:

| Where | Outcome |
|---|---|
| `processCloudletReturn`, phone branch | success |
| `processCloudletReturn`, cloud branch | failed: mobility / failed: WAN bandwidth |
| `processCloudletReturn`, edge branch | failed: mobility / failed: WLAN or MAN bandwidth |
| `REQUEST_..._TO_RELAY_NEIGHBOR` | rejected: MAN bandwidth |
| `RESPONSE_..._TO_RELAY_MOBILE_DEVICE` | failed: mobility / failed: WLAN bandwidth |
| `RESPONSE_RECEIVED_BY_MOBILE_DEVICE` | success |
| `submitTask` | rejected: no VM room / rejected: upload bandwidth |

### 4.5 `SampleNetworkModel.java`: how long data takes to travel

- **Origin:** tutorial3. Our only change is the D1 fix (C-6).
- **Counting users:** the model counts how many phones are using each link right now: *[Corrected in C-35, 2026-12-04: it counts transfers in progress (uploads + downloads), not phones. Each upload or download adds one when it starts and removes one when it ends (lines 308-366). Read "users" in the next four bullets, and "phone" in the upload and download counting bullets, the same way.]*
  - `wlanClients[place]` for WiFi;
  - `wanClients[place]` for the internet link;
  - `manClients` for the city network.
- **Upload counting:** `uploadStarted` / `uploadFinished` add and remove a phone.
- **Download counting:** `downloadStarted` / `downloadFinished` (lines 338, 354) do the same for downloads.
  - **This was defect D1** (F-6): tutorial3 had left these two empty, with a leftover `// ...existing code...` placeholder, so downloading phones were never counted.
  - We copied the bodies from tutorial2 (C-6). The fix triples failures in some cases (V-4).
- **WiFi:** delay = data (Kb) / (table speed for n users × 3) (lines 368-385). The table starts at line 64, measured by the EdgeCloudSim authors. The "× 3" stands for 802.11ac being about 3 times faster than 802.11n. *[Added in C-35, 2026-12-04: with 101 or more WiFi transfers already in progress at a place there is no table entry, so the delay is 0 and the task fails for lack of WLAN bandwidth. This happens in the final runs (CONFIG.md §4 note; V-16, finding I).]*
- **Internet (WAN):** delay = data (Kb) / table speed for n users (lines 387-404, table at line 169).
  - At 25 or more users on one place's link there is no table entry, so the delay is 0, which means the task **fails**.
  - This is why the cloud door collapses with many phones (F-10). *[Corrected in C-35, 2026-12-04: among the 7 policies, this holds only for RANDOM and UTILIZATION_BASED. At 1000 phones RANDOM loses 81.5% of its cloud tasks and UTILIZATION_BASED 75.3%. Ours loses 21.1%, and PLAIN_BANDIT about 35% of its few cloud tasks (1.2% of its tasks). NETWORK_BASED loses 1.9%, none of them for lack of WAN bandwidth; it sends to the cloud only when its probe finds the internet link fast (Section 4.6). EDGE_UTIL and MOBILE_UTIL never use the cloud. Share = failed ÷ (finished + failed) on the cloud line of the raw `*_ALL_APPS_GENERIC.log` files, mean over seeds (for PLAIN_BANDIT, the 7 of 10 seeds that sent any task to the cloud); computed in C-35 (V-16, finding F).]*
- **City network (MAN):** an M/M/1 queue: delay = 1 / (service rate − arrival rate) + a fixed delay (`calculateMM1`, line 406). Its numbers are refreshed every 5 s (`updateMM1QueueModel`, line 467).
  - Known limitation F-7: the average task size in this queue never changes from its starting value, because the code adds the average, not the task's size. This is the professor's design and we left it.

### 4.6 `SampleEdgeOrchestrator.java`: the deciders

`getDeviceToOffload` (line 109) picks a door; `getVmToOffload` (line 211) picks a server behind it.

**The 7 policies:**

| Policy | Rule in plain words | Line | From |
|---|---|---|---|
| `RANDOM` | throw a 3-sided die: phone, edge or cloud, 1/3 each | 140 | ours (both tutorials used 2 doors) |
| `MOBILE_UTIL_HEURISTIC` | phone if the phone is less than 75% busy, else edge | 150 | tutorial2 |
| `EDGE_UTIL_HEURISTIC` | edge if the edge server at my place is less than 90% busy, else phone | 159 | tutorial2 |
| `NETWORK_BASED` | measure the internet speed with a small probe; cloud if it is above 5 Mbps, else edge | 114 | tutorial3 |
| `UTILIZATION_BASED` | cloud if the edge servers are on average more than 75% busy, else edge | 130 | tutorial3 |
| `PLAIN_BANDIT` | the professor's learner (Section 4.7) | 175 | sample_app5 |
| `FADING_BANDIT` | our learner (Section 4.8) | 196 | ours |

The 3 extra test versions of ours are `FADING_BANDIT_NO_FADE`, `FADING_BANDIT_NO_FAIL` and `FADING_BANDIT_NO_WIPE`. Each switches off one part.

**Server choice** (`getVmToOffload`):
- **Phone** (line 215): the phone's own VM, if the task's CPU claim fits in what is still free. Otherwise the task is rejected (tutorial2).
- **Cloud** (line 223) and **edge** (line 243): among all VMs, the one with the most free room that still fits the claim ("least loaded"). For the edge this means **any** edge server in the city, not just the local one (tutorial3, D-3).

**Two small changes to the professor's rules:**
- **C-5:** the internet probe and the edge average are now computed only inside the two rules that use them. Before, every policy paid for that work, and it inflated the measured decision time.
- **F-8:** EDGE_UTIL_HEURISTIC checks only the local server, while our edge door may use any server. Because the door spreads work evenly, the local load is close to the average load.

**Learner setup and feedback:**
- `initialize` (line 77) builds the learner the policy needs and prints its settings.
- `taskFinished(task, success)` (line 272) is called by the device manager for every outcome. It feeds the learners and does nothing for the other policies.
- The door order for both learners is `DOORS` (line 56): 0 = phone, 1 = edge, 2 = cloud.

### 4.7 `MultiArmedBanditHelper.java`: the professor's bandit (`PLAIN_BANDIT`)

- **Origin:** a copy of `sample_app5/MultiArmedBanditHelper.java` with 4 changes (D-8, C-12):
  1. the package line;
  2. the doors are mapped to ours (line 126);
  3. a task of length 0 MI is read as 1 MI (line 120). Random lengths are rounded down, so about 41-135 tasks per million have length 0, and the original would stop the run with an error;
  4. BETA is read from `-Dlearner.beta` (line 12), so it could be tuned (D-11). Its default is now the frozen 0.1; sample_app5 used 1 (D-13).
- **Its notebook:** one notebook for **all** phones. For each door it keeps an average score `U` and a count `K`, plus a step counter `t`.
- **Start** (line 61): one pretend note per door. Its value is the very first task's expected time on that door (length ÷ speed, plus network time), divided by the task's length.
- **Choosing** (line 85): pick the door with the lowest value of

  `U − √( BETA × (1 − ℓ) × ln t / K )`, with BETA = 0.1, the frozen, tuned value (Section 9),

  where ℓ is the task's length scaled to 0-1 between the shortest and the longest app average (8000-20000 MI).
  - The square-root part is the **"unsure bonus"**. A door with few notes gets a big bonus, so it gets tried. Long tasks (ℓ close to 1) get almost no bonus, so they mostly go to the best-known door.
- **Learning** (line 163): the new average = (old average × K + new score) / (K + 1). Then K and t go up by one.
  - Score of a success = service time ÷ task length.
  - Score of a failure = a fixed 1.25 / 2 / 2.75 s for app types 0 / 1 / 2, divided by the length (line 144). These numbers were made for sample_app5's car apps. For our apps a failure can look **better** than a slow success (F-1). We keep it on purpose, because it is the published method.
- **It never forgets:** a note from minute 1 counts as much as one from minute 29.

### 4.8 `FadingBandit.java`: our learner (`FADING_BANDIT`)

- **Origin:** written by us (C-7, about 110 lines). The design is in LOG.md D-7, D-8 and D-9.
- **Its notebook:** **every phone has its own notebook** (D-4), with 3 lines: phone, edge, cloud. A line holds a faded sum of scores `S` and a faded count of notes `W`. The line's average is `S / W`. Lower is better.

**The score of a result** (computed in the orchestrator, line 282):
- **Success:** service time ÷ (the app's average task length ÷ 4000 MIPS). So 1.0 means "as long as this app's average task takes alone on the phone". The phone-alone times are AR 5 s, Health 2 s, Infotainment 4 s.
  - We divide by the app's average, not by the task's own length (D-9). Many tasks are tiny, and with the task's own length one tiny task could score 2000 and scare a phone away from a door for minutes (F-11).
- **Lost task:** a fixed cost F (default 4, so "4 times the phone-alone time"). Tuning comes later. *[Corrected in C-36, 2026-12-04: the tuning is done. F was tried at 2, 4 and 8 on the pilot seeds (R-2, R-3) and frozen at 4 (D-13), so the default is the tuned value (Section 9).]*

**The three methods:**
1. **`fade`** (line 38): before every read or write, the phone's lines are multiplied by 2^(−seconds since last time / h). With h = 60 s, a note is worth half after 1 minute, a quarter after 2 minutes, and so on. Old news counts less. This is "discounted UCB" (Garivier & Moulines, 2011). *[Corrected in C-35, 2026-12-04: more exactly, it is a clock-time variant of discounted UCB (first proposed by Kocsis & Szepesvári, 2006; analysed by Garivier & Moulines, 2011). Discounted UCB fades per decision; ours fades per simulated second, uses sample_app5's bonus formula and a cost with no upper limit, so Garivier & Moulines's proofs do not carry over (RELATED_WORK.md §3.3, LOG.md C-32).]*
2. **`choose`** (line 48):
   - If the phone is at a new place, start a new page: the edge and cloud lines become empty and the phone line is kept. The phone's own speed does not depend on the place, but the edge and network do.
   - If a line is empty, pick that door (try it first).
   - Otherwise pick the door with the lowest `S/W − √( BETA × (1 − ℓ) × ln(max(1, total W)) / W )`. This is the same formula as the plain bandit, but with faded counts. BETA is read from `-Dlearner.beta` (line 15), and its default is the frozen 0.1. The total is floored at 1, so `ln` is never negative.
3. **`addNote`** (line 80): fade first, then add the score to its line.
   - A note about the edge or cloud of a place the phone has already left is thrown away, because that page is gone. *[Corrected in C-35, 2026-12-04: more exactly, an edge or cloud note is thrown away when its task was sent from a place other than the place of the current page, which is the place of the phone's latest choice (line 82). If the phone has moved but has not yet chosen from its new place, the note is still written on the old page, and that page is wiped at the first choice from the new place (lines 50-54).]*
   - Phone notes are always kept.

**Built-in self-check:** `main` (line 89) tests 8 behaviours (try new doors first, lowest average wins, halving after h, wipe on moving, dropping old-place notes, no fading and no wipe). Run it with:

```bash
/opt/homebrew/opt/openjdk@21/bin/java -cp /Users/ayberkkarataban/CMPE583/term_project/sim_project/bin edu.boun.edgecloudsim.applications.phone_edge_cloud.FadingBandit
```

**The three test versions (ablation):**

| Version | What is switched off | How |
|---|---|---|
| `_NO_FADE` | forgetting *[Corrected in C-35, 2026-12-04: only the fading is switched off. The wipe at each new place stays on, so this version still clears its edge and cloud notes at each new place (`SampleEdgeOrchestrator.java` lines 92-96; run.log "pages per place=true").]* | h = infinity: notes never fade |
| `_NO_FAIL` | failure cost | lost tasks write no note at all |
| `_NO_WIPE` | new page per place | one page for every place, no notes dropped |

### 4.9 `utils/SimLogger.java`: the one core fix (C-10)

- **The problem (F-13):** SimLogger leaves the first 5 minutes ("warm-up") out of the statistics. It decides "warm-up" only when a task **starts**. A task rejected before it starts kept the default "not warm-up", so it was counted as a real failure even in minute 1. This inflated failure rates by 0.3 to 4 points at 1000 phones, and by different amounts for different policies.
- **The fix:** one line in the `LogItem` constructor (line 1399). "Warm-up" is now decided when the task is **created**. A task starts at the same moment it is created, so nothing else changes.
- **Check (V-10):**
  - after the fix, every policy counts exactly the same number of tasks (61,036 at 200 phones);
  - each policy's failed count drops by exactly its warm-up rejections;
  - done counts and service times are unchanged;
  - policies with no warm-up rejections give byte-identical files. *[Corrected in C-36, 2026-12-04: identical apart from line 7 of each `*_ALL_APPS_GENERIC.log` (wall clock and decision time), which `scripts/same.sh` ignores.]*

## 5. The two learners side by side

| | `PLAIN_BANDIT` (professor) | `FADING_BANDIT` (ours) | Tested by |
|---|---|---|---|
| Notebook | one for all phones | one per phone | (not tested alone) |
| Old results | count forever | fade, half every h s | `_NO_FADE` |
| Lost task | fixed 1.25-2.75 s ÷ length | fixed cost F | `_NO_FAIL` |
| Moving to a new place | nothing special | new page for edge and cloud | `_NO_WIPE` |
| Score of a success | service time ÷ task length | service time ÷ app's phone-alone time | (not tested alone) |
| Start | pretend notes from expected delays | try each door first | (not tested alone) |
| Choice formula | UCB, BETA = 0.1 (tuned) *[Corrected in C-36, 2026-12-04: 0.1 was the best of the shared grid 0.1-1 (R-3), which is not on PLAIN's scale. A later pilot check picked 0.01: better at 200 and 600 phones, worse at 1000 (D-15, R-6; Section 7). The final runs use 0.1.]* | the same UCB on faded numbers, BETA = 0.1 (tuned the same way) | — |
| Tuned values (D-13) | BETA = 0.1 | h = 60 s, F = 4, BETA = 0.1 | — |
| Events heard | all successes and failures | exactly the same events | V-6 |

## 6. How we checked the code

| Check | Question | Answer |
|---|---|---|
| V-1 | Is our copy the same as tutorial3? | yes: 24 of 24 files identical |
| V-2 | Does adding the phone path change tutorial3's rules? | no: 16 files identical (checked before the D1 fix) |
| V-3 | Does the phone side behave like tutorial2? | yes: phone results identical |
| V-4 | How big is the D1 fix? | large: failures × 3 at 200 phones (RANDOM) and at 1000 phones (NETWORK_BASED) |
| C-6 counter run | Do the network counters leak or go below zero? | no: never negative, flat over 30 min, matches Little's law |
| V-5 | Do the learners' report calls change the old policies? | no: 40 files identical |
| V-6 | Do the learners hear every outcome SimLogger counts? | yes: successes equal; the failure gap was the F-13 logger bug |
| V-7 | Do all policies now get the same tasks? | yes: 61,036 tasks each; the first policy is unchanged *[Corrected in C-36, 2026-12-04: the tasks are the same, but the counts were not, at 200 phones. The 4 threshold rules (MOBILE_UTIL, EDGE_UTIL, NETWORK_BASED, UTILIZATION_BASED) count 61,036. The other 6 policies count their warm-up rejections on top (RANDOM +250, PLAIN_BANDIT +4, FADING_BANDIT +50, NO_FADE +27, NO_WIPE +41, NO_FAIL +157; counts from the LOG.md V-10 table). C-10 removed these extra counts (V-10).]* |
| V-8 | First look, one seed, untuned | sensible; our learner fails 7.4% vs 17.8% for the plain bandit at 1000 phones *[Corrected in C-36, 2026-12-04: these rates are as reported, with BETA = 1 and before the C-10 warm-up fix. Without the counted warm-up rejections they are 6.6% vs 16.1% (LOG.md F-13 table; for our learner measured again after C-10, V-10).]* |
| V-9 | Does the new standalone project give the same results as the clone? | yes: 80 of 80 files identical |
| V-10 | Does the warm-up fix change only what it should? | yes (Section 4.9) |
| V-11 | Does making BETA a setting change anything by default? | no: 40 of 40 files identical; BETA = 0.25 does change the results |
| V-12 | Do runs with no options use the frozen values? | yes: 4 of 4 runs identical to the tuning runs with h = 60, F = 4, BETA = 0.1 |
| V-13 (part 1) | Is everything ready for the final runs? | yes, dry: 3 golden reruns identical (56 of 56 files); the check scripts pass on known runs and fail on a changed copy; `final.sh` refuses to start without a matching fingerprint list |
| V-14 | After the 1000 final runs: is the environment unchanged, and do the results pass the checks? | environment: yes, the fingerprint list is identical. Results: 13 of 15 checks pass *[miscounted: 12 of 14 pass, LOG.md C-25]*. 2 fail: tasks stuck in the network are filed as "unfinished on the phone" (F-9), and a warm-up task still unfinished at the end is counted (2 PLAIN_BANDIT runs, +1 task). Both are `SimLogger` bookkeeping, not wrong runs (LOG.md V-14) |
| V-15 | Do final runs give the same result when run again? | yes: 10 runs drawn at random (seed 20261105, 600 phones or fewer) rerun from the frozen code, identical: 10 of 10 runs, 80 of 80 files |

## 7. Known limitations

Updated on 2026-11-23 after the final runs (LOG.md C-26). The old first line, "Pilot seeds only so far", is out of date: all results now use the 10 final seeds.

**About the comparison**

- **Unequal tuning budget.** We tried 36 settings for our learner and 4 for PLAIN_BANDIT (`runs/T1_tuning`; D-11, R-3). The 4 threshold rules keep the professor's published thresholds (75%, 90%, 5 Mbps) and were not tuned. RANDOM has no setting. The assignment suggests the scenarios' simple algorithms as competitors (assignment, Tips).
- **PLAIN_BANDIT's BETA was probably not tuned on its own scale.** Both learners shared the BETA grid 0.1-1. But PLAIN's scores are about 4000 times smaller than ours for a typical task. Its service time was still improving at BETA = 0.1, though ours was too, by less. **Checked on the pilot seeds (D-15, R-6):** the best value is BETA = 0.01. It is better only at 200-600 phones: 0.23 s faster at 200, and 31% fewer failures at 600. *[Corrected in C-36, 2026-12-04: only 200, 600 and 1000 phones were tried, so this means 200 and 600 phones only; no count between them was run.]* The net over all loads is 0.06 s. At 1000 phones a smaller BETA makes PLAIN worse (14.6-22% failed against 13.6%), so PLAIN's BETA does not explain our heavy-load lead. At light load, a re-tuned PLAIN would probably beat ours on service time at 200 phones (a "no significant difference" cell in the final tables), and doubles its failed-% lead at 600. *[Corrected in C-36, 2026-12-04: on the 3 pilot seeds, with no test: PLAIN's failed-% lead over ours at 600 phones roughly doubles, from a mean of 0.35 to 0.78 points (R-6).]*
- **Most rules use only 2 of the 3 doors.** MOBILE_UTIL and EDGE_UTIL use the phone and the edge. NETWORK_BASED and UTILIZATION_BASED use the edge and the cloud. This comes from the professor's rules (F-3). At 100-600 phones, EDGE_UTIL and UTILIZATION_BASED in fact send every task to the edge (R-5).
- **No energy measure.** Battery use is not modelled. So we cannot say whether keeping about 76% of tasks on the phone, which gives MOBILE_UTIL its near-zero failures, costs more or less battery than offloading (C-25).
- **No rule for weighing the two measures.** Failed % and service time were fixed as equal partners and are always shown side by side (D-14). When they disagree, there is no single winner (C-25).

**About the scenario**

- **One scenario only:** one set of places, apps and network settings (CONFIG.md). In it, the cloud door fails once 25 or more phones share one access point (the WAN table ends there). *[Corrected in C-35, 2026-12-04: it is transfers, not phones. A cloud upload or download fails when 25 or more cloud transfers (uploads + downloads) are already in progress at that access point; the WAN table has 25 entries (`SampleNetworkModel.java` lines 169-195, 393-394).]* Under heavy load, what runs out differs by door:
  - **the cloud:** the network (F-10);
  - **the edge:** VM room only under NETWORK_BASED (F-10). For the other policies, the edge's limits are the WLAN and phones moving away;
  - **the phone:** its own VM room (C-25 point 9). Other scenarios could rank the policies differently.
- **Nothing above 1000 phones.** By 1000 phones the cloud door mostly fails (F-10). *[Corrected in C-35, 2026-12-04: among the 7 policies, this holds only for RANDOM (81.5% of its cloud tasks fail at 1000 phones) and UTILIZATION_BASED (75.3%). Ours loses 21.1% of its cloud tasks and NETWORK_BASED 1.9% (see the note in Section 4.5).]* Above that, the picture was expected to repeat while run time grows with about the square of the phone count, so the range stops there (D-11). Larger crowds were not tested.
- **The warm-up is a fixed 5 minutes** (the course's value, C-2). We did not check whether the busiest places reach their steady crowd before counting starts.
- **The MAN queue's average size never adapts** (F-7, the professor's model).

**About the statistics**

- **10 seeds.** The smallest possible p is 2/1024. After Holm this is 0.012 for the main tests and 0.006 for the ablation, so no result can be "stronger" than all 10 seeds agreeing (R-5, C-25).
- **Holm corrects within each family only:** one phone count and one measure, over the 6 rivals (or the 3 ablation versions). It does not correct over all 180 tests together (D-14).
- **"Tie" means "no significant difference".** It does not prove that two policies are equal (C-25).
- **Unfinished tasks are left out of failed %** (D-14). They are 0.08-1.25% of the tasks per run. If they were counted as failed instead, the mean order of ours against a rival would change in only one place: NETWORK_BASED at 400 phones, which already shows no significant difference (C-26).
- **"Unfinished on the phone" also counts tasks stuck in the network** (F-9). We never report per-door unfinished counts.
- **Service time averages successful tasks only** (D-14). A policy that fails many tasks can look fast; this applies to RANDOM, and mildly to ours against MOBILE_UTIL at 800-900 phones (C-25). *[Corrected in C-35, 2026-12-04: it also applies to the ablation version NO_FAIL, whose successful tasks are faster than ours at 800-1000 phones while it fails about twice as many (tests.csv, ablation group; V-16, finding E).]*

**About our learner**

- **Some parts were never switched off one at a time.** The ablation removes only fading, the failure cost and the wipe (D-14). These parts were not tested alone:
  - the per-phone notebook;
  - the unit-free score;
  - "try each door first".
- **Herding was never measured.** Many phones may switch to the same door at once (D-4).
- **The wipe after a move did not help, except a little at 100 phones.** At 100 phones the wipe gives a slightly lower failed % (C-25). From 400 phones on, our learner is slightly better without it (R-5). This is reported as found and was not tuned away, because tuning after the final runs would be tuning to the test data.
- **BETA was frozen at the edge of the tried values.** 0.1 was the lowest BETA tried, and lower kept being slightly better (R-3). *[Corrected in C-36, 2026-12-04: "better" holds for the mean over the 9 pilot runs, not at every phone count. At 1000 phones our winner (h = 60 s, F = 4) was 0.11-0.22 s slower with BETA 0.1 than with 0.25, run by run (R-3).]* BETA = 0, no unsure bonus at all, was not tried (D-13). The gain per step was about 1% in service time.
- **Late results.** With "try each door first", a few tasks may go to a new door before its first result comes back (D-8).
- **Mobility failures for the edge and cloud are mostly dropped** by the new-page rule, because they describe the place the phone left (D-8). *[Corrected in C-35, 2026-12-04: "mostly dropped" was never measured. By the code, such a failure is reported for the place the task was sent from (the check: `SampleMobileDeviceManager.java` lines 143-155 for the cloud, 187-200 and 300-311 for the edge; the place: `SampleEdgeOrchestrator.java` lines 283-284). Its note is dropped if the phone's latest choice was made at a place other than the one the task was sent from; otherwise it is written on the old page, which is wiped at the phone's first choice from the new place (Section 4.8 note). Such a note can count only for choices the phone makes from the old place before that wipe. So, by the code, most of these notes never reach a decision, but how many do was not counted. These failures are many: 78% of our failed tasks at 100 phones, 66-78% at 100-500 and 31% at 1000 (failed: moved away % ÷ failed %, means, summary.csv). Phone tasks never fail by moving.]*

**About repeatability**

- **"Same numbers" was shown on this Mac only,** with this JDK (21.0.13.0.2): V-13, V-14, V-15. Another machine or Java version was not tried.
- **14 final runs were frozen partway and continued later** (R-4, Pause 1 and Pause 3). The simulator counts simulated time, so a freeze should not change a result. But none of these 14 was among the V-15 reruns, so this was not checked directly.
- **Decision time (orchestrator overhead) is a wall-clock measurement,** so it is never exactly repeatable. It is excluded from the results (D-14).

## 8. Every change, in one list

| Id | File | Change |
|---|---|---|
| C-1, C-2 | `term_project/config/*` | tutorial2's config copied; run length 30 min with 5 min warm-up |
| C-3 | `phone_edge_cloud/*` | tutorial3 copied into our package |
| C-4 | factory, device manager, orchestrator, new phone server manager | phone door + the professor's tutorial2 rules + 3-door RANDOM |
| C-5 | orchestrator | probe and edge average computed only where used |
| C-6 | network model | D1 fixed: downloads are counted |
| C-7 | orchestrator, device manager, factory, 2 new files | the two learners and outcome reporting |
| C-8 | MainApp | random numbers restarted before every run |
| C-9 | new folder `sim_project/` | standalone project: core from `83969dd`, our app, 3 libraries, `build.sh`, manifest, patch |
| C-10 | core `utils/SimLogger.java` | warm-up decided at task creation |
| C-11 | `scripts/run.sh` | runs `sim_project`; `SIM=<folder>` picks another code base |
| C-12 | `FadingBandit`, `MultiArmedBanditHelper`, orchestrator | BETA read from `-Dlearner.beta` (default 1) and printed in `run.log` |
| C-13 | `term_project/config/default_config.properties` | phone range 100 to 1000, step 100 |
| C-14 | `scripts/run.sh` | `JOPTS` passes extra Java options |
| C-15 | new `scripts/tune.sh`, `scripts/pick.py` | tuning runs and the picking rule |
| C-16 | new `sim_project/make_patch.sh` | remakes `ORIGIN_DIFFS.patch` |
| C-17 | `scripts/tune.sh` | BETA = 0.1 added to the tuning grid |
| C-18 | `FadingBandit`, `MultiArmedBanditHelper` | BETA default 1 → 0.1, the frozen tuned value |
| C-19 | `term_project/config/default_config.properties` | `orchestrator_policies` lists our 7 policies (no effect on runs) |
| C-20 | new `scripts/env_manifest.sh`, `final.sh`, `check_runs.py`, `analyze.py` | final-run tooling (Section 10) |
| C-21 | file permissions back to `runs/F1_final/permissions_before.txt`; `brew unpin openjdk@21` | the freeze is undone after V-14 and V-15; contents unchanged (fingerprint list identical) |
| C-22 | `scripts/analyze.py` | door shares count only done + failed tasks: unfinished tasks still uploading have no door yet (V-14) |
| C-23 | new `scripts/plots.py`, `term_project/.venv` with matplotlib (`requirements-plots.txt`) | the 4 result figures, drawn only from `analysis/summary.csv` |
| C-24 | new `CMPE583/backups/term_project_2026-11-23.tar.gz` + `.sha256` (outside `term_project`) | dated backup without `.venv`; restore test identical *[Added in C-36, 2026-12-04: a second archive, `term_project_2026-11-23b.tar.gz` + `.sha256`, was made after the C-24 to C-26 edits, also without `.venv`; restore test identical (LOG.md C-24).]* |
| C-25 | `LOG.md` (notes in R-5 and V-14, new entry, Pending), `IMPLEMENTATION.md` (§6 V-14 note, this row), project memory note | R-5 claims corrected: headline (MOBILE_UTIL better on both measures at 1000), `0.012*` reading rule, light load, ablation ranges; PLAIN_BANDIT caveats (BETA scale, "no VM room" failures) |
| C-26 | `EXPERIMENT.md` (new §9), `IMPLEMENTATION.md` §7 and §8, `LOG.md` (entry, Pending, R-4 note) *[Corrected in C-36, 2026-12-04: in `LOG.md`, the entry, the Pending lines, 2 notes in R-4 and 1 note in V-15 (LOG.md C-26).]* | what happened during the experiment (2 deviations), and the full limitations list |
| C-27 | new `scripts/tune_plain_beta.sh`; `scripts/pick.py` (1 line: reads `1.0E-4`-style numbers) | tools for the D-15 PLAIN BETA check (R-6, pilot seeds, report only) |
| C-28 | `scripts/plots.py` (new figure 5) | trade-off plot: failed % against service time at 600, 800 and 1000 phones; figures 1-4 byte-identical |
| C-29 | `scripts/analyze.py` (2 lines) | "no VM room" failures split by door (phone, edge, cloud): 300 new summary rows; old rows and `tests.csv` unchanged |
| C-30 | `scripts/plots.py` (figures 6-8) | failure reasons (gray number grid), every main test in one grid, failed % per app |
| C-31 | `scripts/plots.py` (style only), new `analysis/plots/CAPTIONS.md` | ours thicker and on top, figure 2 survivorship note, thinner gaps in figure 4, TrueType PDF fonts, tick labels; captions for figures 1-8 |
| C-32 | new `RELATED_WORK.md`; notes in LOG.md D-7.6 and CONFIG.md §7 | related work: slide table, positioning, 17 checked references; no code, config or result changed |
| C-33 | new `backups/term_project_2026-11-23c.tar.gz` (outside `term_project`) | third backup, after C-32; restore test passed |
| C-34 | new `ABSTRACT_DRAFTS.md`, `ABSTRACT.md` | 3 fact-checked abstract versions; the user chose A (problem first): abstract, 4 contributions, 25-term glossary; title "Phone, Edge or Cloud? …" |
| V-16 | new `CROSSCHECK_2026-12-04.md` (report only) | cross-check of everything: data, tables, figures and environment all pass; 107 confirmed text findings, fixes proposed, none applied |
| C-35 | in place: `ABSTRACT.md`, `RELATED_WORK.md`, `CAPTIONS.md`; notes and added bullets: `EXPERIMENT.md` (§2, §9.4, §9.6), `IMPLEMENTATION.md` (§4.5, §4.8, §7, this row), `CONFIG.md` (§4-§6), `LOG.md` (entry, notes, Pending) | V-16 findings A-K corrected (user: "Fix A–K now"); old text kept in records, listed in LOG.md C-35 for deliverables; backups a (before) and b (after) |
| C-36 | in place: `ABSTRACT.md`, `RELATED_WORK.md`, `CAPTIONS.md`; notes and added lines: `EXPERIMENT.md` (§1, §3, §9), `IMPLEMENTATION.md` (§1 tree, §3-§10, this row), `CONFIG.md` (intro, §1-§4, §6, §7), `LOG.md` (entry, notes, Pending) | the remaining low V-16 findings corrected (user: "Fix low findings"); old text kept in records, listed in LOG.md C-36 for deliverables; backup `term_project_2026-12-04c` (after) |
| C-37 | new `scripts/energy.py`; output `runs/F1_final/analysis/energy/` | post-hoc estimate of the phone's energy per successful task from the existing result files (Kumar & Lu 2010 powers, halved and doubled); analysis only, nothing else changed |
| C-38 | `scripts/energy.py` | energy model redone with measured phone values (P_base 0.15, P_cpu 1.5, P_tx 1.5, P_rx 1.0 W, tail 0.08 J; report in `CMPE583/reports/`); the C-37 model kept as a variant |

## 9. Tuning the learners (D-11, R-2)

Both learners have knobs. Before the final runs, we try a few values on **practice seeds** (pilot seeds), pick the best by a rule fixed in advance, and freeze them. The 10 final seeds are never used for tuning, so the final results cannot be "fitted" to them.

**The knobs and the values tried:**

| Knob | In plain words | Values | Learner |
|---|---|---|---|
| h | after h seconds an old result counts only half | 30, 60, 120 s | ours |
| F | a lost task counts as bad as F times the phone-alone time | 2, 4, 8 | ours |
| BETA | how strongly the learner tries doors it is unsure about | 0.1, 0.25, 0.5, 1 (0.1 added later, D-12) | both |

- Ours gets 3 × 3 × 4 = 36 settings and the professor's bandit 4, so 40 settings.
- Each setting runs at 200, 600 and 1000 phones with 3 pilot seeds, so 9 runs per setting and 360 runs in total: 270 in the first round (R-2), then 90 more for BETA = 0.1 (R-3).

**How it runs:** `bash scripts/tune.sh runs/T1_tuning 7`.
- It makes one folder per run, named after its setting, phone count and seed, for example `FADING_BANDIT_h30_F2_b0.25/n1000_s20261023`.
- It runs 7 at a time, longest first.

**The rule, "fast among safe":** `python3 scripts/pick.py runs/T1_tuning`.
1. For each setting, average its failure rate and its service time over its 9 runs.
2. Find the lowest average failure rate. Keep every setting that is at most 1 point above it: these are the "safe" ones.
3. Among the safe ones, the winner is the one with the lowest average service time.

This is done separately for each learner.
- **Guard:** `pick.py` stops if any run's `run.log` shows different h, F or BETA than its folder name.

**Results so far** (details in LOG.md R-2 and R-3): *[Corrected in C-36, 2026-12-04: these are the final tuning results, not results "so far"; the values were frozen (D-13).]*
- **First round (R-2):** the rule picked BETA = 0.25 for both learners, the lowest value tried.
- **Second round (R-3), with BETA = 0.1 added:**
  - the rule picks h = 60 s, F = 4, BETA = 0.1 for ours, and BETA = 0.1 for the professor's bandit;
  - again this is the lowest BETA tried.
- **Frozen (D-13, 2026-10-27):** the user froze the second-round winners. They are now the code defaults (C-18), so every final run uses them without options. BETA = 0 was not tried. *[Corrected in C-36, 2026-12-04: not tried for our learner. A later check (D-15, R-6; pilot seeds, report only) tried 6 smaller BETA values for PLAIN_BANDIT, including 0; the rule picked 0.01 (better at 200 and 600 phones, worse at 1000). The final runs were not changed (Section 7).]*

## 10. The final runs: tools (C-20)

The plan in plain words, with every pass rule, is `EXPERIMENT.md`. This section says what each script does.

| Step | Command | What it does |
|---|---|---|
| 1. Record the environment | `sh scripts/env_manifest.sh runs/F1_final/ENVIRONMENT_before` | fingerprints (SHA-256) of every file the runs depend on: `sim_project`, `config`, `scripts`, and the whole Java folder (435 files) *[Corrected in C-36, 2026-12-04: 435 is the total of the list, not the Java folder alone: 101 `sim_project` files, 3 `config` files, 9 `scripts` files and 322 files of the Java folder (`runs/F1_final/ENVIRONMENT_before.sha256`).]* |
| 2. Run | `caffeinate -i bash scripts/final.sh runs/F1_final 7` | the 1000 runs, 7 at a time. It refuses to start if today's fingerprints differ from step 1 |
| 3. Check | `python3 scripts/check_runs.py runs/F1_final --final` | every check, PASS or FAIL |
| 4. Analyse | `python3 scripts/analyze.py runs/F1_final` | tables and tests in `runs/F1_final/analysis/` |

**`final.sh`, one run at a time:**
1. Make the folder `runs/F1_final/<policy>/n<phones>_s<seed>/`.
2. Copy the 3 config files into it, changing only the phone count (min = max) and the policy. These are the same `sed` lines as `tune.sh`.
3. `scripts/run.sh` runs one Java program on that folder, with no learner options, so the frozen defaults apply (C-18).
4. Write `meta.txt`: what ran, on which Java and environment, when, and the exit code.

If a folder already has results, the run is skipped. So after a stop, the same command continues.

**`check_runs.py`: what each check proves**

| Check | What it reads | What it proves |
|---|---|---|
| config: base values as documented | `config/*` | the scenario numbers are the ones in `CONFIG.md` |
| config: each run uses the base config | each run's 3 config files | no run had a different scenario |
| integrity | 8 result files, `run.log`, `meta.txt` | each run finished, and ran the policy, phones, seed and learner values its folder says |
| bookkeeping | lines 2-6 of the 4 `*_GENERIC.log` files | the logger's numbers add up (doors to all tasks, failure reasons to failures) |
| phone path has no network | phone line, service and processing | phone tasks never touch the network (C-4) |
| tasks per app add up to the phone count | each app's task count | the task generator made the expected tasks (F-14) |
| door rules hold | door lines | each fixed rule uses only the doors it should |
| same workload for every policy | total tasks per (phones, seed) | the paired design: all policies faced the same tasks (C-8, C-10) |
| one Java and one fingerprint | all `meta.txt` | every run had the same environment |

**`analyze.py`: the statistics** (D-14):
- **CI:** mean ± t × sd ÷ √seeds, with t = 2.262 for 10 seeds.
- **Wilcoxon signed-rank test:** exact, by counting all 2^m sign patterns of the m non-zero differences. Ranks are doubled so that tied (averaged) ranks stay whole numbers.
- **Holm correction:** over the rivals at one phone count and measure.
- **`--self-test`:** checks these against known answers (V-13).

