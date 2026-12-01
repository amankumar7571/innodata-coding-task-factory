#!/bin/bash
# Validate the generated Harbor dataset: harbor lint + pipeline check
# (spec verification + fresh-render diff + rendered-task validation).
# Full `harbor run` oracle/nop trials need Docker; they run automatically
# here only when a working Docker daemon is present, otherwise the pipeline's
# host-pytest validation (same pristine-vs-oracle checks, no containers) is
# used and the skip is stated explicitly.
# This script does NOT do spec verification itself — `factory.build`
# (invoked below with --check) does that. It clones the base repo if
# needed, passes --base everywhere, and parses `harbor run` job output
# for rewards (harbor run exits 0 even when trials fail).
set -eu
cd "$(dirname "$0")/.."

BASE_COMMIT="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
BASE_DIR="${BASE_DIR:-./click}"

if [ ! -d "$BASE_DIR/src/click" ]; then
    echo "== cloning base repo (pallets/click 8.5.1) to $BASE_DIR =="
    git clone --depth 1 --filter=blob:none --branch 8.5.1 \
        https://github.com/pallets/click.git "$BASE_DIR"
fi
git -C "$BASE_DIR" rev-parse HEAD | grep -qx "$BASE_COMMIT" \
    || { echo "base checkout HEAD != $BASE_COMMIT"; exit 1; }

echo "== harbor lint =="
harbor lint tasks/* || exit 1

echo "== pipeline check (spec verification + fresh-render diff + rendered-task validation) =="
python3 -m factory.build --check --base "$BASE_DIR" || exit 1

if docker info >/dev/null 2>&1; then
    echo "== harbor run: oracle (expect reward 1 on every task) =="
    harbor run -p tasks/ -a oracle -n 1 -o jobs-oracle
    echo "== harbor run: nop (expect reward 0 on every task) =="
    harbor run -p tasks/ -a nop -n 1 -o jobs-nop
    echo "== parsing job results for rewards =="
    python3 - <<'EOF'
import sys
from pathlib import Path

def check(jobs_dir, expect):
    rewards = sorted(Path(jobs_dir).rglob("reward.txt"))
    if not rewards:
        print(f"{jobs_dir}: no reward.txt files found — harbor run produced no results")
        sys.exit(1)
    bad = [str(p) for p in rewards if p.read_text().strip() != expect]
    print(f"{jobs_dir}: {len(rewards)} reward files, expect {expect} each")
    if bad:
        print("mismatched rewards in: " + ", ".join(bad))
        sys.exit(1)

check("jobs-oracle", "1")
check("jobs-nop", "0")
print("harbor run rewards match expectations")
EOF
else
    echo "== harbor run SKIPPED: no working Docker daemon on this machine =="
    echo "Run on a Docker-capable machine: harbor run -p tasks/ -a oracle -n 1"
    echo "and: harbor run -p tasks/ -a nop -n 1"
fi
