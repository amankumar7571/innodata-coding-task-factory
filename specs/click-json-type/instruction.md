# JSON parameter type

## Goal
Add `click.JSON` (`click.types.JSON`), a parameter type that parses a JSON string into
a Python object.

## Base
Work in `/app`: a `pallets/click` checkout at tag `8.5.1`, commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Do not change the base commit.

## API
- `JSONParamType(ParamType[t.Any])`, `name = "json"`, metavar `JSON`.
- Module-level singleton `JSON = JSONParamType()`, exported from `click/__init__.py`
  as `JSON`.

## Behaviour (pinned)
- `json.loads` the value and return the result: `'{"a": 1}'` → `{"a": 1}`, `'[1, 2]'`
  → `[1, 2]`, `'true'` → `True`, `'"x"'` → `"x"`. Top-level scalars are allowed:
  `'42'` → `42`, `'null'` → `None`.
- A value that is not a string (e.g. a default already holding a Python object)
  passes through unchanged — only strings are parsed.
- A value starting with `@` is read as a file path and the file's contents are
  parsed as JSON instead; an unreadable or missing file fails with `BadParameter`
  naming the path.
- Only strict JSON is accepted: duplicate object keys are rejected (`BadParameter`
  naming the duplicated key, including keys in nested objects), and the
  non-standard constants `NaN`, `Infinity`, `-Infinity` are rejected
  (`BadParameter` naming the constant).
- Invalid JSON fails with `BadParameter` whose message contains the value and the
  `json.JSONDecodeError` position — `line <n>, column <m>` — plus the decoder's
  message (e.g. `Expecting property name enclosed in double quotes`).
- Must compose with `multiple=True`: repeated `--data '{"a":1}' --data '{"b":2}'` gives
  a tuple of two dicts.
- `to_info_dict()["name"] == "json"`; `repr(JSON) == "JSON"`.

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
@click.option("--data", type=click.JSON)
def cli(data):
    click.echo(repr(data))

r = CliRunner()
assert r.invoke(cli, ["--data", '{"a": 1}']).output == "{'a': 1}\n"
assert r.invoke(cli, ["--data", "42"]).output == "42\n"
assert r.invoke(cli, ["--data", "{a: 1}"]).exit_code == 2
assert r.invoke(cli, ["--data", '{"a": 1, "a": 2}']).exit_code == 2
assert r.invoke(cli, ["--data", "NaN"]).exit_code == 2
assert repr(click.JSON) == "JSON"
print("smoke ok")
EOF
```
