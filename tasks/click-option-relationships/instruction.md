# Mutually exclusive and required-together options

## Goal
Add `conflicts_with` and `requires` parameters to `Option` so click itself validates
option relationships instead of every application hand-rolling the check.

## Base
Work in `/app`: a `pallets/click` checkout at tag `8.5.1`, commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Do not change the base commit.

## API
- `Option.__init__(..., conflicts_with: Sequence[str] | None = None,
  requires: Sequence[str] | None = None)` — names of other parameters, stored as tuples.
- Validation runs in `Command.parse_args()` after all parameter processing.
- On violation raise `UsageError` naming both options by their longest long form,
  e.g. `Error: --json conflicts with --yaml` and
  `Error: --output requires --format` (exact wording is yours, but both option names
  must appear).

## Behaviour
- A relationship entry may be given as the parameter name (`"yaml"`), the long form
  (`"--yaml"`), or a short form (`"-y"`). The resolver matches an entry verbatim
  against each parameter's `opts`, and also matches the entry with leading `-`
  characters stripped and `-` converted to `_` against the parameter name — so
  `"--yaml"`, `"yaml"`, and `"-y"` (when `-y` is that option's short form) all
  resolve to the same parameter. The literal reading of the examples above is the
  contract: `"--yaml"` is an option string, not the parameter name `yaml`.
- A conflict/requirement fires only when the option was actually supplied with a
  non-default value. Use `ctx.get_parameter_source(name)`: `DEFAULT` and
  `DEFAULT_MAP` mean "not supplied" and must not trigger anything; `COMMANDLINE`,
  `ENVIRONMENT`, and `PROMPT` count as supplied. A `count` of 0 is "not supplied",
  and a `multiple` option with no values is "not supplied".
- An option supplied through its env var counts as supplied (so env var satisfies
  `requires`).
- A `conflicts_with`/`requires` entry naming a parameter that does not exist on the
  command must raise `ValueError` at decoration time.
- Self-reference is ignored: an option listing itself in its own
  `conflicts_with`/`requires` never fires. Symmetric conflicts (both sides declare
  each other) raise the same single `UsageError` as a one-sided declaration.

## Constraints
- Do not change behaviour when neither parameter is used. Do not add new exception
  classes.

## Verify
The graded feature tests live in `/tests` and are verifier-only — you cannot see
or run them. Verify your work with the smoke check below (run it in `/app`) and
the regression subset `python -m pytest /app/tests/test_options.py /app/tests/test_context.py -q`.

```python
python - <<'EOF'
import click
from click.testing import CliRunner

@click.command()
@click.option("--json", "fmt_json", is_flag=True, conflicts_with=["--yaml"])
@click.option("--yaml", is_flag=True)
@click.option("--output", requires=["--format"])
@click.option("--format", "fmt", default=None)
def cli(fmt_json, yaml, output, fmt):
    click.echo("ok")

r = CliRunner()
assert r.invoke(cli, ["--json", "--yaml"]).exit_code == 2
assert r.invoke(cli, ["--output", "x"]).exit_code == 2
assert r.invoke(cli, ["--output", "x", "--format", "f"]).exit_code == 0
print("smoke ok")
EOF
```
