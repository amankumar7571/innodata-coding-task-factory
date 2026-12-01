# Nushell shell completion

## Goal
Add a `NushellComplete` backend so click emits Nushell completion scripts, like it
already does for Bash, Zsh, Fish, and PowerShell.

## Base
Work in `/app`: a `pallets/click` checkout at tag `8.5.1`, commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Do not change the base commit.

## API
- `NushellComplete(ShellComplete)`: `name = "nushell"`, `source_template =
  _SOURCE_NUSHELL`.
- Registered via `@add_completion_class`; `get_completion_class("nushell")` returns the
  new class; `get_completion_class("bogus")` still returns `None`.
- `get_completion_args` reads the `COMP_WORDS` / `COMP_CWORD` env vars (base
  `ShellComplete.get_completion_args` raises `NotImplementedError`,
  `shell_completion.py:346-352`; the Bash/Zsh/Fish/PowerShell overrides are at
  `:431`, `:453`, `:485`, `:525` — follow the Bash pattern):
  `cwords = split_arg_string(os.environ["COMP_WORDS"])`,
  `cword = int(os.environ["COMP_CWORD"])`, `args = cwords[1:cword]`,
  `incomplete = cwords[cword]` or `""` when the index is out of range.
- `format_completion` emits exactly one tab-separated line per item:
  `f"{item.type}\t{value}\t{description}"`, where `description` is `item.help`
  (empty string when `None`). Before formatting, tabs, newlines, and carriage
  returns inside the value or the description are replaced with a single space
  each, so no character in a value can break the parse.

## Behaviour (pinned)
- `_SOURCE_NUSHELL` template: a Nushell `def` named `_{prog}_completion` taking
  `[context: string, position: int]` (the documented custom-completer signature).
  It takes the command line up to the cursor position, splits it into words
  quote-aware (a quoted section such as `"my file"` stays one word, quotes kept),
  and computes the cursor word index `cword` from those words (0 for an empty
  line; the word count when the line ends with a space; otherwise the last word's
  index). It forwards the words via the `COMP_WORDS` / `COMP_CWORD` env vars and
  the `nushell_complete` instruction to the CLI, parses each response line with
  Nushell's `parse` command and the pattern `"{type}\t{value}\t{description}"`,
  and returns `null` when any item carries a `file` or `dir` marker, so Nushell
  falls back to its own file completion for paths. Otherwise it returns a list
  of `{value: ..., description: ...}` records. The `extern` registers the prog
  name with a rest argument carrying the completer (`...args: string@<completer>`).
- `shell_complete(cli, {}, "mycli", "_MYCLI_COMPLETE", "nushell_source")` output contains
  `extern mycli` and the completion function name (mirrors the existing source tests for
  bash/zsh/fish in `test_shell_completion.py`).
- A `Path`/`File` parameter completes with the `file`-type marker the Nushell script
  handles (mirrors the `CompletionItem(type="file")` contract at shell_completion.py:67–100).
- `NushellComplete` is defined after `add_completion_class` in `shell_completion.py`
  because it registers itself with that decorator; the other built-in shells are
  registered through the `_available_shells` dict instead.

## Constraints
- Do not change any other shell backend. Work in `/app`.

## Verify
The graded feature tests live in `/tests` and are verifier-only — you cannot see
or run them. Verify your work with the smoke check below (run it in `/app`) and
the regression subset `python -m pytest /app/tests/test_shell_completion.py -q`.

```python
python - <<'EOF'
from click.shell_completion import get_completion_class
from click.core import Group, Command
from click.testing import CliRunner

assert get_completion_class("nushell") is not None
assert get_completion_class("bogus") is None
cli = Group("mycli", commands=[Command("a"), Command("b")])
out = CliRunner().invoke(cli, env={"_MYCLI_COMPLETE": "nushell_source"}).output
assert "extern mycli" in out and "_mycli_completion" in out
print("smoke ok")
EOF
```

If a `nu` binary is available, also save the `nushell_source` output above to a
file and run `nu <file>` — it must exit 0. (`nu --ide-check` exits 0 even on
garbage, so it proves nothing — execute the script.) The template was
validated this way under nu 0.107.0, and driven end to end from nu against a
live CLI: subcommand/option completion with descriptions, a comma in a value,
a quoted argument containing a space, and the file-marker fallback to `null`.)
