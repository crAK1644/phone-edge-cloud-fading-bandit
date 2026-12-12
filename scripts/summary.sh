#!/bin/sh
# Usage: summary.sh <run folder>...
# One line per policy result: phones, policy, failed share, average service time, and where tasks went.
# Door shares count done + failed tasks only (unfinished ones are left out, see LOG.md F-9).
# Columns read from *_ALL_APPS_GENERIC.log: line 2 = all, 3 = edge, 4 = cloud, 5 = phone; fields 1-2 = done, failed; 5 = service time.
for d in "$@"; do
  for f in "$d"/out/*_ALL_APPS_GENERIC.log; do
    name=$(basename "$f" _ALL_APPS_GENERIC.log); name=${name#SIMRESULT_DEFAULT_SCENARIO_}
    awk -F';' -v name="$name" '
      NR==2 {done=$1; failed=$2; service=$5}
      NR==3 {edge=$1+$2} NR==4 {cloud=$1+$2} NR==5 {phone=$1+$2}
      END {sent=phone+edge+cloud
           printf "%-40s failed %5.2f%%  service %5.2f s  phone %4.1f%%  edge %4.1f%%  cloud %4.1f%%\n",
             name, 100*failed/(done+failed), service, 100*phone/sent, 100*edge/sent, 100*cloud/sent}' "$f"
  done
done
