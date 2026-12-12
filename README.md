# Phone, Edge or Cloud? A Forgetting Bandit for Task Offloading

CMPE 586 term project (Department of Computer Engineering), built on [EdgeCloudSim](https://github.com/CagataySonmez/EdgeCloudSim).

Each phone can run a task itself, send it to an edge server, or send it to the cloud. `FADING_BANDIT` is a learner on every phone: it keeps its own notebook, lets old results fade (half-life 60 simulated seconds), scores a lost task as a fixed cost of 4, and clears its edge and cloud notes at each new place. It is compared with the course's five rules and the course's bandit (`PLAIN_BANDIT`) over 1000 paired runs: 10 policies, 100 to 1000 phones, 10 seeds.

## What is where

| Path | Contents |
|---|---|
| `sim_project/` | The simulation: a standalone copy of EdgeCloudSim with our scenario under `src/.../applications/phone_edge_cloud/`. `ORIGIN_DIFFS.patch` lists every line changed against the original code. |
| `config/` | Scenario settings (tutorial2's files with the logged changes). |
| `scripts/` | Tuning, final runs, checks, analysis, tests and plots. |
| `runs/F1_final/` | The 1000 final runs; `analysis/` holds `summary.csv`, `tests.csv`, the energy estimate and the figures. |
| `runs/T1_tuning/`, `runs/T2_plain_beta/` | Tuning runs on the pilot seeds. |
| `runs/V*`, `runs/R1_*` | Verification runs. |
| `LOG.md` | Every decision, change, run and check, in order. |
| `IMPLEMENTATION.md`, `EXPERIMENT.md`, `CONFIG.md` | The code, the experiment plan and every setting, in plain words. |
| `RELATED_WORK.md`, `ABSTRACT.md` | Related work and the abstract. |

## Rebuild and run

Java 21. `sim_project/build.sh` compiles the code; `scripts/final.sh` runs the final experiment. The learner's self-check:

```bash
java -cp sim_project/bin edu.boun.edgecloudsim.applications.phone_edge_cloud.FadingBandit
```

Plots need Python with the packages in `requirements-plots.txt`.

## Licence

`sim_project/` is derived from EdgeCloudSim and is under the GNU GPL v3 (`sim_project/LICENSE`).
