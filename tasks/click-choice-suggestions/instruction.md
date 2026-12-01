# "Did you mean ...?" suggestions for invalid Choice values

## Goal
When a `Choice` value is invalid, append a close-match suggestion to the error message,
reusing the existing `difflib` machinery used for unknown options and commands.

## Base
Work in `/app`: a `pallets/click` checkout at tag `8.5.1`, commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Do not change the base commit.

## API
- No signature changes. `Choice.get_invalid_choice_message()` keeps its signature; its
  return value gains a suggestion suffix when a close match exists.

## Behaviour (pinned)
- `Choice(["red", "green", "blue"])` with value `blu` → error contains
  `Did you mean 'blue'?` after the existing `"'blu' is not one of ..."` text.
- Value `xyz` (far from every choice) → error lists the choices with NO `Did you mean`.
- Multiple close matches use the existing `_format_possibilities` plural form
  (`(Did you mean one of: ...?)`), matching the wording the exception classes already
  produce.
- Case-insensitive choice (`case_sensitive=False`) with value `BLU` still suggests
  `'blue'`.
- Cutoff and count: `difflib.get_close_matches(value, choices, n=3, cutoff=0.6)` — match
  the call-site style of the exception classes; pin it with the tests. At most 3
  suggestions are ever shown, even when more choices are close; a value whose best
  ratio is below 0.6 gets no suggestion. A case-sensitive choice compares the value
  as typed, so `BLU` suggests nothing for `['red', 'green', 'blue']`.
- Existing tests asserting the old message must still pass when there is no close match
  (the suggestion is appended, never substituted).

## Constraints
- Check `tests/test_types/test_Choice.py` FIRST for exact-message assertions on
  near-miss values — if any exist, they need updating as part of this change (note it in
  the patch).

## Note on existing exact-message assertions (verified)
`tests/test_types/test_Choice.py` asserts the exact message for value `'d'` against
choices `['a', 'b', 'c']`, and `tests/test_basic.py`, `tests/test_normalization.py`,
and `tests/test_options.py` assert exact messages for values `'meh'` and `'random'`
against their choice sets. None of these values is a close match for its choices
under `difflib.get_close_matches(..., n=3, cutoff=0.6)` (verified empirically), so
no suggestion is appended for them and **no existing test needs updating**. The
whole `tests/test_types/` directory plus `test_basic.py`, `test_options.py`, and
`test_normalization.py` pass unchanged with the oracle applied (788 tests in the
three adjacent files, 68 in `tests/test_types/` — the 788 are the regression
assurance run, outside the graded regression subset, which is `tests/test_types/`
alone; see REPORT.md).

## Verify
The graded feature tests live in `/tests` and are verifier-only — you cannot see
or run them. Verify your work with the smoke check below (run it in `/app`) and
the regression subset `python -m pytest /app/tests/test_types -q`.

```python
python - <<'EOF'
import click
from click.testing import CliRunner

@click.command()
@click.option("--color", type=click.Choice(["red", "green", "blue"]))
def cli(color):
    click.echo(color)

r = CliRunner()
out = r.invoke(cli, ["--color", "blu"]).output
assert "Did you mean 'blue'?" in out
assert "Did you mean" not in r.invoke(cli, ["--color", "xyz"]).output
print("smoke ok")
EOF
```
