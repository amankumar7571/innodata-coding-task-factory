# Group.remove_command() and Group.rename_command()

## Goal
Add `remove_command(name)` and `rename_command(old, new)` to `Group`.

## Base
Work in `/app`: a `pallets/click` checkout at tag `8.5.1`, commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Do not change the base commit.

## API (pinned — test the exact error types)
- `remove_command(name)`: delete the command from the group. Unknown name raises
  `KeyError`.
- `rename_command(old, new)`: move the command to the new name. Renaming onto an
  existing command name raises `ValueError`. Unknown `old` raises `KeyError`. When the
  command object's own `name` equals `old`, update it to `new` so help/usage stay
  consistent. Check order is pinned: `old` is looked up FIRST — unknown `old` raises
  `KeyError` even when `new` already exists (the collision check runs second).
  `new` must be a non-empty single token: an empty name or one containing
  whitespace raises `ValueError`. The renamed command keeps `old`'s position in the
  `commands` dict (dict iteration order is unchanged; `list_commands()` sorts its
  output, so it is unaffected either way).

## Behaviour
- After removal, invoking the name exits 2 with `No such command`, and `--help` no
  longer lists it; other commands still work.
- After rename, invoking the new name works, the old name fails, `--help` shows the new
  name. `list(cli.commands)` keeps the renamed command in `old`'s slot.
- `list_commands`, `format_commands`, and shell completion follow the underlying dict
  with no separate changes.

## Constraints
- No other `Group` behaviour changes.

## Verify
The graded feature tests live in `/tests` and are verifier-only — you cannot see
or run them. Verify your work with the smoke check below (run it in `/app`) and
the regression subset `python -m pytest /app/tests/test_commands.py /app/tests/test_basic.py -q`.

```python
python - <<'EOF'
import click
from click.testing import CliRunner

@click.group()
def cli():
    pass

@cli.command()
def hello():
    click.echo("hello")

@cli.command()
def goodbye():
    click.echo("goodbye")

cli.rename_command("hello", "hi")
assert list(cli.commands) == ["hi", "goodbye"]
r = CliRunner()
assert r.invoke(cli, ["hi"]).output == "hello\n"
assert r.invoke(cli, ["hello"]).exit_code == 2
try:
    cli.rename_command("nope", "hi")
except KeyError:
    pass
else:
    raise AssertionError("expected KeyError")
print("smoke ok")
EOF
```
