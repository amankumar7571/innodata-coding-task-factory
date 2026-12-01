# Command aliases

## Goal
Add an `aliases` parameter to `Command` so a subcommand can be invoked by alternate
names while `--help` and error messages keep showing only the canonical name.

## Base
Work in `/app`: a `pallets/click` checkout at tag `8.5.1`, commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Do not change the base commit.

## API
- `Command.__init__(..., aliases: Sequence[str] | None = None)` — store as
  `self.aliases = tuple(aliases or ())`.
- The `@click.command()`, `@click.group()` decorators and `Group.command()` must accept
  and forward `aliases` (they already forward `**kwargs` — verify this still works).
- `Command.to_info_dict(ctx)` must include `"aliases": list(self.aliases)`.

## Behaviour
- `Group.get_command(ctx, cmd_name)`: after the exact-name lookup misses, return the
  command whose `aliases` contains `cmd_name`. Alias matching is case-sensitive
  exact string match.
- `list_commands()` must NOT list aliases; `--help` shows only canonical names.
- Error messages and "Did you mean" suggestions use the canonical name, never an alias.
- `Group.resolve_command`: when the command was reached through an alias, the
  returned `cmd_name` is the canonical name, so help, usage, `invoked_subcommand`,
  and "Did you mean" all show it. This includes commands reached through a
  `CommandCollection`'s `sources` (a merged group's commands are found via their
  source group).
- `Group.add_command()`: registering a command whose name equals any existing
  command's alias raises `ValueError`; if an alias equals another command's
  canonical name (or an alias of another command), raise `ValueError` at
  registration time.
- An alias equal to the command's own canonical name is allowed and ignored;
  listing the same alias twice on one command is harmless (the command is still
  found once).
- Shell completion (`Group.shell_complete`) must complete canonical names only.

## Constraints
- Do not change the behaviour of any existing command, option, or help output when
  `aliases` is not used. Do not add new public exports from `click/__init__.py`.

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

@cli.command("list", aliases=["ls", "dir"])
def _list():
    click.echo("listed")

r = CliRunner()
assert r.invoke(cli, ["ls"]).output == "listed\n"
assert r.invoke(cli, ["dir"]).output == "listed\n"
assert "ls" not in r.invoke(cli, ["--help"]).output
print("smoke ok")
EOF
```
