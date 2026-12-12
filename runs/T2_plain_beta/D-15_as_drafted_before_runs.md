### D-15: A check of PLAIN_BANDIT's BETA on its own scale (pilot seeds, report only)

- **The user's choices (2026-11-23):** "Yes, cost it first", then "6 values, report only".
- **Why:** C-25 point 8. PLAIN's scores are about 4000 times smaller than ours for a typical task, but it was tuned on our BETA grid of 0.1-1. So its BETA = 0.1 was probably too large. This check measures how much that matters.
- **Written before any of these runs**, so the plan cannot be bent to fit the result.

**What is run**

- **Setting:** PLAIN_BANDIT with BETA = 0.01, 0.001, 0.0001, 0.00001, 0.000001 and 0.
  - Rough size of PLAIN's "unsure bonus" for a typical task, from about 0.004 at 0.01, down to about 0.00004 at 0.000001, and none at 0.
  - The gaps between its door scores are about 0.0001 (C-25 point 8).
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
