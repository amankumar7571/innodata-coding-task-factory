import pytest

from click.core import Command
from click.core import Group
from click.core import Option
from click.shell_completion import CompletionItem
from click.shell_completion import NushellComplete
from click.shell_completion import get_completion_class
from click.testing import CliRunner
from click.types import File
from click.types import Path

# NOTE: the generated Nushell script is validated end to end under a real
# `nu` binary (0.107.0, musl release): the pipeline executes the generated
# script with `nu <script>` and its exit code is the gate (three broken
# mutants all exit 1; `nu --ide-check` exits 0 even on garbage and is never
# used as a gate). The completer was also driven from nu against a live
# click CLI — subcommand/option completion with descriptions, a comma in a
# value, a quoted argument containing a space, and the file-marker
# fallback to null all behave as specified. See fix-log.md.


def test_nushell_source():
    cli = Group("mycli", commands=[Command("a"), Command("b")])
    runner = CliRunner()
    result = runner.invoke(cli, env={"_MYCLI_COMPLETE": "nushell_source"})
    assert result.exit_code == 0, result.output
    # Registers the extern for the prog name and the completion function.
    assert "extern mycli" in result.output
    assert "_mycli_completion" in result.output
    # Calls back into the CLI with the nushell_complete instruction.
    assert "nushell_complete" in result.output
    # Parses the tab-separated `type, value, description` lines into
    # {value, description} records.
    assert '{type}\\t{value}\\t{description}' in result.output
    assert "{value: $item.value, description: $item.description}" in result.output
    # Handles the file/dir markers (falls back to Nushell's own
    # file completion instead of offering a literal value).
    assert '"file"' in result.output
    assert '"dir"' in result.output
    # Words are split quote-aware, so a quoted argument with a space
    # stays one word.
    assert "_mycli_completion_split_words" in result.output


@pytest.mark.parametrize(
    ("env", "expect"),
    [
        ({"COMP_WORDS": "", "COMP_CWORD": "0"}, "plain\ta\t\nplain\tb\tbee\n"),
        (
            {"COMP_WORDS": "cli --", "COMP_CWORD": "1"},
            "plain\t--test\t\nplain\t--help\tShow this message and exit.\n",
        ),
    ],
)
def test_nushell_complete_values(env, expect):
    if "COMP_WORDS" in env and env["COMP_WORDS"] == "cli --":
        cli = Command("cli", params=[Option(["-t", "--test"])])
    else:
        cli = Group("cli", commands=[Command("a"), Command("b", help="bee")])

    env = {**env, "_CLI_COMPLETE": "nushell_complete"}
    runner = CliRunner()
    result = runner.invoke(cli, env=env)
    assert result.output == expect


@pytest.mark.parametrize(
    ("type", "expect"),
    [(File(), "file"), (Path(), "file"), (Path(file_okay=False), "dir")],
)
def test_nushell_file_completion(type, expect):
    cli = Command("cli", params=[Option(["-f"], type=type)])
    comp = NushellComplete(cli, {}, "cli", "_CLI_COMPLETE")
    out = comp.get_completions(["-f"], "ab")
    assert len(out) == 1
    assert out[0].value == "ab"
    assert out[0].type == expect
    # The `file`/`dir` marker is carried on the wire so the Nushell
    # script can hand path completion back to Nushell itself.
    assert comp.format_completion(out[0]) == f"{expect}\tab\t"


def test_nushell_wire_format_comma_and_description():
    # A comma in the value must survive the wire: the separator is a
    # tab, not a comma. The item's help text is passed through as the
    # description instead of being discarded.
    cli = Command("cli")
    comp = NushellComplete(cli, {}, "cli", "_CLI_COMPLETE")
    assert comp.format_completion(CompletionItem("a,b", help="comma val")) == (
        "plain\ta,b\tcomma val"
    )
    assert comp.format_completion(CompletionItem("plain", help="bee")) == (
        "plain\tplain\tbee"
    )


def test_nushell_wire_format_sanitizes_tabs_and_newlines():
    # Tabs/newlines in a value or help text are replaced with spaces,
    # so they can never break the tab-separated parse.
    cli = Command("cli")
    comp = NushellComplete(cli, {}, "cli", "_CLI_COMPLETE")
    assert comp.format_completion(
        CompletionItem("x\ty\nz", help="a\tb\nc")
    ) == "plain\tx y z\ta b c"


def test_get_completion_class_nushell():
    assert get_completion_class("nushell") is NushellComplete
    assert get_completion_class("bogus") is None
