# The final experiment: what we run, how we judge it, and how we know the setup is right

**Written on 2026-10-27, before any final run** (LOG.md D-14). Everything below was fixed before we saw a single final result. That way, the rules cannot be bent to fit the results.

Related files:
- `LOG.md`: why each thing was decided;
- `CONFIG.md`: every scenario number in plain words;
- `IMPLEMENTATION.md`: how the code works.

---

## 1. The question

A phone has a task. It can run the task itself, send it to an edge server nearby, or send it to the cloud far away. We compare 10 ways of choosing:

| Group | Policies | What they are |
|---|---|---|
| The professor's rules | RANDOM, MOBILE_UTIL_HEURISTIC, EDGE_UTIL_HEURISTIC, NETWORK_BASED, UTILIZATION_BASED | fixed rules from tutorial2 and tutorial3 (RANDOM over our 3 doors) |
| The professor's learner | PLAIN_BANDIT | the UCB bandit from sample_app5 |
| Our learner | FADING_BANDIT | per-phone notebook, fading notes, failure cost, fresh page per place |
| Our learner with one part switched off (ablation) | FADING_BANDIT_NO_FADE, _NO_FAIL, _NO_WIPE | shows what each part adds |

**What changes between runs:**
- the number of phones: 100, 200, …, 1000 (10 values);
- the random seed: 10 final seeds.

**What stays the same:** everything else (Section 4).

**Number of runs:** 10 policies × 10 phone counts × 10 seeds = **1000 runs**.

**Same tasks for everyone:** at a given phone count and seed, every policy faces exactly the same tasks and the same movements (LOG.md C-8, C-10). So when two policies differ, only the policy can be the reason. This "paired" design is checked in every run (Section 6). *[Corrected in C-36, 2026-12-04: it is checked across runs, not inside each run. The same-workload check (Section 5, not Section 6; run by `scripts/check_runs.py`, Section 7) asks whether all 10 policies count the same number of tasks at each phone count and seed. It compares task counts only. It failed at 2 of the 100 (phone count, seed) points, both at 1000 phones (seeds 245858420 and 1215800529). At each, the PLAIN_BANDIT run counted 1 task more than the other 9 policies: a warm-up task still unfinished at the end; see §9.2 and LOG.md V-14.]*

## 2. How we judge (decided before the runs)

**Two main measures, always shown side by side:**

| Measure | In plain words | How it is computed |
|---|---|---|
| **Failed %** | how many tasks were lost | failed ÷ (done + failed), after the 5-minute warm-up |
| **Service time** | how long a successful task took, from birth to result | the average over successful tasks, from SimLogger |

- **Why both:** a policy that loses its slow tasks looks fast, so service time alone can fool you. A policy that runs everything on the phone loses almost nothing but is slow, so failed % alone can fool you too.

**Extra measures, to explain the main ones:**
- door shares: phone, edge or cloud;
- failure reasons: no VM room, network bandwidth per link, the phone moved away;
- network delays per link;
- the main measures per app (AR, Health, Infotainment).

**Not used:** orchestrator overhead (decision time). It is measured with the computer's clock, so it changes from run to run and cannot be repeated exactly.

**Statistics:**
- **Every point on a graph** is the mean over the 10 seeds, with a 95% confidence interval: mean ± 2.262 × (standard deviation ÷ √10). 2.262 is the t-value for 10 samples. Plain meaning: if we repeated the whole experiment with new seeds, the true mean would fall inside this band 95 times out of 100.
  *[Corrected in C-35, 2026-12-04: If the experiment were repeated many times with new seeds, about 95 of 100 bands made this way would contain the true mean. The true mean stays fixed; it is the band that changes from one repeat to the next (`CROSSCHECK_2026-12-04.md`, finding G).]*
