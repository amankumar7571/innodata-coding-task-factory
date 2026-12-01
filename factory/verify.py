"""Verification: spec checks and rendered-task host validation.

Docker does not run on this VM, so Harbor's container execution is emulated
with host pytest on copies of the click tree:
- oracle run: pristine copy + oracle.patch applied -> feature tests must PASS,
  regression subset must PASS (reward 1).
- agent/nop run: pristine copy, no patch -> feature tests must FAIL (reward 0).
The rendered task's tests/test.sh is executed verbatim with APP_DIR/TESTS_DIR/
REWARD_FILE pointed at the local copies, so the script under test is the one
Harbor will run.
- Nushell gate (click-nushell-completion only): the completion script the
  oracle generates is executed with a real `nu` binary (`nu <script>`,
  exit code is the gate). `nu --ide-check` exits 0 even on garbage, so it
  is NOT a gate and is never used here. If `nu` is not installed the gate
  fails the build — install nushell 0.107.0+ or set NU_BINARY.
"""

from __future__ import annotations

import os
import shutil
import site
import subprocess
import sys
import sysconfig
import tempfile
from pathlib import Path

from .spec import Spec

# The Harbor package lives in the user site-packages (installed with
# `pip install --user`); derive it instead of hardcoding a version path.
try:
    SITE_PACKAGES = site.getusersitepackages()
except Exception:
    SITE_PACKAGES = sysconfig.get_paths()["purelib"]

# Every subprocess call has a timeout: a timed-out check is a failed
# check, never a hang.
SUBPROCESS_TIMEOUT = 900


