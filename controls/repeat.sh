#!/usr/bin/env bash
# From the repo root on a fresh rc-sec cluster with network policy enforcement.
set -euo pipefail
[[ $(kubectl config current-context) == kind-rc-sec ]]
[[ ! -e rehearsal/evidence/controls.json ]] || { echo 'Use a fresh working copy without rehearsal/ to preserve existing evidence'; exit 1; }
docker build -t local/reader:probe .
docker build -f candidate.Dockerfile --build-arg BASE=local/reader:probe -t local/reader:patched .
mkdir -p rehearsal/evidence
(
  cd rehearsal
  bash ../promotion.sh local/reader:probe >evidence/original.txt || test $? = 42
  bash ../promotion.sh local/reader:patched >evidence/patched.txt
  CANDIDATE=local/reader:patched bash ../release.sh
  cp ../policy.rego .
  trap 'rm -f policy.rego' EXIT
  python3 ../verify.py
  python3 ../monitor.py
)
python3 controls/run.py
python3 controls/draw.py