- **"Is ours really better than rival X at this phone count?"**
  - For each of the 10 seeds we take ours minus X. This is fair because both faced the same tasks.
  - The **Wilcoxon signed-rank test** asks: are these 10 differences mostly on one side of zero, more than luck would give? It is exact (all 2^10 sign patterns are counted) and two-sided.
    *[Corrected in C-35, 2026-12-04: The test ranks the non-zero differences by size and asks whether the larger ones fall mostly on one side of zero, so a big gap counts more than a tiny one. Zero differences are dropped; the exact p-value counts all 2^m sign patterns of the m non-zero differences, so the count is 2^10 only when no difference is zero (`scripts/analyze.py`, function `wilcoxon`; `CROSSCHECK_2026-12-04.md`, finding G).]*
  - With 10 seeds, the smallest possible p-value is 2/1024 ≈ 0.002.
- **Many questions at once:** at each phone count and measure, we compare ours with 6 rivals. The **Holm correction** raises the p-values so that the chance of even one false "better" stays at 5%. The ablation is corrected the same way (3 comparisons).
- **What we report with each test:** the median difference, and on how many of the 10 seeds ours was better.

## 3. The learners' frozen values

These were tuned on 3 pilot seeds that are never used here (LOG.md D-11, R-2, R-3), and frozen (D-13). They are the code defaults, so no run needs options (C-18, checked by V-12).

| Learner | h (half-life) | F (lost-task cost) | BETA (unsure bonus) |
|---|---|---|---|
| FADING_BANDIT and its 3 versions *[Corrected in C-36, 2026-12-04: except the part each version switches off. FADING_BANDIT_NO_FADE uses h = infinity (no fading). FADING_BANDIT_NO_FAIL writes no note for a lost task, so its F is never used. FADING_BANDIT_NO_WIPE uses all three values (`SampleEdgeOrchestrator.java`).]* | 60 s | 4 | 0.1 |
| PLAIN_BANDIT | — | — | 0.1 |

**Final seeds** (D-11, drawn by `random.seed(583)`, never used for tuning): 245858420, 617280462, 1497152357, 304403160, 1215800529, 1375532850, 1299745596, 630657802, 418159930, 1656111506.

## 4. Certainty of the environment, part (a): the software and the machine

**The aim:** to prove that all 1000 runs used exactly the same program, libraries, Java and settings, and that anyone can get the same numbers again.

| What | How it is fixed | How we prove it |
|---|---|---|
| Our code and the simulator core | `sim_project/src`, compiled once into `sim_project/bin` | SHA-256 fingerprint of every source and class file, before and after all runs. The two lists must be equal |
| Libraries | `sim_project/lib`: 3 jars | Fingerprints, as above. They also match the professor's commit (LOG.md C-9) |
| Java | Homebrew `openjdk@21`, **pinned** during the runs so that no upgrade can swap it | Fingerprints of every file of the Java installation (322 files), before and after. Every run also records `java -version` in its `meta.txt` |
| Config | `term_project/config`, 3 files | Fingerprints before and after. Every run folder holds its own copy, which must be identical to the base, apart from the phone count and policy lines |
| Scripts | `term_project/scripts` | Fingerprints before and after |
| Accidental edits | code, libraries, config and scripts are made **read-only** during the runs | they cannot be saved |
| The machine | MacBook Air M4 (Mac16,12: 4 performance + 6 efficiency cores, 16 GB), macOS 26.5.1 | `ENVIRONMENT_before.txt` (written by `scripts/env_manifest.sh`). The machine only changes run time, not results (shown below) |
| Repeatability | the simulation is deterministic: same seed, same result | **Before the runs:** 3 earlier, already-checked runs are made again and must be byte-identical. **After the runs:** 10 final runs, drawn at random, are made again and must be byte-identical |

**Why the machine does not matter for results:** each run is one single-threaded Java program, and all randomness comes from the seed. Running 7 at a time only makes each run slower. Earlier checks found identical files whether runs were made alone or in parallel (LOG.md V-9, V-11, V-12).

## 5. Certainty of the environment, part (b): the simulated world

**The aim:** every number in the scenario is known, explained, and shown to behave as described.

