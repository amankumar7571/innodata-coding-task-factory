# Regex parameter type

## Goal
Add `click.Regex` (`click.types.Regex`), a parameter type that compiles a value
with `re.compile` and returns the resulting `re.Pattern`.

## Base
Work in `/app`: a `pallets/click` checkout at tag `8.5.1`, commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Do not change the base commit.

## API
- `RegexParamType(ParamType[re.Pattern[str]])`, `name = "regex"`, metavar `REGEX`.
- `__init__(self, flags: re.RegexFlag | int = 0)` — flags passed to `re.compile`.
- Module-level singleton `REGEX = RegexParamType()`, exported from
  `click/__init__.py` as `REGEX` and `Regex`. Use the `REGEX` singleton for
  default flags; `Regex(flags=...)` must be instantiated — an uninstantiated
  parameter type is rejected by `convert_type`.

## Behaviour (pinned)
- `re.compile` the value and return the pattern: `r"\d+"` gives a pattern whose
  `search("abc123").group()` is `"123"`.
- `Regex(flags=re.IGNORECASE)` compiles case-insensitively: pattern `"abc"`
  matches `"ABC"`.
- Invalid regex fails with `BadParameter` whose message contains the value and the
  `re.error` text (e.g. `"[a-"` → `unterminated character set at position 0`).
- An already-compiled pattern passes through unchanged; any other non-string value
  fails with `BadParameter`.
- `to_info_dict()["name"] == "regex"`; `repr(REGEX) == "REGEX"`.

## Constraints
- No other type changes.

## Verify
The graded feature tests live in `/tests` and are verifier-only — you cannot see
or run them. Verify your work with the smoke check below (run it in `/app`) and
the regression subset `python -m pytest /app/tests/test_types -q`.

```python
python - <<'EOF'
import re
import click
from click.testing import CliRunner

@click.command()
@click.option("--pattern", type=click.REGEX)
def cli(pattern):
    click.echo(pattern.search("abc123").group())

r = CliRunner()
assert r.invoke(cli, ["--pattern", r"\d+"]).output == "123\n"
assert r.invoke(cli, ["--pattern", "[a-"]).exit_code == 2
assert repr(click.REGEX) == "REGEX"
assert click.Regex(flags=re.IGNORECASE).convert("abc", None, None).search("ABC")
print("smoke ok")
EOF
```
