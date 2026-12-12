#!/bin/sh
# Usage: sh build.sh
# Compiles every source file under src/ into a fresh bin/ folder (JDK 21, 3 libraries in lib/).
set -eu
cd "$(dirname "$0")"
rm -rf bin
mkdir bin
/opt/homebrew/opt/openjdk@21/bin/javac -nowarn \
  -cp "lib/cloudsim-7.0.0-alpha.jar:lib/commons-math3-3.6.1.jar:lib/colt.jar" \
  -d bin $(find src -name '*.java')
echo "built $(find bin -name '*.class' | wc -l | tr -d ' ') classes into bin/"
