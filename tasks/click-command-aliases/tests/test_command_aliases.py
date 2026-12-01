import pytest

import click
from click.testing import CliRunner


def _make_cli():
    @click.group()
    def cli():
        pass

    @cli.command("list", aliases=["ls", "dir"])
    def list_cmd():
        click.echo("listed")

    @cli.command()
    def other():
        click.echo("other")

    return cli


def test_alias_invokes_command():
    cli = _make_cli()
    runner = CliRunner()
    assert runner.invoke(cli, ["ls"]).output == "listed\n"
    assert runner.invoke(cli, ["dir"]).output == "listed\n"
    assert runner.invoke(cli, ["list"]).output == "listed\n"


def test_alias_not_listed_in_help():
    cli = _make_cli()
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "list" in result.output
    assert "ls" not in result.output
    assert "dir" not in result.output


def test_alias_unknown_still_errors():
    cli = _make_cli()
    runner = CliRunner()
    result = runner.invoke(cli, ["lst"])
    assert result.exit_code == 2
    assert "No such command 'lst'" in result.output
    assert "Did you mean 'list'?" in result.output


def test_alias_collision_rejected():
    @click.group()
    def cli():
        pass

    @cli.command("list", aliases=["ls"])
    def list_cmd():
        pass

    with pytest.raises(ValueError):

        @cli.command("show", aliases=["list"])
        def show_cmd():
            pass


def test_alias_collision_with_existing_alias_rejected():
    @click.group()
    def cli():
        pass

    @cli.command("list", aliases=["ls"])
    def list_cmd():
        pass

    with pytest.raises(ValueError):

        @cli.command("show", aliases=["ls"])
        def show_cmd():
            pass


def test_alias_completion_completes_canonical_only():
    cli = _make_cli()
    ctx = click.Context(cli)
    completions = [item.value for item in cli.shell_complete(ctx, "l")]
    assert "list" in completions
    assert "ls" not in completions
    assert "dir" not in completions


def test_alias_in_info_dict():
    cli = _make_cli()
    ctx = click.Context(cli)
    cmd = cli.get_command(ctx, "list")
    assert cmd is not None
    assert cmd.to_info_dict(ctx)["aliases"] == ["ls", "dir"]