| Part of the world | Values | Explained in | Checked by |
|---|---|---|---|
| Run length | 30 min, of which the first 5 min (warm-up) are not counted | CONFIG.md §1 | config check |
| Phones | 1 VM per phone: 1 core × 4000 MIPS, 2 GB | CONFIG.md §2 | config check; on the phone line, service time = processing time exactly |
| Edge | 14 servers (one per place) × 8 VMs × 2 cores × 10,000 MIPS | CONFIG.md §2 | config check |
| Cloud | 1 host × 4 VMs × 4 cores × 100,000 MIPS | CONFIG.md §2 | config check |
| Apps | AR / Health / Infotainment: shares 30/30/40%, lengths 20,000 / 8000 / 16,000 MI, active and idle periods, data sizes | CONFIG.md §3 | config check; task count check |
| Network | WLAN, WAN and MAN as in tutorial3, with the download counting fix (LOG.md C-6) | CONFIG.md §4 | (code fingerprint) |
| Movement | 2 busy, 4 medium and 8 quiet places; mean stays of 600 / 400 / 200 s | CONFIG.md §5 | config check |
| Warm-up counting | warm-up decided at task creation (LOG.md C-10) | IMPLEMENTATION.md §4.9 | same-workload check |
| Each rule does what it says | e.g. MOBILE_UTIL never uses the cloud | IMPLEMENTATION.md §4.6 | door-rule check |

**The checks** (by `scripts/check_runs.py`, Section 7):
- **Config check:** the base config holds exactly the values above, and every run's config is the base config with only the phone count and the policy filled in.
- **Task count check** (changed before any final run, and accepted by the user on 2026-10-27; LOG.md F-14 and C-20):
  - **How many tasks one phone makes** in the 1500 counted seconds = 1500 × active ÷ (active + idle) ÷ mean gap between tasks:
    - AR: 1500 × 40/60 ÷ 2 = 500;
    - Health: 1500 × 60/90 ÷ 3 ≈ 333.3;
    - Infotainment: 1500 × 30/60 ÷ 5 = 150.
  - **The check:** divide each app's task count by that number. This gives how many phones use that app. The three must add up to the phone count.
  - **Allowed gap:** 3 standard deviations of the random task arrivals, plus 0.5%. That is ±2.4% at 100 phones, ±1.9% at 200 and ±1.1% at 1000. On the tuning runs, the gap was +0.07% to +0.49%.
  - **Why not simply phones × 310 tasks** (310 = 1500 × 0.2067, the average over the app shares)? Each phone draws its app at random, 30/30/40%. With few phones, the mix differs from 30/30/40, and the apps make very different numbers of tasks (500 against 150). So the overall count can be several percent off without anything being wrong: +4.7% at 200 phones on one pilot seed. That overall count is still printed, as information.
- **Same-workload check:** at every (phone count, seed), all 10 policies count exactly the same number of tasks.
- **Door-rule check:**
  - MOBILE_UTIL_HEURISTIC and EDGE_UTIL_HEURISTIC send 0 tasks to the cloud;
  - NETWORK_BASED and UTILIZATION_BASED send 0 to the phone;
  - RANDOM sends 33 ± 2% to each door.
- **Bookkeeping check:** in every run, the edge, cloud and phone lines add up exactly to the all-tasks line (done, failed and unfinished).

## 6. How the runs are made

- **Command:** `caffeinate -i bash scripts/final.sh runs/F1_final 7`, with 7 runs at a time. `caffeinate` keeps the Mac awake.
- **One run** = one policy, one phone count, one seed, in its own Java program. So nothing can leak from one run to the next.
- **Order:** seed by seed, and the largest phone count first within each seed. If anything stops the machine, every finished seed is complete, and rerunning the same command continues where it stopped.
- **Each run folder** is `runs/F1_final/<policy>/n<phones>_s<seed>/` and holds:

  | File | What it is |
  |---|---|
  | `default_config.properties`, `applications.xml`, `edge_devices.xml` | the exact config used |
  | `run.log` | what the simulator printed, including the seed, policy, phone count and the learner's values |
  | `time.txt` | wall time and memory |
  | `out/` | the 8 result files from SimLogger |
  | `meta.txt` | policy, phones, seed, the `java -version` line, the fingerprint of the environment list, start and end time, exit code |

