"""Load and validate task specs from specs/<task-name>/."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import BASE_COMMIT

_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


@dataclass
class Spec:
    name: str
    title: str
    difficulty: str
    files_touched: list[str]
    regression_subset: list[str]
    feature_test: str
    base_commit: str
    base_repo: str
    base_tag: str
    instruction: str
    oracle_patch: str
    test_files: dict[str, str] = field(default_factory=dict)
    spec_dir: Path | None = None


def load_spec(spec_dir: Path) -> Spec:
    meta_path = spec_dir / "meta.yaml"
    if not meta_path.is_file():
        raise ValueError(f"{spec_dir}: missing meta.yaml")
    meta = yaml.safe_load(meta_path.read_text())
    base_commit = meta.get("base_commit", "") or BASE_COMMIT
    if base_commit != BASE_COMMIT:
        raise ValueError(
            f"{spec_dir}: meta.yaml base_commit {base_commit!r} != pinned "
            f"base_commit {BASE_COMMIT!r}"
        )
    name = meta.get("name", spec_dir.name)
    if not _NAME_RE.match(name):
        raise ValueError(f"{spec_dir}: invalid task name {name!r}")
    if name != spec_dir.name:
        raise ValueError(f"{spec_dir}: meta.yaml name {name!r} != directory name")

    instruction_path = spec_dir / "instruction.md"
    patch_path = spec_dir / "oracle.patch"
    for p in (instruction_path, patch_path):
        if not p.is_file():
            raise ValueError(f"{spec_dir}: missing {p.name}")
    tests_dir = spec_dir / "tests"
    if not tests_dir.is_dir():
        raise ValueError(f"{spec_dir}: missing tests/")
    test_files = {}
    for tf in sorted(tests_dir.glob("test_*.py")):
        test_files[tf.name] = tf.read_text()
    if not test_files:
        raise ValueError(f"{spec_dir}: no test_*.py files in tests/")

    feature_test = meta.get("feature_test")
    if feature_test not in test_files:
        raise ValueError(
            f"{spec_dir}: meta.yaml feature_test {feature_test!r} not in tests/"
        )
    regression = meta.get("regression_subset") or []
    if not regression:
        raise ValueError(f"{spec_dir}: meta.yaml regression_subset is empty")

    return Spec(
        name=name,
        title=meta.get("title", name),
        difficulty=meta.get("difficulty", "medium"),
        files_touched=list(meta.get("files_touched") or []),
        regression_subset=list(regression),
        feature_test=feature_test,
        base_commit=meta.get("base_commit", ""),
        base_repo=meta.get("base_repo", ""),
        base_tag=str(meta.get("base_tag", "")),
        instruction=instruction_path.read_text(),
        oracle_patch=patch_path.read_text(),
        test_files=test_files,
        spec_dir=spec_dir,
    )


def load_all_specs(specs_dir: Path) -> list[Spec]:
    specs = []
    seen = set()
    for d in sorted(p for p in specs_dir.iterdir() if p.is_dir()):
        spec = load_spec(d)
        if spec.name in seen:
            raise ValueError(f"duplicate task name {spec.name!r}")
        seen.add(spec.name)
        specs.append(spec)
    if not specs:
        raise ValueError(f"{specs_dir}: no specs found")
    return specs
