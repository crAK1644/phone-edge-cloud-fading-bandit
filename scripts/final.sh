#!/bin/bash
# Usage: final.sh <folder> <runs in parallel>        e.g. caffeinate -i bash scripts/final.sh runs/F1_final 7
# The final runs (LOG.md D-14, R-4; plain-language plan in EXPERIMENT.md): 10 policies x 10 phone counts x 10 final seeds,
# one Java run each, with the frozen learner values (the code defaults, C-18): no Java options are passed.
# Order: seed by seed, the largest phone count first. A run whose results already exist is skipped, so the same
# command continues after a stop. Before any run starts, the environment must match <folder>/ENVIRONMENT_before.sha256.
set -eu
T=$(cd "$(dirname "$0")/.." && pwd)            # term_project
out=$(cd "$1" && pwd); par=$2

# Certainty guard: refuse to run unless today's environment is byte-for-byte the recorded one
[ -f "$out/ENVIRONMENT_before.sha256" ] || { echo "missing $out/ENVIRONMENT_before.sha256: run scripts/env_manifest.sh $out/ENVIRONMENT_before first"; exit 1; }
sh "$T/scripts/env_manifest.sh" "$out/.environment_now" > /dev/null
cmp -s "$out/ENVIRONMENT_before.sha256" "$out/.environment_now.sha256" || { echo "environment differs from ENVIRONMENT_before.sha256:"; diff "$out/ENVIRONMENT_before.sha256" "$out/.environment_now.sha256" | head; exit 1; }
ENV=$(shasum -a 256 < "$out/ENVIRONMENT_before.sha256" | cut -d' ' -f1)

SEEDS="245858420 617280462 1497152357 304403160 1215800529 1375532850 1299745596 630657802 418159930 1656111506"   # D-11
POLICIES="RANDOM MOBILE_UTIL_HEURISTIC EDGE_UTIL_HEURISTIC NETWORK_BASED UTILIZATION_BASED PLAIN_BANDIT FADING_BANDIT FADING_BANDIT_NO_FADE FADING_BANDIT_NO_FAIL FADING_BANDIT_NO_WIPE"   # D-5, D-14

jobs=$out/jobs.txt; : > "$jobs"
for s in $SEEDS; do for n in 1000 900 800 700 600 500 400 300 200 100; do for p in $POLICIES; do
  d=$out/$p/n${n}_s$s
  if [ ! -f "$d/default_config.properties" ]; then   # a finished or started run keeps its files untouched
    mkdir -p "$d"
    cp "$T"/config/applications.xml "$T"/config/edge_devices.xml "$d"/
    sed -e "s/^min_number_of_mobile_devices=.*/min_number_of_mobile_devices=$n/" \
        -e "s/^max_number_of_mobile_devices=.*/max_number_of_mobile_devices=$n/" \
        -e "s/^orchestrator_policies=.*/orchestrator_policies=$p/" \
        "$T"/config/default_config.properties > "$d"/default_config.properties
  fi
  echo "$d $s $p $n" >> "$jobs"
done; done; done

xargs -P "$par" -L 1 bash -c '
  d=$0; s=$1; p=$2; n=$3
  ls "$d"/out/*_ALL_APPS_GENERIC.log >/dev/null 2>&1 && exit 0
  start=$(date "+%Y-%m-%d %H:%M:%S")
  sh '"$T"'/scripts/run.sh phone_edge_cloud "$d" "$s"; rc=$?
  { echo "policy=$p"; echo "phones=$n"; echo "seed=$s"
    echo "java=$(/opt/homebrew/opt/openjdk@21/bin/java -version 2>&1 | head -1)"
    echo "environment_sha256='"$ENV"'"
    echo "start=$start"; echo "end=$(date "+%Y-%m-%d %H:%M:%S")"; echo "exit=$rc"; } > "$d/meta.txt"
  echo "$(date "+%Y-%m-%d %H:%M:%S") exit=$rc $d" >> '"$out"'/done.txt' < "$jobs"
echo "all runs finished: $(grep -c . "$out"/done.txt) recorded, $(grep -vc ' exit=0 ' "$out"/done.txt || true) failed"
