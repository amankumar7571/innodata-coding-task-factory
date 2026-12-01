# Named option groups in help output

## Goal
Add a `help_group` parameter to `Option` so `--help` renders related options under
their own headings.

## Base
Work in `/app`: a `pallets/click` checkout at tag `8.5.1`, commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Do not change the base commit.

## API
- `Option.__init__(..., help_group: str | None = None)` — store it; include it in
  `to_info_dict()`.

## Behaviour (pinned — test the exact strings)
- Section heading format: `f"{group} options:"` (e.g. `Connection options:`).
- The ungrouped `Options:` section comes FIRST; grouped sections follow in
  first-declaration order (not alphabetical).
- Within each section, options keep declaration order.
- A command with no `help_group` anywhere produces help output byte-identical to the
  pre-feature output.
- Grouped options still parse and reach the callback normally.

## Constraints
- Only `Command.format_options()` changes; `get_help_record` is unchanged.

## Verify
The graded feature tests live in `/tests` and are verifier-only — you cannot see
or run them. Verify your work with the smoke check below (run it in `/app`) and
the regression subset `python -m pytest /app/tests/test_options.py /app/tests/test_formatting.py -q`.

```python
python - <<'EOF'
import click
from click.testing import CliRunner

@click.command()
@click.option("--host", help_group="Connection")
@click.option("--port", help_group="Connection")
@click.option("--verbose", is_flag=True)
def cli(host, port, verbose):
    pass

out = CliRunner().invoke(cli, ["--help"]).output
assert "Connection options:" in out
assert out.index("Options:") < out.index("Connection options:")
print("smoke ok")
EOF
```
