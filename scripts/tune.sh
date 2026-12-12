#!/bin/bash
# Usage: tune.sh <tuning folder> <runs in parallel>
# Tuning runs for the two learners (LOG.md D-11, R-2): one run folder per (setting, phones, pilot seed),
# each with our config set to one phone count and one policy. Runs the longest (1000 phones) first.
# A run whose results already exist is skipped, so the script can be started again after a stop.
set -eu
T=$(cd "$(dirname "$0")/.." && pwd)            # term_project
out=$(mkdir -p "$1" && cd "$1" && pwd); par=$2
jobs=$out/jobs.txt; : > "$jobs"

add() { # add <label> <policy> <java options>
  for n in 1000 600 200; do for s in 20261023 1155279005 1959278633; do
    d=$out/$1/n${n}_s$s; mkdir -p "$d"
    cp "$T"/config/applications.xml "$T"/config/edge_devices.xml "$d"/
    sed -e "s/^min_number_of_mobile_devices=.*/min_number_of_mobile_devices=$n/" \
        -e "s/^max_number_of_mobile_devices=.*/max_number_of_mobile_devices=$n/" \
        -e "s/^orchestrator_policies=.*/orchestrator_policies=$2/" \
        "$T"/config/default_config.properties > "$d"/default_config.properties
    echo "$d $s $3" >> "$jobs"
  done; done
}
for b in 0.1 0.25 0.5 1; do   # 0.1 added by LOG.md D-12 (R-3)
  add PLAIN_BANDIT_b$b PLAIN_BANDIT "-Dlearner.beta=$b"
  for h in 30 60 120; do for F in 2 4 8; do
    add FADING_BANDIT_h${h}_F${F}_b$b FADING_BANDIT "-Dlearner.h=$h -Dlearner.F=$F -Dlearner.beta=$b"
  done; done
done

# 1000-phone runs first, then 600, then 200 (stable sort keeps the rest in order)
grep /n1000_ "$jobs" > "$jobs.sorted" || true
grep /n600_ "$jobs" >> "$jobs.sorted" || true
grep /n200_ "$jobs" >> "$jobs.sorted" || true
xargs -P "$par" -L 1 sh -c '
  d=$0; s=$1; shift            # $0 = folder, $1 = seed, the rest = Java options
  ls "$d"/out/*_ALL_APPS_GENERIC.log >/dev/null 2>&1 && exit 0
  JOPTS="$*" sh '"$T"'/scripts/run.sh phone_edge_cloud "$d" "$s"
  echo "exit=$? $d" >> '"$out"'/done.txt' < "$jobs.sorted"
echo "all runs finished: $(grep -c . "$out"/done.txt) recorded, $(grep -vc '^exit=0 ' "$out"/done.txt || true) failed"