def _env_for(workcopy: Path) -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{workcopy}/src:{SITE_PACKAGES}"
    # Never write __pycache__ next to the files under test.
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _run(cmd: list[str], cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            cmd, cwd=cwd, env=env, capture_output=True, text=True,
            timeout=SUBPROCESS_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(
            cmd, returncode=124, stdout="", stderr="timeout after 900s"
        )


def _pytest(workcopy: Path, args: list[str]) -> subprocess.CompletedProcess:
    return _run(
        [sys.executable, "-m", "pytest", *args, "-q", "-p", "no:cacheprovider"],
        cwd=workcopy,
        env=_env_for(workcopy),
    )


def verify_spec(spec: Spec, base_dir: Path) -> dict:
    """Pristine-FAIL / oracle-PASS / regression-PASS for one spec.

    Returns a dict with per-check booleans and pytest output tails.
    """
    result: dict = {"spec": spec.name}
    with tempfile.TemporaryDirectory(prefix="factory-verify-") as td:
        td = Path(td)
        pristine = td / "pristine"
        oracle = td / "oracle"
        ignore = shutil.ignore_patterns(".git", "__pycache__")
        shutil.copytree(base_dir, pristine, symlinks=True, ignore=ignore)
        shutil.copytree(base_dir, oracle, symlinks=True, ignore=ignore)
        for wc in (pristine, oracle):
            for fname, content in spec.test_files.items():
                (wc / "tests" / fname).write_text(content)
        # 1. pristine: feature tests MUST fail
        r = _pytest(pristine, [f"tests/{spec.feature_test}"])
        result["pristine_fails"] = r.returncode != 0
        result["pristine_tail"] = (r.stdout + r.stderr).strip().splitlines()[-1:]
        # 2. oracle: apply patch, feature tests MUST pass
        patch_file = td / "oracle.patch"
        patch_file.write_text(spec.oracle_patch)
        r = _run(["git", "apply", "--check", str(patch_file)], cwd=oracle, env=dict(os.environ))
        result["patch_applies"] = r.returncode == 0
        if r.returncode != 0:
            result["patch_error"] = (r.stdout + r.stderr).strip()
            return result
        r = _run(["git", "apply", str(patch_file)], cwd=oracle, env=dict(os.environ))
        result["patch_applied"] = r.returncode == 0
        r = _pytest(oracle, [f"tests/{spec.feature_test}"])
        result["oracle_passes"] = r.returncode == 0
        result["oracle_tail"] = (r.stdout + r.stderr).strip().splitlines()[-1:]
        # 3. oracle: regression subset MUST pass
        r = _pytest(oracle, spec.regression_subset)
        result["regression_passes"] = r.returncode == 0
        result["regression_tail"] = (r.stdout + r.stderr).strip().splitlines()[-1:]
        # 4. patch touches only declared files
        r = _run(["git", "apply", "--stat", str(patch_file)], cwd=oracle, env=dict(os.environ))
        touched = [
            line.split("|")[0].strip()
            for line in r.stdout.strip().splitlines()
            if "|" in line
        ]
        result["touched_files"] = touched
        result["touches_declared_only"] = all(
            t in spec.files_touched for t in touched
        ) and bool(touched)
    result["ok"] = bool(
        result.get("pristine_fails")
        and result.get("patch_applies")
        and result.get("oracle_passes")
        and result.get("regression_passes")
        and result.get("touches_declared_only")
    )
    return result


def _resolve_nu() -> str | None:
    """Find a `nu` binary: NU_BINARY env, else PATH, else ~/.local/bin/nu
    (the same user-local fallback pattern harbor_lint uses)."""
    if os.environ.get("NU_BINARY"):
        return os.environ["NU_BINARY"]
    found = shutil.which("nu")
    if found:
        return found
    local = Path.home() / ".local" / "bin" / "nu"
    return str(local) if local.is_file() else None


_NUSHELL_GENERATOR = '''\
import sys
from pathlib import Path

from click.core import Command, Group
from click.testing import CliRunner

cli = Group("mycli", commands=[Command("a"), Command("b")])
result = CliRunner().invoke(cli, env={"_MYCLI_COMPLETE": "nushell_source"})
if result.exit_code != 0:
    print(result.output, file=sys.stderr)
    sys.exit(1)
Path(sys.argv[1]).write_text(result.output)
'''


def _nushell_syntax_gate(oracle_wc: Path, td: Path) -> dict:
    """Generate the Nushell completion script from the oracle-applied
    tree and execute it with a real `nu` binary.

    `nu <script>` exits non-zero on any syntax error (verified against
    three broken mutants), so its exit code is a real gate — unlike
    `nu --ide-check`, which exits 0 even on garbage.
    """
    nu_bin = _resolve_nu()
    if not nu_bin:
        return {
            "checked": False,
            "passed": False,
            "reason": (
                "nu binary not found (install nushell 0.107.0+ or set "
                "NU_BINARY); the Nushell syntax gate cannot run"
            ),
        }
    gen = td / "gen_nushell_script.py"
    gen.write_text(_NUSHELL_GENERATOR)
    script = td / "generated.nu"
    r = _run(
        [sys.executable, str(gen), str(script)],
        cwd=oracle_wc,
        env=_env_for(oracle_wc),
    )
    if r.returncode != 0 or not script.exists():
        return {
            "checked": False,
            "passed": False,
            "reason": "could not generate the completion script",
            "generator_tail": (r.stdout + r.stderr).strip().splitlines()[-2:],
        }
    r = _run([nu_bin, str(script)], cwd=td, env=dict(os.environ))
    return {
        "checked": True,
        "passed": r.returncode == 0,
        "nu": nu_bin,
        "exit_code": r.returncode,
        "script_bytes": script.stat().st_size,
        "tail": (r.stdout + r.stderr).strip().splitlines()[-2:],
    }


def validate_rendered_task(task_dir: Path, base_dir: Path) -> dict:
    """Run a rendered task's own tests/test.sh in oracle and nop modes.

    Returns oracle/nop rewards (1/0 expected) and the script outputs.
    """
    result: dict = {"task": task_dir.name}
    task_dir = task_dir.resolve()
    test_sh = task_dir / "tests" / "test.sh"
    with tempfile.TemporaryDirectory(prefix="factory-rendered-") as td:
        td = Path(td)
        for mode in ("oracle", "nop"):
            wc = td / mode
            shutil.copytree(
                base_dir, wc, symlinks=True,
                ignore=shutil.ignore_patterns(".git", "__pycache__"),
            )
            if mode == "oracle":
                patch = td / "oracle.patch"
                patch.write_text((task_dir / "solution" / "solution.patch").read_text())
                r = _run(["git", "apply", str(patch)], cwd=wc, env=dict(os.environ))
                if r.returncode != 0:
                    result[f"{mode}_patch_error"] = (r.stdout + r.stderr).strip()
                    result[f"{mode}_reward"] = None
                    continue
            tests_dir = td / f"{mode}-tests"
            tests_dir.mkdir()
            for f in (task_dir / "tests").glob("test_*.py"):
                shutil.copy2(f, tests_dir / f.name)
            reward_file = td / f"{mode}-reward.txt"
            env = _env_for(wc)
            env["APP_DIR"] = str(wc)
            env["TESTS_DIR"] = str(tests_dir)
            env["REWARD_FILE"] = str(reward_file)
            r = _run(["bash", str(test_sh)], cwd=wc, env=env)
            reward = reward_file.read_text().strip() if reward_file.exists() else None
            result[f"{mode}_reward"] = reward
            result[f"{mode}_script_tail"] = (r.stdout + r.stderr).strip().splitlines()[-2:]
        if task_dir.name == "click-nushell-completion":
            result["nushell_gate"] = _nushell_syntax_gate(td / "oracle", td)
    result["ok"] = (
        result.get("oracle_reward") == "1"
        and result.get("nop_reward") == "0"
        and result.get("nushell_gate", {}).get("passed", True)
    )
    return result


def harbor_lint(task_dirs: list[Path]) -> dict:
    """Run `harbor lint` on task dirs. Returns findings and exit code."""
    env = dict(os.environ)
    env["PYTHONPATH"] = SITE_PACKAGES
    harbor_bin = shutil.which("harbor") or str(Path.home() / ".local/bin/harbor")
    try:
        r = subprocess.run(
            [harbor_bin, "lint", *[str(d) for d in task_dirs]],
            capture_output=True,
            text=True,
            env=env,
            timeout=SUBPROCESS_TIMEOUT,
        )
    except FileNotFoundError:
        return {"exit_code": 127, "output": "harbor not found"}
    except subprocess.TimeoutExpired:
        return {"exit_code": 124, "output": "harbor lint timed out after 900s"}
    return {"exit_code": r.returncode, "output": (r.stdout + r.stderr).strip()}
