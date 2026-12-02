#!/bin/bash
# Verifier: feature tests + regression subset; writes 0/1 to the reward file.
# Harbor contract: the reward file decides the grade; this script's own exit
# code is ignored. Defaults are the in-container paths; the factory's local
# validation overrides them via environment variables.
set -u
export PYTHONDONTWRITEBYTECODE=1
APP_DIR="${APP_DIR:-/app}"
TESTS_DIR="${TESTS_DIR:-/tests}"
REWARD_FILE="${REWARD_FILE:-/logs/verifier/reward.txt}"

reward=0
cd "$APP_DIR" || exit 1
if python3 -m pytest "$TESTS_DIR/test_option_relationships.py" -q -p no:cacheprovider \
    && python3 -m pytest tests/test_options.py tests/test_context.py -q -p no:cacheprovider; then
    reward=1
fi
mkdir -p "$(dirname "$REWARD_FILE")"
echo "$reward" > "$REWARD_FILE"
