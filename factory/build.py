"""CLI: python -m factory.build [--specs specs/ --out tasks/] [--check] [--base DIR]

Stages: load specs -> verify each spec (pristine-FAIL / oracle-PASS /
regression-PASS) -> render task dirs -> harbor lint -> validate rendered
tasks with their own test.sh (oracle reward 1, nop reward 0).

--check re-verifies the specs, re-renders to a temp dir and diffs every
rendered file against the shipped tasks/ (any mismatch, missing, or extra
file fails), then lints and validates the shipped tasks. It never writes
to tasks/.
"""

from __future__ import annotations

import argparse
import filecmp
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from . import BASE_COMMIT
from .render import render_task
from .spec import load_all_specs
from .verify import harbor_lint, validate_rendered_task, verify_spec

DIRTY_NAMES = ("__pycache__", ".pytest_cache")


def _check_base(base_dir: Path) -> None:
    r = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=base_dir, capture_output=True, text=True,
        timeout=60,
    )
    head = r.stdout.strip()
    if head != BASE_COMMIT:
        raise SystemExit(
            f"base checkout HEAD {head} != pinned base_commit {BASE_COMMIT}; aborting"
        )
    r = subprocess.run(
        ["git", "status", "--porcelain"], cwd=base_dir, capture_output=True, text=True,
        timeout=60,
    )
    if r.stdout.strip():
        raise SystemExit(
            f"base checkout {base_dir} is dirty (git status --porcelain non-empty);"
            " commit or stash changes before building"
        )


def _check_clean(task_dirs: list[Path]) -> list[str]:
    """Fail the build if test-run artefacts leaked into shipped task dirs."""
    bad = []
    for d in task_dirs:
        for p in d.rglob("*"):
            if p.name in DIRTY_NAMES:
                bad.append(str(p))
    return sorted(bad)


def _diff_rendered(rendered_dir: Path, shipped_dir: Path) -> list[str]:
    """File-by-file diff of a fresh render vs the shipped tree."""
    diffs = []
    fresh = sorted(p for p in rendered_dir.rglob("*") if p.is_file())
    shipped = sorted(p for p in shipped_dir.rglob("*") if p.is_file())
    fresh_rel = {p.relative_to(rendered_dir) for p in fresh}
    shipped_rel = {p.relative_to(shipped_dir) for p in shipped}
    for rel in sorted(fresh_rel - shipped_rel):
        diffs.append(f"missing in shipped tasks/: {rel}")
    for rel in sorted(shipped_rel - fresh_rel):
        diffs.append(f"extra in shipped tasks/ (not produced by the pipeline): {rel}")
    for rel in sorted(fresh_rel & shipped_rel):
        if not filecmp.cmp(rendered_dir / rel, shipped_dir / rel, shallow=False):
            diffs.append(f"differs from fresh render: {rel}")
    return diffs


def _verify_specs(specs, base_dir: Path) -> bool:
    all_ok = True
    for spec in specs:
        res = verify_spec(spec, base_dir)
        status = "OK " if res["ok"] else "FAIL"
        print(
            f"[{status}] spec {spec.name}: pristine_fails={res.get('pristine_fails')} "
            f"oracle_passes={res.get('oracle_passes')} "
            f"regression_passes={res.get('regression_passes')} "
            f"touches_declared_only={res.get('touches_declared_only')}"
        )
        if not res["ok"]:
            all_ok = False
            print(json.dumps(res, indent=2, default=str))
    return all_ok


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="factory.build")
    ap.add_argument("--specs", default="specs")
    ap.add_argument("--out", default="tasks")
    ap.add_argument("--base", default=None,
                    help="click checkout to verify against "
                    "(default: ../click next to the repo root, or ./click)")
    ap.add_argument("--check", action="store_true",
                    help="verify specs, diff shipped tasks against a fresh "
                    "render, then lint + validate; requires --base")
    args = ap.parse_args(argv)

    root = Path.cwd()
    specs_dir = Path(args.specs)
    out_dir = Path(args.out)
    base_dir = Path(args.base) if args.base else None
    if base_dir is None:
        for cand in (root.parent / "click", root / "click"):
            if (cand / "src" / "click").is_dir():
                base_dir = cand
                break
    if base_dir is None or not (base_dir / "src" / "click").is_dir():
        raise SystemExit("cannot find click base checkout; pass --base DIR")
    _check_base(base_dir)

    specs = load_all_specs(specs_dir)
    print(f"loaded {len(specs)} specs: {', '.join(s.name for s in specs)}")

    if args.check:
        # Re-verify specs, then diff shipped tasks/ against a fresh render.
        if not _verify_specs(specs, base_dir):
            print("spec verification FAILED")
            return 1
        if not out_dir.is_dir():
            raise SystemExit(
                f"{out_dir}: no rendered tasks to check (directory missing)"
            )
        rendered = sorted(p for p in out_dir.iterdir() if p.is_dir())
        if not rendered:
            raise SystemExit(f"{out_dir}: no rendered tasks to check")
        bad = _check_clean(rendered)
        if bad:
            print("cleanliness check FAILED — test artefacts in shipped tasks/:")
            print("\n".join(bad))
            return 1
        with tempfile.TemporaryDirectory(prefix="factory-check-") as td:
            fresh_dir = Path(td) / "tasks"
            fresh_dir.mkdir()
            for spec in specs:
                render_task(spec, fresh_dir)
            diffs = _diff_rendered(fresh_dir, out_dir)
        if diffs:
            print("shipped tasks/ differ from a fresh render:")
            print("\n".join(diffs))
            return 1
        print("shipped tasks/ are byte-identical to a fresh render")
        return _lint_and_validate(rendered, base_dir)

    # Stage 1: per-spec verification (pristine FAIL / oracle PASS / regression PASS)
    if not _verify_specs(specs, base_dir):
        print("spec verification FAILED — aborting before render")
        return 1

    # Stage 2: render
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    rendered = []
    for spec in specs:
        rendered.append(render_task(spec, out_dir))
    print(f"rendered {len(rendered)} tasks to {out_dir}/")

    bad = _check_clean(rendered)
    if bad:
        print("cleanliness check FAILED — test artefacts in rendered tasks/:")
        print("\n".join(bad))
        return 1

    return _lint_and_validate(rendered, base_dir)


def _lint_and_validate(rendered: list[Path], base_dir: Path) -> int:
    # Stage 3: harbor lint
    lint = harbor_lint(rendered)
    print(f"harbor lint exit={lint['exit_code']}")
    print(lint["output"])
    if lint["exit_code"] != 0:
        print("harbor lint FAILED")
        return 1

    # Stage 4: validate rendered tasks with their own test.sh
    all_ok = True
    for task_dir in rendered:
        res = validate_rendered_task(task_dir, base_dir)
        status = "OK " if res["ok"] else "FAIL"
        gate = res.get("nushell_gate")
        gate_txt = ""
        if gate is not None:
            gate_txt = (
                f" nushell_gate={'PASS' if gate.get('passed') else 'FAIL'}"
                f"(exit={gate.get('exit_code')})"
                if gate.get("checked")
                else f" nushell_gate=SKIPPED({gate.get('reason')})"
            )
        print(
            f"[{status}] rendered {task_dir.name}: "
            f"oracle_reward={res.get('oracle_reward')} "
            f"nop_reward={res.get('nop_reward')}{gate_txt}"
        )
        if not res["ok"]:
            all_ok = False
            print(json.dumps(res, indent=2, default=str))
    if not all_ok:
        print("rendered-task validation FAILED")
        return 1

    print("ALL GREEN: specs verified, lint clean, oracle=1 nop=0 on every task")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
