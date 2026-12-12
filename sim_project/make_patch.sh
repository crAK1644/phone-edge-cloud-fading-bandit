#!/bin/bash
# Usage: bash make_patch.sh > ORIGIN_DIFFS.patch
# Diffs each of our files against the professor's file it started from, at EdgeCloudSim commit 83969dd (LOG.md C-9, C-16).
set -u
cd "$(dirname "$0")"
G=/Users/ayberkkarataban/CMPE583/EdgeCloudSim
A=src/edu/boun/edgecloudsim/applications
echo "# Every line we changed, against the professor's original files at EdgeCloudSim commit 83969dd."
echo "# Made by term_project (LOG.md C-9; remade with make_patch.sh). Read with any diff viewer. '-' = original line, '+' = our line."
echo "# FadingBandit.java is new (no original), so it is not in this file; see IMPLEMENTATION.md."
pair() { # pair <original path> <our path>
  diff -u --label "original: $1" --label "ours: $2" <(git -C "$G" show "83969dd:$1") "$2"
}
for f in MainApp SampleScenarioFactory SampleEdgeOrchestrator SampleMobileDeviceManager SampleNetworkModel; do
  pair $A/tutorial3/$f.java $A/phone_edge_cloud/$f.java
done
pair $A/tutorial2/SampleMobileServerManager.java $A/phone_edge_cloud/SampleMobileServerManager.java
pair $A/sample_app5/MultiArmedBanditHelper.java $A/phone_edge_cloud/MultiArmedBanditHelper.java
pair src/edu/boun/edgecloudsim/utils/SimLogger.java src/edu/boun/edgecloudsim/utils/SimLogger.java
exit 0
