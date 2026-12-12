# Figure captions (LOG.md C-31)

The figures are drawn by `scripts/plots.py` from `../summary.csv`; figure 7 is drawn from `../tests.csv`. All results come from the final runs.

**Common definitions:**

- **Runs:** 10 seeds per policy and phone count. Each run is 30 simulated minutes, and the first 5 minutes are not counted.
- **Failed %** = failed ÷ (finished + failed) tasks. Unfinished tasks are left out (EXPERIMENT.md §2).
- **Service time** is the average over **successful** tasks only. A policy that fails many tasks can therefore look fast.
- **Error bars:** the 95% confidence interval of the mean over the 10 seeds, mean ± 2.262 × sd ÷ √10.
- **Policy names:**
  - **FADING_BANDIT** is ours.
  - **PLAIN_BANDIT** is the UCB bandit of the professor's sample_app5, changed to our 3 doors (phone, edge, cloud). Its BETA (how strongly it tries doors it is unsure about) was tuned over the same values as ours and is 0.1; sample_app5 used 1 (IMPLEMENTATION.md §4.7, LOG.md C-25 point 8).
  - **The 5 rules:** RANDOM, MOBILE_UTIL (MOBILE_UTIL_HEURISTIC), EDGE_UTIL (EDGE_UTIL_HEURISTIC), NETWORK_BASED and UTILIZATION_BASED.

---

**Figure 1 (`1_failed`): Failed tasks per phone count.**
- One line per policy, on a log scale; lower is better.
- MOBILE_UTIL keeps about 76% of tasks on the phone and fails the fewest at every load.
- From 800 phones on, ours fails fewer tasks than every other rival. Against PLAIN_BANDIT this lead comes from augmented reality only (per-app means, figure 8).
- Besides MOBILE_UTIL, at 100-600 phones ours fails significantly more tasks than PLAIN_BANDIT (100-600 phones), EDGE_UTIL and UTILIZATION_BASED (100-500) and NETWORK_BASED (500-600); see figure 7.
- EDGE_UTIL and UTILIZATION_BASED overlap up to 600 phones, because they make the same choices there.

**Figure 2 (`2_service`): Service time of successful tasks per phone count.** Lower is better.
- Only successful tasks are timed. RANDOM looks fast at 900-1000 phones, but it fails 27-28% of its tasks there.

**Figure 3 (`3_ablation`): Which parts of FADING_BANDIT matter.** The full learner (blue) against 3 versions, each with one part switched off (red):
- **no fading:** old notes keep their full weight (ours halves it every 60 simulated seconds), but the wipe at each new place stays on;
- **no failure count:** failures are not counted;
- **no wipe:** it keeps its notes after moving to a new place.

What it shows (`tests.csv`, ablation group, Holm-corrected over the 3 versions):
- **Switching off the failure count** raises failed tasks about 1.6-2.2 times at every load, about double from 600 phones on. Ours is lower on 10 of 10 seeds at every load.
  - service time (successful tasks only): ours is faster at 100-700 phones (by 0.01-0.08 s, median), but the learner without the failure count is faster at 800-1000: borderline at 800 (0.07 s; Holm p = 0.049), 0.22 s at 900 and 0.70 s at 1000 (medians). There it fails about twice as many tasks, and only its successful tasks are timed.
- **Fading has a cost at light load and helps under heavy load** (means from `../summary.csv`, against the version without fading):
  - failed %: ours fails 13-23% more at 100-500 phones (0.14-0.17 points) and 2-15% fewer from 700 (0.14-0.53 points);
  - service time: ours is 5-22% slower at 100-600 (0.20-0.44 s) and 5-9% faster from 800 (0.26-0.75 s).
- **The wipe:** from 400 phones on, the learner without it is significantly better on both measures, so the wipe has a cost. Means (`../summary.csv`): the learner without the wipe fails 3-12% fewer tasks than ours (0.04-0.55 points; from 600 phones on, 9-12% fewer, 0.22-0.55 points), and its successful tasks are about 1-3.5% faster (0.03-0.25 s). This is reported as a negative result. At 100 phones the wipe helps slightly on failed %: ours fails 0.761% against 0.789%, and is lower on 7 of 10 seeds (Holm p = 0.027).

**Figure 4 (`4_doors`): Where the tasks went.**
- The share of finished + failed tasks sent to the phone, the edge or the cloud, at 100, 600 and 1000 phones.
- Unfinished tasks are left out, because some of them have no door yet (LOG.md C-22).
- Colours: the doors are shades of one blue, from light (phone) to dark (cloud). The middle shade (edge) is the blue of ours in figures 1, 2, 3, 5 and 8; here it means the edge, not a policy.

**Figure 5 (`5_tradeoff`): Failed tasks against service time at 600, 800 and 1000 phones.**
- One point per policy, with bars for the 95% CI on each measure. Lower-left is better on both measures.
- **No policy is best on both:** MOBILE_UTIL fails the fewest tasks in every panel. At 600 and 800 phones its successful tasks are slower than ours; at 1000 phones it beats ours on both measures, and the lowest service time there belongs to RANDOM, which fails 28% of tasks.
- Ours is beaten on both measures (figure 7) by PLAIN_BANDIT and NETWORK_BASED at 600 phones and by MOBILE_UTIL at 1000; at 800 no rival beats it on both.
- Energy is not modelled.

**Figure 6 (`6_fail_reasons`): Why tasks failed, at 100, 600 and 1000 phones.**
- A grid of numbers: each row is a policy, the first column is its failed %, and the other columns split it by reason. The reasons add up to the first column, apart from rounding.
- Darker gray means more, within each panel. Gray is used, not colour, because each of the 7 policies already has its own colour in figures 1, 2, 5 and 8.
- "No VM room: phone" means the phone's own VM was full. At 1000 phones, 12 of PLAIN_BANDIT's 13 points are of this kind.
- "No VM room: edge" happens only for NETWORK_BASED.
- Reasons that never occur are left out: no VM room on the cloud, out of WLAN range, and MAN or GSM bandwidth.

**Figure 7 (`7_tests`): Every main test in one grid.**
- Each cell compares ours with one rival at one phone count, using a paired exact Wilcoxon signed-rank test over the 10 seeds, Holm-corrected over the 6 rivals.
  - **+** ours better (p < 0.05);
  - **=** no significant difference (not proof of equal);
  - **−** ours worse.
- Over the 60 cells per measure: failed % 27 / 5 / 28, service time 37 / 2 / 21 (better / no difference / worse).

**Figure 8 (`8_per_app`): Failed tasks for each app separately** (augmented reality, health, infotainment).
- Log scale from 0.1% to 50%, the same in all 3 panels.
- MOBILE_UTIL fails fewer Health and Infotainment tasks than 0.1%, so it is below the scale there; its range is written in each of those panels.
  - Health: 0.00036-0.0013%, about 1 task in 100,000.
  - Infotainment: 0.015-0.027%.
- EDGE_UTIL and UTILIZATION_BASED overlap up to 600 phones, as in figure 1.
- PLAIN_BANDIT fails fewer Health and Infotainment tasks than ours at almost every load, and 2-5 times fewer at 800-1000 phones, where the 95% CIs do not overlap. These are means; no test was run per app.
- So, against PLAIN_BANDIT, the lead of ours from 800 phones on (figure 1) comes from augmented reality only. At 1000 phones ours fails 7.87% of augmented reality tasks and PLAIN_BANDIT 25.45%. At 1000 phones, most of PLAIN_BANDIT's failed tasks are augmented reality tasks sent to a phone that was already full (figure 6, "No VM room: phone"; LOG.md C-25 point 9).