- **Expected time:** about 26-30 hours, plus about 1 hour of checks.

## 7. Every check, and when it passes

| When | Check | Passes when | Log |
|---|---|---|---|
| Before | Environment fingerprint written | `runs/F1_final/ENVIRONMENT_before.{txt,sha256}` exist | V-13 |
| Before | Java pinned, files read-only | `brew list --pinned` shows `openjdk@21`; saving a source file fails | V-13 |
| Before | Learner self-check | "FadingBandit self-check passed" | V-13 |
| Before | Golden reruns | 3 earlier runs made again are byte-identical (`same.sh`). They were made on 2026-10-27 with `ENVIRONMENT_dry`; they count for the final runs if the simulator and Java lines of `ENVIRONMENT_before.sha256` equal those of `ENVIRONMENT_dry.sha256`, otherwise they are made again | V-13 |
| Before | The check scripts work | `check_runs.py` passes on earlier runs and fails on a copy with one number changed; `analyze.py --self-test` passes, and one of its numbers matches a recount by hand | V-13 |
| After | Nothing changed during the runs | `ENVIRONMENT_after.sha256` = `ENVIRONMENT_before.sha256`, and all 1000 `meta.txt` files carry the same fingerprint and Java line | V-14 |
| After | Every run is complete and correct | 1000 runs, exit 0, 8 result files each; `run.log` matches the folder's policy, phones, seed and frozen values | V-14 |
| After | The simulated world behaves as described | config, task count, same-workload, door-rule and bookkeeping checks all PASS | V-14 |
| After | Results can be repeated | 10 random final runs (≤ 600 phones), made again, are byte-identical | V-15 |
| Analysis | The numbers are right | for one point, the mean and CI from `analyze.py` match a recount by hand from the 10 result files | R-5 |

## 8. How to trace any number on a slide back to its source

1. **Slide → table:** every graph point comes from `runs/F1_final/analysis/` (policy, phone count, measure).
2. **Table → runs:** that row is the mean of 10 runs, `runs/F1_final/<policy>/n<phones>_s<seed>/` for the 10 final seeds.
3. **Run → raw number:** `out/SIMRESULT_*_ALL_APPS_GENERIC.log`, line 2: field 1 = done, 2 = failed, 5 = service time (LOG.md V-8).
4. **Run → setup:** `meta.txt` gives the fingerprint of the environment list, and `ENVIRONMENT_before.sha256` lists every file it covers.
5. **Setup → code:**
   - `sim_project/ORIGIN_DIFFS.patch` shows every line we changed from the professor's code;
   - `IMPLEMENTATION.md` explains each one;
   - `LOG.md` says why.

---

## 9. What happened (added 2026-11-23, after the runs; LOG.md C-26)

Sections 1-8 above are the plan as it was written before the runs, and they are left exactly as they were. This section reports how the experiment actually went, including the two places where it differed from the plan.

### 9.1 The runs

- **Plan (§6):** about 26-30 hours, plus about 1 hour of checks. A stop was allowed for, since rerunning the command continues where it stopped.
- **What happened:** the runs started on 2026-10-27 at 10:11:26, and all 1000 finished on 2026-11-05 at 08:05:11, with 0 failed runs.
- **Why it took longer:** in between, the runs were:
  - stopped once at the user's request, because of the battery;
  - frozen 4 times for the user's day schedule;
  - stopped twice by the end of a Claude Code session.

  Every event is logged in LOG.md R-4 with its reason, and with its time where it is known. *[Corrected in C-36, 2026-12-04: the stops are not the only reason. Even without them, the runs needed about 34-35 hours, not 26-30: the running stretches between the times in LOG.md R-4 add up to about 35 hours, which still includes the work lost at the stops, and the wall times of the 1000 finished runs (about 241 hours, C-26) give about 34 hours with 7 at once. One reason: the afternoon of 2026-10-27 was slow, about 2.3% of the work per hour against about 3.2% per hour the next night (R-4, Pause 2). R-4 notes that other apps used about 4 of the 10 cores that afternoon; this was not tested further.]*
