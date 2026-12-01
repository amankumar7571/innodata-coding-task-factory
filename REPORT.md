# Comparison report — oracle vs agent baseline

Assembled from pipeline output + model-run logs, 1 Dec 2026. Base repo:
`pallets/click` 8.5.1 (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
Harbor 0.25.0. `harbor lint` exit 0 on all 12 tasks.

## Method

Each task is graded by its own `tests/test.sh`, which runs the feature tests
plus a regression subset of the base repo's own tests and writes `1` to
`/logs/verifier/reward.txt` only if both pass, else `0`. Two runs per task:

- **Oracle** — the gold patch (`solution/solution.patch`) applied to the
  pristine base. Expected reward: **1** on every task.
- **Agent baseline (`nop`)** — the pristine base with no patch (the agent
  that does nothing). Expected reward: **0** on every task.

Because Docker could not run on the build VM (sandbox blocks network
namespace configuration), these runs were executed by the pipeline's
host-pytest harness: the same pristine-vs-oracle checks Harbor performs,
executed directly on copies of the click tree, running each task's own
`test.sh` verbatim. The task packages are standard Harbor 0.25.0 packages;
on a Docker-capable machine the equivalent commands are
`harbor run -p tasks/ -a oracle -n 1` and `harbor run -p tasks/ -a nop -n 1`.

## Results (12/12)

| Task | Feature tests | Regression subset (oracle) | Oracle reward | Nop reward |
| --- | --- | --- | --- | --- |
| click-command-aliases | 7 | 213 passed | 1 | 0 |
| click-option-relationships | 9 | 706 passed | 1 | 0 |
| click-option-groups | 5 | 713 passed | 1 | 0 |
| click-group-remove-rename | 5 | 213 passed | 1 | 0 |
| click-email-type | 4 | 68 passed | 1 | 0 |
| click-duration-type | 5 | 68 passed | 1 | 0 |
| click-json-type | 5 | 68 passed | 1 | 0 |
| click-delimited-list-type | 9 | 68 passed | 1 | 0 |
| click-choice-suggestions | 7 | 68 passed (+788 extra assurance, see below) | 1 | 0 |
| click-nushell-completion | 9 cases | 58 passed | 1 | 0 |
| click-option-abbreviation | 6 | 683 passed | 1 | 0 |
| click-regex-type | 6 | 68 passed | 1 | 0 |

- **Oracle pass rate: 12/12 (100%). Agent-baseline pass rate: 0/12 (0%).**
  Oracle/nop separation holds on all 12 tasks (necessary, not sufficient, for
  discrimination); between-model discrimination is untested — no model has
  passed any task.
- Feature suites fail on the pristine base for every task (two suites contain
  one negative test each that passes on pristine by construction — see README;
  the suites as a whole still fail; the nushell suite fails at collection with
  `ImportError: cannot import name 'NushellComplete'`, so zero of its tests run
  on pristine).
- Base repo's own suite at the base commit: 2434 passed, 24 skipped,
  1 xfailed, 0 failed — see `evidence/base-suite-8.5.1.log` for the full
  pytest output. (The 31000 deselected lines in that output are click's own
  `stress`-marker tests, deselected by click's own `addopts`.)
- The +788 for `click-choice-suggestions`: the 788 are the tests in the three
  adjacent files `tests/test_basic.py`, `tests/test_options.py`, and
  `tests/test_normalization.py`, run as extra assurance that the shared error
  path did not change — they are OUTSIDE the graded regression subset, which
  is `tests/test_types/` alone (68 tests). The 788 were not re-run as part of
  the graded reward; the graded table reproduces only the 68.
- The two tasks added in the fix round (`click-option-abbreviation`,
  `click-regex-type`) were not part of either Gemini run below; the model
  tables cover the original 10 tasks.

## Model evaluation — Gemini (gemini-3-flash-preview)

Run 1 Dec 2026, host-side (no Docker). Model: `gemini-3-flash-preview`, one
attempt per task, no retries, no second prompts. Each prompt was the task's
full `instruction.md` plus excerpts of only the click source files that task
touches (prompts in `model-run/prompts/`, raw replies in `model-run/raw/`).
Each reply's single unified diff was tried with `git apply` first; a
`patch -p1 --dry-run` was then used only to diagnose the failure (no fuzz,
no offset) — no diff was ever applied with `patch`, and no diff was
hand-fixed. A task scores 1 only if its diff applies and both its feature
tests and its regression subset pass.

### Results (0/10 — no test ever ran)

| Task | Failure stage | Oracle reward | Nop reward | Gemini reward |
| --- | --- | --- | --- | --- |
| click-command-aliases | apply (corrupt patch) | 1 | 0 | 0 |
| click-option-relationships | apply (corrupt patch) | 1 | 0 | 0 |
| click-option-groups | apply (corrupt patch) | 1 | 0 | 0 |
| click-group-remove-rename | apply (context mismatch) | 1 | 0 | 0 |
| click-email-type | apply (corrupt patch) | 1 | 0 | 0 |
| click-duration-type | apply (context mismatch) | 1 | 0 | 0 |
| click-json-type | apply (corrupt patch) | 1 | 0 | 0 |
| click-delimited-list-type | apply (corrupt patch) | 1 | 0 | 0 |
| click-choice-suggestions | apply (corrupt patch) | 1 | 0 | 0 |
| click-nushell-completion | apply (context mismatch) | 1 | 0 | 0 |

- **Gemini pass rate: 0/10 (0%). Oracle: 10/10. Agent baseline (nop): 0/10.**
- Every Gemini task failed at the diff-apply stage, so no feature test or
  regression subset ever ran on a model patch. 7 of 10 diffs have malformed
  hunk headers (`@@` line counts that do not match the hunk bodies — `git
  apply` reports "corrupt patch"); the other 3 (remove-rename, duration,
  nushell) have context lines that do not match the pristine source and apply
  only with fuzz 2 and/or line offsets. Per-task apply errors are in
  `model-run-log.md`.
- One call note: the `click-command-aliases` Gemini call failed once (helper
  exit 1) and succeeded on the single permitted call retry; all other calls
  succeeded first try. No task was re-prompted.

### Method and honest limits

- This is a host-side proxy for the Harbor run, not the Harbor run itself:
  the same pristine-vs-patched checks Harbor performs, executed directly on
  copies of the click tree with each task's own `tests/test.sh` verbatim
  (feature tests + regression subset, reward 1 only if both pass). The
  judges' containerized Harbor run on their infra (`harbor run -p tasks/ -a
  gemini-cli -n 1`) remains the authoritative check.
- What this run shows: with a one-shot "emit a unified diff" prompt,
  gemini-3-flash-preview could not produce an applicable patch for any of the
  10 tasks. What it does **not** show: whether the model's underlying feature
  code was correct — that was never reached, because no patch applied — nor
  how the model would do with an agentic loop (read/edit/test/repair), a
  second attempt, a different prompt, or a different model. A single model,
  a single attempt each, and diff-emission as the only output channel are all
  limits of this run, not of the tasks: the oracle proves all 12 are solvable.
- Harness sanity: the oracle patch applies cleanly with `git apply` and its
  feature tests pass (spot-checked on `click-json-type`: 5 passed), and the
  same feature tests fail on the pristine base (5 failed), so the harness
  accepts well-formed diffs and the feature-test signal is intact.

## Model evaluation — Gemini, run 2 (full-file emission)

Run 2, 1 Dec 2026, host-side (no Docker). Same model
(`gemini-3-flash-preview`), same one-attempt-per-task rule (one retry only
on a failed API call). Method change vs run 1: instead of a unified diff,
the model was asked for the COMPLETE NEW CONTENTS of every file the
feature touches, delimited per file. Each emitted file was overwritten
into a pristine copy of click 8.5.1; a file that was missing, truncated,
unparseable, or under 95% of the pristine file's line count fails the task
with no hand-fixing. Prompts in `model-run/run2/prompts/`, raw replies in
`model-run/run2/raw/`, full detail in `model-run-log.md`.

### The run-2 confound (prompt-design failure, not a model result)

Run 2 was impossible by construction, and the report says so plainly. The
run-2 prompts are the run-1 prompts with only the output-format section
replaced — and the run-1 prompts contain excerpts of only the click source
files each task touches. The remove-rename prompt, for example, shows only
`core.py` excerpts (lines 1671–1760, 1785–1813, 1959–2006), yet demands "the
COMPLETE NEW CONTENTS… written out verbatim" and forbids omitting "unchanged
sections" — the model was asked to reproduce ~3,600 lines it was never shown. The same excerpt-only
pattern holds for every task. Run 2 therefore measures nothing about the
model's coding ability: no prompt in the run could have produced a passing
file. The 0/10 below is a prompt-design failure. What would measure coding
ability is an agentic loop (read/edit/test/repair with small, targeted
edits) or prompts that give the model the full files — both outside this
one-shot, one-attempt method. The oracle (12/12) still proves all 12 tasks
are solvable.

### Results (0/10 — no test ever ran)

| Task | Failure stage | Oracle reward | Nop reward | Gemini reward |
| --- | --- | --- | --- | --- |
| click-command-aliases | API call (timeout) | 1 | 0 | 0 |
| click-option-relationships | API call (timeout) | 1 | 0 | 0 |
| click-option-groups | API call (timeout) | 1 | 0 | 0 |
| click-group-remove-rename | emission check (abbreviated file) | 1 | 0 | 0 |
| click-email-type | API call (timeout) | 1 | 0 | 0 |
| click-duration-type | API call (recitation filter) | 1 | 0 | 0 |
| click-json-type | API call (HTTP 429) | 1 | 0 | 0 |
| click-delimited-list-type | API call (HTTP 429) | 1 | 0 | 0 |
| click-choice-suggestions | emission check (abbreviated file) | 1 | 0 | 0 |
| click-nushell-completion | emission check (abbreviated file) | 1 | 0 | 0 |

- **Gemini pass rate: 0/10 (0%). Oracle: 10/10. Agent baseline (nop): 0/10.**
- No feature test or regression subset ran on any model output. 7 tasks
  failed at the API-call stage and 3 failed the emission checks:
  - **Call failures (7):** 4 timeouts (aliases, relationships, groups,
    email) — the helper uses non-streaming `generateContent` with a 120 s
    read timeout, and generating a complete 3825-line core.py or
    1437-line types.py takes longer than that; 2 rate limits (json,
    delimited-list, HTTP 429 on both attempts, possibly quota exhaustion
    after the earlier long generations); 1 recitation filter
    (duration — the model refused to reproduce the file verbatim,
    `finishReason: "RECITATION"`).
  - **Abbreviated files (3):** remove-rename (core.py 1424/3825 lines),
    choice-suggestions (types.py 969/1437), nushell
    (shell_completion.py 657/796). All three parsed as valid Python and
    all three DO contain the feature — but each silently omits large
    unchanged sections, so none was written out or tested. The three
    abbreviated files were never qualitatively assessed beyond confirming
    the feature is present and the file is truncated.

### Method and honest limits

- The 95% line-count check: the threshold is justified, but its original
  premise ("features only add code") is not literally true — four oracle
  patches remove lines (choice-suggestions removes 2, aliases removes 1,
  option-groups removes 2, abbreviation removes 1; the other eight remove
  none). The corrected premise is that a faithful full-file reproduction
  removes at most 2 lines per file, so it would still be ≥99% of the
  pristine line count; the 95% bar is conservative against that, not
  premised on zero removals.
- Two first-attempt modes are unknown and undisclosed in the original log:
  for duration, only the final attempt's reply/stderr were preserved, so the
  first attempt's failure mode is not on record; for choice-suggestions, the
  first attempt failed with its mode not preserved (the second succeeded).
  Both tasks failed on both attempts; the unknown mode changes nothing about
  the outcome, but the gap is recorded here.
- Timeout causation is inference, not measurement: the 120 s read timeout
  is the observed failure, and "generating a complete file takes longer than
  120 s" is the plausible cause, not a measured generation time.
- Run 2 fixed run 1's problem (diff emission) by removing diffs from the
  channel, but full-file emission is a worse channel for this setup: the
  files are too long for one non-streaming call and the model condenses
  instead of reproducing them. Like run 1, this run does **not** measure
  coding ability — no model output ever reached the tests. What would
  measure it is an agentic loop (read/edit/test/repair with small,
  targeted edits) or a streaming client without the 120 s cap; both are
  outside this one-shot, one-attempt method. The oracle (12/12) still
  proves all 12 tasks are solvable.
- Harness sanity: re-checked before run 2 — the oracle patch for
  `click-email-type` applies cleanly and its test.sh writes reward 1, so
  the harness accepts well-formed changes.
