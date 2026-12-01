# Duration parameter type

## Goal
Add `click.Duration` (`click.types.Duration`), a parameter type that parses human
duration strings into a `datetime.timedelta`.

## Base
Work in `/app`: a `pallets/click` checkout at tag `8.5.1`, commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Do not change the base commit.

## API
- `DurationParamType(ParamType[timedelta])`, `name = "duration"`, metavar `DURATION`.
- Module-level singleton `DURATION = DurationParamType()`, exported from
  `click/__init__.py` as `DURATION` and `Duration`.

## Behaviour (pinned)
- Units: `d` (days), `h` (hours), `m` (minutes), `s` (seconds). Units are
  case-insensitive (`1H30M` works). Whitespace between number and unit is allowed
  (`1h 30m`). Fractional values are allowed (`1.5h` = 90 minutes). Bare digits with no
  unit mean seconds (`90` = 90 seconds). Units may repeat and appear in any order
  (`30m1h` = 90 minutes).
- Reject: `5x`, `h`, `1h30x`, empty string, `-5m` (negatives rejected). Each rejection
  fails with `BadParameter` whose message contains the value and the words
  `not a valid duration`.
- `to_info_dict()["name"] == "duration"`; `repr(DURATION) == "DURATION"`.

## Constraints
- No other type changes.

## Verify
The graded feature tests live in `/tests` and are verifier-only — you cannot see
or run them. Verify your work with the smoke check below (run it in `/app`) and
the regression subset `python -m pytest /app/tests/test_types -q`.

```python
python - <<'EOF'
import click
from click.testing import CliRunner

@click.command()
@click.option("--for", "dur", type=click.DURATION)
def cli(dur):
    click.echo(dur.total_seconds())

r = CliRunner()
assert r.invoke(cli, ["--for", "1h30m"]).output == "5400.0\n"
assert r.invoke(cli, ["--for", "5x"]).exit_code == 2
assert repr(click.DURATION) == "DURATION"
print("smoke ok")
EOF
```