- **Total time:** the wall times of the 1000 runs (`time.txt`, "real") add up to 237.5 hours, and their CPU times ("user") to 230.8 hours, with 7 runs at a time. For the 14 runs that were frozen and continued, "real" stops at the freeze, so the true wall-time total is about 3.5 hours higher (LOG.md C-26).
- **Work lost to stops:**
  - **Killed runs** (7 at each of the 3 stops) had no result yet. They were started again from the beginning.
  - **Frozen runs:** 14 runs were frozen partway through and later continued from where they stopped. The simulator counts simulated time, so a freeze should not change a result. None of these 14 was among the V-15 reruns.
  - **Finished runs** were never touched.

### 9.2 Deviation 1: two checks failed and were accepted

- **Plan (§7):** "config, task count, same-workload, door-rule and bookkeeping checks all PASS".
- **What happened:** 12 of the 14 result checks passed, and 2 failed (LOG.md V-14). V-14 first wrote "13 PASS"; this was corrected in C-25. Both failures come from how the simulator's logger files **unfinished** tasks:
  1. **Tasks stuck in the network** are filed as "unfinished on the phone" (F-9). So rules that never use the phone show a few unfinished "phone" tasks. *[Corrected in C-36, 2026-12-04: "a few" means 1-411 per run, at most 0.195% of a run's tasks. This holds for NETWORK_BASED and UTILIZATION_BASED at every phone count, and for EDGE_UTIL_HEURISTIC up to 600 phones (at 700 phones it uses the phone in 1 of the 10 runs, and from 800 phones in all 10). On the phone line these runs have 0 done and 0 failed tasks (LOG.md V-14; the raw `*_ALL_APPS_GENERIC.log` files).]*
  2. **One warm-up task** in 2 PLAIN_BANDIT runs was still unfinished at the end, and the logger counts it. This gives +1 task in the same-workload check.
- **These are bookkeeping, not wrong runs.** Failure 2 was proved by rerunning the 2 runs, plus 2 controls, with a print-only diagnostic patch (`runs/V14_fail2_proof/diag.patch`). Their result files were identical to the final runs.
- **The user accepted both explained failures** on 2026-11-05 ("Accept, go V-15").

### 9.3 Deviation 2: one measure was redefined after the results were seen

- **Change:** C-22 changed the door shares ("sent to phone / edge / cloud %") to divide by done + failed tasks, instead of done + failed + unfinished.
- **Why:** unfinished tasks that are still uploading have no door yet, but are filed under "phone" (deviation 1, item 1). So all unfinished tasks were left out of the shares.
- **Effect:**
  - only the share rows changed, and by at most 0.261 points;
  - the two main measures, failed % and service time, and all 180 tests are byte-identical;
  - the old output is kept in `runs/F1_final/analysis_C20/`.

### 9.4 Added beyond the plan

- **Plots** of the results (C-23). Every point comes from `analysis/summary.csv`.
  *[Corrected in C-35, 2026-12-04: There are now 8 figures (C-23, C-28, C-30, C-31), with captions in `runs/F1_final/analysis/plots/CAPTIONS.md`. Figures 1-6 and 8 come from `analysis/summary.csv`; figure 7 comes from `analysis/tests.csv` (`scripts/plots.py`; LOG.md C-30).]*
- **A dated backup** of the project (C-24).
- **Corrections of some result sentences** (C-25). The result numbers were right, but some sentences, the headline among them, said more than the numbers show. One check count in V-14 was also corrected (§9.2).
- **Two caveats about PLAIN_BANDIT** (C-25):
  - its BETA was tuned on the same grid as ours, although its scores are about 4000 times smaller for a typical task. A later check on the pilot seeds (LOG.md D-15, R-6) found a better value, BETA = 0.01, but only at light and middle load. *[Corrected in C-36, 2026-12-04: only 200, 600 and 1000 phones were tried (R-6): 0.01 was better at 200 and 600 phones and worse at 1000.]* At heavy load a smaller BETA makes PLAIN worse *[Updated after R-6, 2026-11-23; that update was not logged at the time (V-16, appendix row 154). Before it, the sentence ended "..., so it was probably not tuned well;" (backup term_project_2026-11-23b). Marked in C-35, 2026-12-04]*;
  - most of its heavy-load failures are tasks sent to an already full phone ("no VM room" on the phone).
- **A check of PLAIN_BANDIT's BETA on its own scale** (D-15, C-27, R-6), report only: 54 runs on the 3 pilot seeds (6 smaller BETA values × 200, 600 and 1000 phones × 3 seeds). The tuning rule picked BETA = 0.01. Of the 3 phone counts tried, it beat BETA = 0.1 only at 200 and 600 phones, and was worse at 1000 (means of the 3 pilot seeds; no test). The final runs, tables, tests and figures are unchanged; PLAIN_BANDIT with BETA = 0.1 stays the rival. *[Added in C-35, 2026-12-04]*
- **"No VM room" split by door** (C-29): 3 new measures, "failed: no VM room on phone / edge / cloud %", which add 300 rows to `analysis/summary.csv` (3 measures × 10 policies × 10 phone counts). They were added after the results were seen, as extra measures to explain the main ones; §2 already lists "no VM room" among the failure reasons. C-29 left the main measures, the 2400 earlier summary rows and `tests.csv` unchanged, so this is not counted as a deviation. The saved copy `runs/F1_final/analysis_C20/` is the output from before C-22 (§9.3), so it also lacks these 300 rows. *[Added in C-35, 2026-12-04]*
- **Later work on the write-up and the records:** related work (C-32), a third backup (C-33), the abstract (C-34), a cross-check of the whole project (V-16, `CROSSCHECK_2026-12-04.md`) and the corrections that followed it, with backups before and after them (C-35). None of them changed a run, a table or a figure image; C-35 corrected some figure captions in `runs/F1_final/analysis/plots/CAPTIONS.md`. *[Added in C-35, 2026-12-04]*

- **An estimate of the phone's energy** (C-37, 2026-12-07), made after the results were seen: `scripts/energy.py`, output in `runs/F1_final/analysis/energy/`. Energy was not part of the plan (§2) and is not simulated; the estimate applies published example powers to the logged times and is not tested. It changes no run, table or figure. *[Updated in C-38, 2026-12-07: the model now uses measured 2013-2019 phone values instead of Kumar & Lu's 2010 PDA example.]*

