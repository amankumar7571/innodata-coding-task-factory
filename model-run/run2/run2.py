#!/usr/bin/env python3
"""Innodata Track 1 — model evaluation run 2 (full-file emission).

One attempt per task, no re-prompting, no hand-fixes. For each task:
- prompt = run-1 prompt with the diff output-format section replaced by a
  full-file-emission section (complete new contents of each touched file).
- call gemini-3-flash-preview via generate.py (one retry only on call failure).
- parse per-file blocks; a file that is missing, truncated, or unparseable
  fails the task. Files are overwritten into a pristine click copy.
- run the task's own tests/test.sh verbatim (host-side env overrides);
  reward 1 = PASS, 0 = FAIL.
"""
import ast
import json
import os
import re
import shutil
import subprocess
import sys

BASE = os.path.expanduser("~/workspace/innodata")
CLICK = f"{BASE}/click"
TASKS = f"{BASE}/innodata-submission/tasks"
RUN1P = f"{BASE}/model-run/prompts"
RUN2 = f"{BASE}/model-run/run2"
GEN = os.path.expanduser("~/workspace/custom-connectors/custom.gemini/bin/generate.py")

TASKS_ORDER = [
    "click-command-aliases",
    "click-option-relationships",
    "click-option-groups",
    "click-group-remove-rename",
    "click-email-type",
    "click-duration-type",
    "click-json-type",
    "click-delimited-list-type",
    "click-choice-suggestions",
    "click-nushell-completion",
]

# Files each task touches, from its oracle patch file list.
FILES = {
    "click-choice-suggestions": ["src/click/types.py"],
    "click-command-aliases": ["src/click/core.py"],
    "click-delimited-list-type": ["src/click/__init__.py", "src/click/types.py"],
    "click-duration-type": ["src/click/__init__.py", "src/click/types.py"],
    "click-email-type": ["src/click/__init__.py", "src/click/types.py"],
    "click-group-remove-rename": ["src/click/core.py"],
    "click-json-type": ["src/click/__init__.py", "src/click/types.py"],
    "click-nushell-completion": ["src/click/shell_completion.py"],
    "click-option-groups": ["src/click/core.py"],
    "click-option-relationships": ["src/click/core.py"],
}


def build_prompt(task):
    with open(f"{RUN1P}/{task}.txt") as f:
        p1 = f.read()
    idx = p1.find("# Output format")
    head = p1[:idx].rstrip() + "\n"
    listing = "\n".join(f"- {f}" for f in FILES[task])
    fmt = f"""
# Output format

Do NOT output a diff. Output the COMPLETE NEW CONTENTS of every file the feature touches, so each file can be written out verbatim. The files to emit, in this order, are:
{listing}

Format, exactly — one block per file:
=== FILE: <path> ===
```python
<complete contents of that file, from the first line to the last, including all unchanged code>
```
=== END FILE: <path> ===

No explanation, no prose outside the blocks, no tests, no diff. Every file must be complete and syntactically valid Python — do not truncate, abbreviate with ellipses, or omit unchanged sections.
"""
    return head + fmt


def call_gemini(prompt, raw_path, err_path):
    """One call; a single retry only if the helper itself fails."""
    for attempt in (1, 2):
        p = subprocess.run(
            ["python3", GEN, "gemini-3-flash-preview"],
            input=prompt,
            capture_output=True,
            text=True,
            timeout=1200,
        )
        with open(raw_path, "w") as f:
            f.write(p.stdout)
        with open(err_path, "w") as f:
            f.write(p.stderr)
        if p.returncode == 0 and p.stdout.strip():
            return True, attempt
        print(f"  call attempt {attempt} failed (rc={p.returncode})", flush=True)
    return False, 2


def parse_files(reply, wanted):
    """Return (dict path->content, problems list)."""
    found = {}
    problems = []
    # Find === FILE: path === ... ```python ... ``` ... === END FILE: path ===
    pat = re.compile(
        r"=== FILE:\s*(.+?)\s*===\s*```(?:python)?\s*\n(.*?)```\s*=== END FILE:\s*\1\s*===",
        re.DOTALL,
    )
    for m in pat.finditer(reply):
        found[m.group(1).strip()] = m.group(2)
    # Detect FILE markers without a matching END marker (truncation).
    opens = re.findall(r"=== FILE:\s*(.+?)\s*===", reply)
    closes = re.findall(r"=== END FILE:\s*(.+?)\s*===", reply)
    for o in opens:
        if o.strip() not in [c.strip() for c in closes]:
            problems.append(f"file block '{o.strip()}' has no END marker (truncated?)")
    for w in wanted:
        if w not in found:
            problems.append(f"missing file block: {w}")
    extra = sorted(set(found) - set(wanted))
    if extra:
        problems.append(f"unexpected extra file blocks (ignored): {extra}")
    return found, problems


