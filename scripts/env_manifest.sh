#!/bin/sh
# Usage: env_manifest.sh <prefix>        e.g. env_manifest.sh runs/F1_final/ENVIRONMENT_before
# Writes <prefix>.sha256: a SHA-256 fingerprint of every file the final runs depend on
#   (sim_project: sources, classes, libraries; config; scripts; the whole Java installation),
# and <prefix>.txt: the machine, OS and Java in words. (LOG.md D-14, C-20; EXPERIMENT.md section 4)
# Two environments are the same exactly when their .sha256 files are identical.
set -eu
T=$(cd "$(dirname "$0")/.." && pwd)                          # term_project
J=$(cd /opt/homebrew/opt/openjdk@21 && pwd -P)/libexec/openjdk.jdk/Contents/Home   # the real Java folder behind the link
mkdir -p "$(dirname "$1")"
out=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")

# Project files with paths relative to term_project, then the Java files with absolute paths; sorted so the order never changes
(cd "$T" && find sim_project config scripts -type f ! -name .DS_Store ! -path '*/__pycache__/*' | LC_ALL=C sort | tr '\n' '\0' | xargs -0 shasum -a 256) > "$out.sha256"
find "$J" -type f | LC_ALL=C sort | tr '\n' '\0' | xargs -0 shasum -a 256 >> "$out.sha256"

{
  echo "Environment record, written $(date '+%Y-%m-%d %H:%M:%S %Z')"
  echo "fingerprint list: $(basename "$out").sha256 ($(wc -l < "$out.sha256" | tr -d ' ') files), its own SHA-256: $(shasum -a 256 < "$out.sha256" | cut -d' ' -f1)"
  echo "java folder: $J"
  echo "java -version:"; /opt/homebrew/opt/openjdk@21/bin/java -version 2>&1 | sed 's/^/  /'
  echo "homebrew pinned formulae: $(brew list --pinned 2>/dev/null | tr '\n' ' ')"
  echo "macOS: $(sw_vers -productVersion) (build $(sw_vers -buildVersion))"
  echo "kernel: $(uname -a)"
  echo "machine: $(sysctl -n hw.model), $(sysctl -n hw.ncpu) cores ($(sysctl -n hw.perflevel0.physicalcpu) performance + $(sysctl -n hw.perflevel1.physicalcpu) efficiency), $(( $(sysctl -n hw.memsize) / 1073741824 )) GB memory"
} > "$out.txt"
cat "$out.txt"
