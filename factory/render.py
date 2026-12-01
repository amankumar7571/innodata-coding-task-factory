"""Render Harbor task packages (dual-contract layout) from specs."""

from __future__ import annotations

from pathlib import Path

from . import (
    AGENT_USER,
    BASE_COMMIT,
    BASE_REPO,
    BASE_TAG,
    FLIT_CORE_VERSION,
    IMAGE_REF,
    PYTEST_VERSION,
)
from .spec import Spec

TASK_TOML_TEMPLATE = """schema_version = "1.4"

[task]
name = "innodata/{name}"
version = "1.0.0"
description = "{title}"
authors = [{{ name = "Aman Kumar" }}]

[metadata]
base_commit = "{base_commit}"
base_repo = "{base_repo}"
base_tag = "{base_tag}"

[verifier]
timeout_sec = 900.0
environment_mode = "separate"

[agent]
timeout_sec = 900.0
user = "{agent_user}"

[[artifacts]]
source = "/app/src/click"

[environment]
build_timeout_sec = 600.0
"""

DOCKERFILE_TEMPLATE = """FROM {image_ref}

# Click at the pinned base commit; pytest pinned for reproducibility.
# apt git is pinned to the bookworm 2.39 line; the clone is shallow
# (--depth 1 on the 8.5.1 tag, which points at the pinned commit) and
# blobless, so the build fetches as little as possible. Build deps are
# pinned too: flit_core is installed first and `pip install -e .` runs
# with --no-build-isolation so no unpinned build backend is fetched.
RUN apt-get update \\
    && apt-get install -y --no-install-recommends git=1:2.39.* \\
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 {agent_user}

WORKDIR /app

RUN git clone --depth 1 --filter=blob:none --branch 8.5.1 {base_repo}.git . \\
    && git checkout {base_commit} \\
    && chown -R {agent_user}:{agent_user} /app

RUN pip install --no-cache-dir flit_core=={flit_core_version} \\
    && pip install --no-cache-dir --no-build-isolation -e . pytest=={pytest_version}

USER {agent_user}
"""

SOLVE_SH = """#!/bin/bash
# Harbor oracle: apply the gold patch to the pristine checkout in /app.
set -e
cd /app
git apply /solution/solution.patch
exit 0
"""

TEST_SH_TEMPLATE = """#!/bin/bash
# Verifier: feature tests + regression subset; writes 0/1 to the reward file.
# Harbor contract: the reward file decides the grade; this script's own exit
# code is ignored. Defaults are the in-container paths; the factory's local
# validation overrides them via environment variables.
set -u
export PYTHONDONTWRITEBYTECODE=1
APP_DIR="${{APP_DIR:-/app}}"
TESTS_DIR="${{TESTS_DIR:-/tests}}"
REWARD_FILE="${{REWARD_FILE:-/logs/verifier/reward.txt}}"

reward=0
cd "$APP_DIR" || exit 1
if python3 -m pytest "$TESTS_DIR/{feature_test}" -q -p no:cacheprovider \\
    && python3 -m pytest {regression} -q -p no:cacheprovider; then
    reward=1
fi
mkdir -p "$(dirname "$REWARD_FILE")"
echo "$reward" > "$REWARD_FILE"
"""

AGENT_PATCH = ""  # Intentionally empty: the agent starts from the pristine base
# checkout (task.toml [metadata] base_commit). Applies as a no-op with
# `git apply --allow-empty`. Documented in the README.


def render_task(spec: Spec, out_dir: Path) -> Path:
    """Render one task directory. Returns the task dir path."""
    task_dir = out_dir / spec.name
    if task_dir.exists():
        raise ValueError(f"{task_dir} already exists — refusing to overwrite")
    env_dir = task_dir / "environment"
    sol_dir = task_dir / "solution"
    oracle_dir = task_dir / "oracle"
    agent_dir = task_dir / "agent"
    tests_dir = task_dir / "tests"
    for d in (env_dir, sol_dir, oracle_dir, agent_dir, tests_dir):
        d.mkdir(parents=True)

    (task_dir / "instruction.md").write_text(spec.instruction)
    (task_dir / "task.toml").write_text(
        TASK_TOML_TEMPLATE.format(
            name=spec.name,
            title=spec.title.replace('"', "'"),
            base_commit=spec.base_commit or BASE_COMMIT,
            base_repo=spec.base_repo or BASE_REPO,
            base_tag=spec.base_tag or BASE_TAG,
            agent_user=AGENT_USER,
        )
    )
    (env_dir / "Dockerfile").write_text(
        DOCKERFILE_TEMPLATE.format(
            image_ref=IMAGE_REF,
            agent_user=AGENT_USER,
            base_repo=spec.base_repo or BASE_REPO,
            base_commit=spec.base_commit or BASE_COMMIT,
            pytest_version=PYTEST_VERSION,
            flit_core_version=FLIT_CORE_VERSION,
        )
    )
    solve_sh = sol_dir / "solve.sh"
    solve_sh.write_text(SOLVE_SH)
    solve_sh.chmod(0o755)
    (sol_dir / "solution.patch").write_text(spec.oracle_patch)
    (oracle_dir / "oracle.patch").write_text(spec.oracle_patch)
    (agent_dir / "agent.patch").write_text(AGENT_PATCH)
    regression = " ".join(spec.regression_subset)
    test_sh = tests_dir / "test.sh"
    test_sh.write_text(
        TEST_SH_TEMPLATE.format(
            feature_test=spec.feature_test, regression=regression
        )
    )
    test_sh.chmod(0o755)
    for fname, content in spec.test_files.items():
        (tests_dir / fname).write_text(content)
    return task_dir
