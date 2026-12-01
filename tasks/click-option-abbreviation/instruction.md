# Long-option prefix abbreviation

## Goal
Let a command accept unambiguous prefixes of its long options, opt-in via
`context_settings={"allow_abbrev": True}` — `--verb` resolves to `--verbose`
when no other long option shares the prefix, like argparse's `allow_abbrev`.

## Base
Work in `/app`: a `pallets/click` checkout at tag `8.5.1`, commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Do not change the base commit.

## API
- `Context.__init__(..., allow_abbrev: bool | None = None)` — falls back to
  `Command.allow_abbrev` (class attribute, default `False`) when not given.
  Reachable as `context_settings={"allow_abbrev": True}` on the command.
- `Context.allow_abbrev` and `Command.allow_abbrev` are the public flags.

## Behaviour (pinned)
- Long options only. Short options (`-v`) are unaffected, and `--help` output
  still lists the full option names.
- An exact long-option match always wins: if both `--verb` and `--verbose`
  exist, `--verb` resolves to `--verb`, never to `--verbose`.
- A typed long option with no exact match resolves to the unique long option
  it is a prefix of (`--verb` → `--verbose`).
- An ambiguous prefix (two or more long options share it, e.g. `--ver` with
  `--verbose` and `--version`) fails with `NoSuchOption` (exit 2, error names
  the typed option).
- An unknown prefix with no match fails exactly as before (`NoSuchOption`,
  exit 2).
- The `--opt=value` form abbreviates too (`--out=x` → `--output x`).
- Disabled by default: without `allow_abbrev`, `--verb` is `NoSuchOption`
  (exit 2) exactly as on the pristine base.
- Abbreviation happens in the parser's long-option match, so it composes
  with the existing fallbacks (`ignore_unknown_options`, short-option
  dispatch): an abbreviation that matches nothing still goes through the
  normal unknown-option path.

## Constraints
- No change to short-option parsing, help output, or any behaviour when
  `allow_abbrev` is off (the default). Do not add new exception classes.

## Verify
The graded feature tests live in `/tests` and are verifier-only — you cannot see
or run them. Verify your work with the smoke check below (run it in `/app`) and
the regression subset `python -m pytest /app/tests/test_parser.py /app/tests/test_options.py -q`.

```python
python - <<'EOF'
import click
from click.testing import CliRunner

@click.command(context_settings={"allow_abbrev": True})
@click.option("--verbose", is_flag=True)
@click.option("--version", is_flag=True)
@click.option("--output", default="dflt")
def cli(verbose, version, output):
    click.echo(f"{verbose} {version} {output}")

r = CliRunner()
assert r.invoke(cli, ["--verb"]).output == "True False dflt\n"
assert r.invoke(cli, ["--out", "x"]).output == "False False x\n"
assert r.invoke(cli, ["--ver"]).exit_code == 2
print("smoke ok")
EOF
```
