#!/bin/bash
# Usage: same.sh <run folder A> <run folder B>
# Compares every result file in A/out and B/out. Line 7 of *_ALL_APPS_GENERIC.log holds wall-clock
# time and orchestrator overhead (host timing, never reproducible), so that line alone is ignored.
a=$1/out; b=$2/out; bad=0; n=0
for f in $(ls "$a"); do
  n=$((n+1))
  if [ ! -f "$b/$f" ]; then echo "missing in B: $f"; bad=$((bad+1)); continue; fi
  case $f in
    *_ALL_APPS_GENERIC.log) diff <(sed 7d "$a/$f") <(sed 7d "$b/$f") > /dev/null || { echo "differs: $f"; bad=$((bad+1)); } ;;
    *) cmp -s "$a/$f" "$b/$f" || { echo "differs: $f"; bad=$((bad+1)); } ;;
  esac
done
echo "compared $n files, $bad differ"
[ "$bad" -eq 0 ]
