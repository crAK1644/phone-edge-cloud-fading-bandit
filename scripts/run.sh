#!/bin/sh
# Usage: run.sh <app package> <run folder> <seed>
# Runs <app>.MainApp on the three config files inside <run folder>, writes results to <run folder>/out,
# console output to run.log, and wall time / memory to time.txt.
# Code comes from the standalone project term_project/sim_project (LOG.md C-9).
# SIM=<folder> picks another code base, e.g. SIM=/Users/ayberkkarataban/CMPE583/EdgeCloudSim to rerun runs made before C-9.
# JOPTS="<java options>" adds Java options, e.g. JOPTS="-Dlearner.h=30 -Dlearner.F=2 -Dlearner.beta=0.5" (LOG.md C-14).
set -eu
app=$1; dir=$2; seed=$3
E=${SIM:-/Users/ayberkkarataban/CMPE583/term_project/sim_project}
cd "$dir"
mkdir -p out
/usr/bin/time -l /opt/homebrew/opt/openjdk@21/bin/java -Dedgecloudsim.seed="$seed" ${JOPTS:-} \
  -cp "$E/bin:$E/lib/cloudsim-7.0.0-alpha.jar:$E/lib/commons-math3-3.6.1.jar:$E/lib/colt.jar" \
  "edu.boun.edgecloudsim.applications.$app.MainApp" \
  default_config.properties edge_devices.xml applications.xml out 1 > run.log 2> time.txt
