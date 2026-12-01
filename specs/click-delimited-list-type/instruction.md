# DelimitedList parameter type

## Goal
Add `click.DelimitedList`, a parameter type that splits one value on a delimiter and
converts each item with an inner type, returning a list.

## Base
Work in `/app`: a `pallets/click` checkout at tag `8.5.1`, commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Do not change the base commit.

## API
- `DelimitedList(CompositeParamType[list[t.Any]])`,
  `__init__(self, type=None, separator=",")`. Inner type resolved via `convert_type`
  (same helper `Tuple` uses). Default inner type is `STRING`.
- Exported from `click/__init__.py` as `DelimitedList`.

## Behaviour (pinned)
- `--tag a,b,c` → `["a", "b", "c"]`. `--port 80,443` with `DelimitedList(INT)` →
  `[80, 443]`.
- Empty or whitespace-only items are an error: `--tag a,,c` → exit 2.
- An inner conversion failure fails with `BadParameter` naming the bad item
  (e.g. `--port 80,xx` errors mentioning `xx`).
- Custom separator: `DelimitedList(INT, separator=":")` accepts `80:443`. With a `:`
  separator, `80,443` is treated as one item and fails conversion (document this).
- `to_info_dict()` includes `separator` and the inner type's info dict under `type`,
  plus the inherited `param_type` and `name` keys: `name` is the inner type's name.
  `arity` is a property (not an info-dict key) and is `1`. The metavar comes from
  the inner type (`--tag TEXT`, `--port INTEGER`).
- `shell_complete` returns `[]` (no completion for free-form delimited values).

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
@click.option("--tag", type=click.DelimitedList())
@click.option("--port", type=click.DelimitedList(click.INT))
def cli(tag, port):
    click.echo(repr(tag))
    click.echo(repr(port))

r = CliRunner()
out = r.invoke(cli, ["--tag", "a,b,c", "--port", "80,443"]).output
assert out == "['a', 'b', 'c']\n[80, 443]\n", out
assert r.invoke(cli, ["--tag", "a,,c"]).exit_code == 2
info = click.DelimitedList(click.INT).to_info_dict()
assert info["separator"] == "," and info["type"]["name"] == "integer"
assert info["name"] == "integer" and info["param_type"] == "DelimitedList"
# `arity` is a property, not an info-dict key.
assert click.DelimitedList(click.INT).arity == 1
print("smoke ok")
EOF
```
