import pytest

import click
from click.testing import CliRunner


def _make_cli():
    @click.group()
    def cli():
        pass

    @cli.command()
    def hello():
        click.echo("hello")

    @cli.command()
    def goodbye():
        click.echo("goodbye")

    return cli


def test_remove_command():
    cli = _make_cli()
    runner = CliRunner()
    cli.remove_command("hello")
    result = runner.invoke(cli, ["hello"])
    assert result.exit_code == 2
    assert "No such command 'hello'" in result.output
    help_result = runner.invoke(cli, ["--help"])
    assert "hello" not in help_result.output
    assert "goodbye" in help_result.output
    assert runner.invoke(cli, ["goodbye"]).output == "goodbye\n"


def test_remove_unknown_raises():
    cli = _make_cli()
    with pytest.raises(KeyError):
        cli.remove_command("nope")


def test_rename_command():
    cli = _make_cli()
    runner = CliRunner()
    cli.rename_command("hello", "hi")
    assert runner.invoke(cli, ["hi"]).output == "hello\n"
    result = runner.invoke(cli, ["hello"])
    assert result.exit_code == 2
    assert "No such command 'hello'" in result.output
    assert "hi" in runner.invoke(cli, ["--help"]).output


def test_rename_onto_existing_raises():
    cli = _make_cli()
    with pytest.raises(ValueError):
        cli.rename_command("hello", "goodbye")


def test_rename_unknown_raises():
    cli = _make_cli()
    # Unknown `old` raises KeyError even when `new` already exists:
    # the `old` lookup happens before the collision check.
    with pytest.raises(KeyError):
        cli.rename_command("nope", "goodbye")


def test_rename_preserves_dict_position():
    cli = _make_cli()
    # Registration order is hello, goodbye; dict order is the same.
    assert list(cli.commands) == ["hello", "goodbye"]
    cli.rename_command("hello", "hi")
    # `hi` keeps `hello`'s slot instead of moving to the end.
    assert list(cli.commands) == ["hi", "goodbye"]
    # The command object's own name follows the rename.
    assert cli.commands["hi"].name == "hi"


def test_rename_invalid_name_raises():
    cli = _make_cli()
    for bad in ["", "has space", "a\tb"]:
        with pytest.raises(ValueError):
            cli.rename_command("hello", bad)
    # Failed renames leave the group untouched.
    assert list(cli.commands) == ["hello", "goodbye"]