def run_task(task):
    res = {"task": task, "files": FILES[task]}
    prompt = build_prompt(task)
    ppath = f"{RUN2}/prompts/{task}.txt"
    with open(ppath, "w") as f:
        f.write(prompt)
    res["prompt_bytes"] = len(prompt)
    print(f"== {task} (prompt {len(prompt)} bytes)", flush=True)

    ok, attempts = call_gemini(prompt, f"{RUN2}/raw/{task}.txt", f"{RUN2}/raw/{task}.err")
    res["call_attempts"] = attempts
    with open(f"{RUN2}/raw/{task}.txt") as f:
        reply = f.read()
    res["reply_bytes"] = len(reply)
    if not ok:
        res["verdict"] = "FAIL"
        res["reason"] = "Gemini call failed (helper error, 2 attempts)"
        print(f"  FAIL: {res['reason']}", flush=True)
        return res

    found, problems = parse_files(reply, FILES[task])
    res["files_found"] = sorted(found)
    # Validate each emitted file: parses + not abbreviated (features only add code).
    work = f"{RUN2}/work/{task}"
    if os.path.exists(work):
        shutil.rmtree(work)
    shutil.copytree(CLICK, work, symlinks=True,
                    ignore=shutil.ignore_patterns(".git"))
    for path, content in found.items():
        if path not in FILES[task]:
            continue
        try:
            ast.parse(content)
        except SyntaxError as e:
            problems.append(f"{path}: unparseable Python ({e})")
            continue
        orig_lines = sum(1 for _ in open(f"{CLICK}/{path}"))
        new_lines = content.count("\n") + (0 if content.endswith("\n") else 1)
        res.setdefault("line_counts", {})[path] = [orig_lines, new_lines]
        if new_lines < 0.95 * orig_lines:
            problems.append(
                f"{path}: only {new_lines} lines vs pristine {orig_lines} "
                "(incomplete emission — unchanged sections omitted)"
            )
    if problems:
        res["verdict"] = "FAIL"
        res["reason"] = "emission problems: " + "; ".join(problems)
        print(f"  FAIL: {res['reason']}", flush=True)
        return res

    for path, content in found.items():
        if path in FILES[task]:
            with open(f"{work}/{path}", "w") as f:
                f.write(content if content.endswith("\n") else content + "\n")

    # Run the task's own test.sh verbatim (host-side env overrides).
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{work}/src:{os.path.expanduser('~/.local/lib/python3.12/site-packages')}"
    env["APP_DIR"] = work
    env["TESTS_DIR"] = f"{TASKS}/{task}/tests"
    env["REWARD_FILE"] = f"{work}/reward.txt"
    testlog = f"{RUN2}/work/{task}-test.log"
    with open(testlog, "w") as lf:
        p = subprocess.run(
            ["bash", f"{TASKS}/{task}/tests/test.sh"],
            env=env, stdout=lf, stderr=subprocess.STDOUT, timeout=900,
        )
    try:
        reward = open(f"{work}/reward.txt").read().strip()
    except FileNotFoundError:
        reward = "MISSING"
    res["reward"] = reward
    # Last lines of the test log for the record.
    tail = subprocess.run(["tail", "-5", testlog], capture_output=True, text=True).stdout
    res["test_tail"] = tail.strip()
    if reward == "1":
        res["verdict"] = "PASS"
        res["reason"] = "feature tests + regression subset passed"
    else:
        res["verdict"] = "FAIL"
        res["reason"] = f"tests failed (reward={reward})"
    print(f"  {res['verdict']}: {res['reason']}", flush=True)
    return res


def main():
    results = []
    for task in TASKS_ORDER:
        try:
            results.append(run_task(task))
        except Exception as e:
            print(f"  ERROR on {task}: {e}", flush=True)
            results.append({"task": task, "verdict": "FAIL", "reason": f"harness error: {e}"})
    n_pass = sum(1 for r in results if r.get("verdict") == "PASS")
    summary = {"score": f"{n_pass}/10", "results": results}
    with open(f"{RUN2}/run2-summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nRUN 2 SCORE: {n_pass}/10", flush=True)
    for r in results:
        print(f"  {r['task']}: {r.get('verdict')} — {r.get('reason', '')}", flush=True)


if __name__ == "__main__":
    main()