### 9.5 What did not change

These all stayed exactly as fixed in §1-§3:
- the 10 policies, the 10 phone counts and the 10 final seeds;
- the frozen learner values;
- the two main measures (failed % and service time) and the statistics. The door shares changed their denominator; see §9.3.

In addition:
- no finished final run was overwritten, redone or replaced. Only killed, unfinished runs were started again, and the V-14 and V-15 reruns went into separate folders;
- the environment fingerprint list was the same before the runs, after them (V-14), and for the V-15 reruns (V-15). The V-14 proof reruns used a print-only patched copy on purpose;
- 10 randomly drawn final runs, made again, gave byte-identical results (V-15). *[Corrected in C-36, 2026-12-04: identical apart from line 7 of each `*_ALL_APPS_GENERIC.log` file. That line holds the wall-clock time and the decision time (orchestrator overhead), which are never repeatable, so `scripts/same.sh` ignores it (V-15). The same holds for "byte-identical" in §4 (row "Repeatability") and §7 (rows "Golden reruns" and "Results can be repeated").]*

### 9.6 Where the results are

- **Tables:** `runs/F1_final/analysis/`.
- **Figures:** `runs/F1_final/analysis/plots/`.
- **Results in words:** LOG.md R-5, read together with its corrections in C-25. *[Corrected in C-35, 2026-12-04: also read the cross-check, `CROSSCHECK_2026-12-04.md` (V-16), and its corrections (C-35).]*
- **Limitations:** IMPLEMENTATION.md §7.
