# Model evaluation log — Gemini (gemini-3-flash-preview)

Date: 1 Dec 2026. Model: `gemini-3-flash-preview`, one attempt per task, no
retries, no second prompts. Prompts in
`~/workspace/innodata/model-run/prompts/<task>.txt`, raw replies in
`~/workspace/innodata/model-run/raw/<task>.txt`. Diffs extracted from the
replies and applied as-is to pristine copies of click 8.5.1
(`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) with `git apply` first;
`patch -p1 --dry-run` was used only to diagnose failures — no diff was
ever applied with `patch`, none hand-fixed. Host-side run only, no Docker.

## Result: 0/10

Every task failed at the apply stage, so no feature test or regression subset
ran on any model patch. The failure is in diff emission, not in the feature
logic (which was never reached): 7 of 10 diffs have malformed hunk headers
(`@@` line counts that do not match the hunk bodies — `git apply` reports
"corrupt patch", `patch` reports "malformed patch"), and the other 3 have
context lines that do not match the pristine source (they apply only with
fuzz 2 and/or line offsets).

## Per task

| Task | Diff lines | git apply | patch -p1 dry-run | Feature tests | Regression | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| click-command-aliases | 76 | corrupt patch at line 60 | malformed patch at line 59; hunks need offset -2 | not run | not run | FAIL (0) |
| click-option-relationships | 80 | corrupt patch at line 20 | malformed patch at line 20 (`@@ -1383,6 +1394,40 @@`) | not run | not run | FAIL (0) |
| click-option-groups | 59 | corrupt patch at line 37 | malformed patch at line 34 | not run | not run | FAIL (0) |
| click-group-remove-rename | 42 | patch failed: src/click/core.py:1812, patch does not apply | hunk needs fuzz 2, offset 1 | not run | not run | FAIL (0) |
| click-email-type | 60 | corrupt patch at line 11 | malformed patch at line 11 | not run | not run | FAIL (0) |
| click-duration-type | 88 | patch failed: src/click/types.py:591, patch does not apply | hunks need fuzz 1–2, offsets -7/-1/-2 | not run | not run | FAIL (0) |
| click-json-type | 55 | corrupt patch at line 44 | malformed patch at line 43 | not run | not run | FAIL (0) |
| click-delimited-list-type | 96 | corrupt patch at line 12 | malformed patch at line 12 | not run | not run | FAIL (0) |
| click-choice-suggestions | 34 | corrupt patch at line 34 | malformed patch at line 21 | not run | not run | FAIL (0) |
| click-nushell-completion | 70 | patch failed: src/click/shell_completion.py:275, patch does not apply | hunks need fuzz 2, offsets -2 | not run | not run | FAIL (0) |

## Call notes

- `click-command-aliases`: the first Gemini call failed (helper exit 1, empty
  stderr); the single permitted retry succeeded (2641-byte reply). This was a
  call failure, not a model failure, so the retry is within the rules.
- All other 9 calls succeeded on the first attempt. Reply sizes 1246–3741
  bytes; every reply contained exactly one ```diff fenced block.
- No task was re-prompted and no diff was edited.

## Harness sanity checks (same session)

- Oracle patch for `click-json-type` applies cleanly with `git apply` to a
  pristine copy and its feature tests pass (5 passed) — the harness applies
  well-formed diffs correctly.
- Pristine-baseline spot check: the same feature tests fail on the pristine
  copy (5 failed) — the feature-test signal is intact.
- No CRLF/line-ending issues in the model replies; the malformed hunks are in
  the model output itself (verified by counting hunk-body lines against the
  `@@` headers, e.g. email-type's first hunk claims 6 old lines, body has 5).

---

# Run 2 — full-file emission (1 Dec 2026)

Date: 1 Dec 2026. Model: `gemini-3-flash-preview`, one attempt per task, no
retries beyond a single failed API call (same rule as run 1). Prompts in
`~/workspace/innodata/model-run/run2/prompts/<task>.txt` (run-1 prompts with
the diff output-format section replaced by a full-file-emission section),
raw replies in `~/workspace/innodata/model-run/run2/raw/<task>.txt`,
runner `~/workspace/innodata/model-run/run2/run2.py`, per-task summary
`~/workspace/innodata/model-run/run2/run2-summary.json`.

Method change vs run 1: the model was asked for the COMPLETE NEW CONTENTS
of every file the feature touches (from the oracle patch file list),
delimited per file (`=== FILE: <path> ===` + ```python fence +
`=== END FILE: <path> ===`), instead of a unified diff. Each emitted file
was overwritten into a pristine copy of click 8.5.1. A file that was
missing, truncated (no END marker), unparseable, or under 95% of the
pristine file's line count (features only add code, so a shorter file means
unchanged sections were omitted) fails the task — no hand-fixing. Files
that passed those checks were tested with the task's own `tests/test.sh`
verbatim (feature tests + regression subset, reward 1 = PASS).

## Result: 0/10

No feature test or regression subset ran on any model output: 7 tasks
failed at the API-call stage and the other 3 failed the emission checks.

## Per task

| Task | Call | Reply | Emission check | Feature tests | Regression | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| click-command-aliases | 2 attempts, both TimeoutError | none | — | not run | not run | FAIL (0) |
| click-option-relationships | 2 attempts, both TimeoutError | none | — | not run | not run | FAIL (0) |
| click-option-groups | 2 attempts, both TimeoutError | none | — | not run | not run | FAIL (0) |
| click-group-remove-rename | 1 attempt, ok | 49,805 bytes | core.py 1424/3825 lines — abbreviated | not run | not run | FAIL (0) |
| click-email-type | 2 attempts, both TimeoutError | none | — | not run | not run | FAIL (0) |
| click-duration-type | 2 attempts, helper exit 1 | 4,423 bytes (RECITATION filter payload, no text) | — | not run | not run | FAIL (0) |
| click-json-type | 2 attempts, both HTTP 429 | none | — | not run | not run | FAIL (0) |
| click-delimited-list-type | 2 attempts, both HTTP 429 | none | — | not run | not run | FAIL (0) |
| click-choice-suggestions | 2 attempts (1st failed, mode not preserved; 2nd ok) | 30,036 bytes | types.py 969/1437 lines — abbreviated | not run | not run | FAIL (0) |
| click-nushell-completion | 1 attempt, ok | 20,756 bytes | shell_completion.py 657/796 lines — abbreviated | not run | not run | FAIL (0) |

## Why the calls failed

- **Timeout (4 tasks: aliases, relationships, groups, email).** The
  generate.py helper uses non-streaming `generateContent` with a 120 s
  socket read timeout; the response only arrives after the model finishes
  generating the whole output. A complete core.py (3825 lines) or
  types.py (1437 lines) takes the model longer than 120 s to generate, so
  the read times out (`TimeoutError: The read operation timed out`) before
  any data arrives. Both attempts failed identically.
- **Rate limit (2 tasks: json, delimited-list).** `HTTP Error 429: Too Many
  Requests` on both attempts — these ran back-to-back late in the run,
  after the earlier long generations.
- **Recitation filter (1 task: duration).** The final attempt returned a
  payload with `finishReason: "RECITATION"` and no text: "The generated
  content was filtered because it may contain material that resembles
  existing copyrighted works." Asking for a near-verbatim reproduction of
  a 1437-line published source file trips the filter. (Only the final
  attempt's reply/stderr were preserved by the runner, so the first
  attempt's mode for this task is not on record; both attempts failed.)

## Why the 3 replies failed the emission check

All three replies parsed as valid Python and all three DO contain the
feature (remove-rename: `remove_command`/`rename_command` present;
choice-suggestions: `difflib.get_close_matches` inside `Choice`;
nushell: `NushellComplete` class + `_SOURCE_NUSHELL` present). What they
do not contain is the rest of the file: the model silently omitted
unchanged sections (no `...` markers, no truncation mid-line — the files
just end early at 37%, 67%, and 83% of the pristine line counts). The
95%-of-pristine line-count check caught all three. Writing one of these
files out would delete a third of the module, so none was tested.

## Comparison with run 1

- Run 1 (diff emission): 0/10 — all 10 replies arrived, all 10 diffs were
  malformed or non-applying. Run 2 (full-file emission): 0/10 — only 3 of
  10 replies arrived at all, and all 3 were abbreviated files.
- Run 2 fixed the diff-emission problem by removing diffs from the
  channel, but full-file emission is a worse channel for this setup: the
  files are too long for one non-streaming call (120 s timeout, 429s,
  recitation filter) and the model condenses instead of reproducing them.
- Neither run reached the feature tests, so neither run measures coding
  ability. The oracle (10/10) still proves all 10 tasks are solvable.
  What would measure coding ability is an agentic loop (read/edit/test/
  repair with small, targeted edits) or a streaming client without the
  120 s cap — both outside this one-shot, one-attempt method.

## Harness sanity checks (same session)

- Oracle patch for `click-email-type` applies cleanly with `git apply` to
  a pristine copy and its test.sh writes reward 1 — the harness accepts
  well-formed changes and the reward path works (re-checked before run 2).
- The parser self-test before the run verified missing-file detection;
  the line-count check was exercised by the run itself (it caught all 3
  abbreviated files).
