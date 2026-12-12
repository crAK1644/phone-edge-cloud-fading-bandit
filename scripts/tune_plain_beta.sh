#!/bin/bash
# Usage: tune_plain_beta.sh <folder> <runs in parallel>        e.g. tune_plain_beta.sh runs/T2_plain_beta 7
# The PLAIN_BANDIT BETA check of LOG.md D-15 (script: C-27). Same as tune.sh (R-2, R-3), but only PLAIN_BANDIT, with
# the 6 BETA values of D-15 on PLAIN's own score scale. Same pilot seeds and phone counts as tune.sh; no final seed.
# Also links the 4 old PLAIN folders of runs/T1_tuning into <folder>, so pick.py sees all 10 values at once.
# A run whose results already exist is skipped, so the script can be started again after a stop.
set -eu
T=$(cd "$(dirname "$0")/.." && pwd)            # term_project
out=$(mkdir -p "$1" && cd "$1" && pwd); par=$2
jobs=$out/jobs.txt; : > "$jobs"

for old in "$T"/runs/T1_tuning/PLAIN_BANDIT_b*; do ln -sfn "$old" "$out/$(basename "$old")"; done

for b in 0.01 0.001 0.0001 0.00001 0.000001 0; do
  for n in 1000 600 200; do for s in 20261023 1155279005 1959278633; do   # 1000 phones first: the longest runs
    d=$out/PLAIN_BANDIT_b$b/n${n}_s$s; mkdir -p "$d"
    cp "$T"/config/applications.xml "$T"/config/edge_devices.xml "$d"/
    sed -e "s/^min_number_of_mobile_devices=.*/min_number_of_mobile_devices=$n/" \
        -e "s/^max_number_of_mobile_devices=.*/max_number_of_mobile_devices=$n/" \
        -e "s/^orchestrator_policies=.*/orchestrator_policies=PLAIN_BANDIT/" \
        "$T"/config/default_config.properties > "$d"/default_config.properties
    echo "$d $s -Dlearner.beta=$b" >> "$jobs"
  done; done
done

grep /n1000_ "$jobs" > "$jobs.sorted"; grep /n600_ "$jobs" >> "$jobs.sorted"; grep /n200_ "$jobs" >> "$jobs.sorted"
xargs -P "$par" -L 1 sh -c '
  d=$0; s=$1; shift            # $0 = folder, $1 = seed, the rest = Java options
  ls "$d"/out/*_ALL_APPS_GENERIC.log >/dev/null 2>&1 && exit 0
  JOPTS="$*" sh '"$T"'/scripts/run.sh phone_edge_cloud "$d" "$s"
  echo "exit=$? $(date "+%F %T") $d" >> '"$out"'/done.txt' < "$jobs.sorted"
echo "all runs finished: $(grep -c . "$out"/done.txt) recorded, $(grep -vc '^exit=0 ' "$out"/done.txt || true) failed"
