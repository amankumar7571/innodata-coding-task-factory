import re

import click
from click.testing import CliRunner


def _make_cli(type=click.REGEX, haystack="abc123"):
    @click.command()
    @click.option("--pattern", type=type)
    def cli(pattern):
        click.echo(pattern.search(haystack).group())

    return cli


def test_regex_valid():
    cli = _make_cli()
    runner = CliRunner()
    result = runner.invoke(cli, ["--pattern", r"\d+"])
    assert result.exit_code == 0, result.output
    assert result.output == "123\n"


def test_regex_flags():
    cli = _make_cli(
        type=click.Regex(flags=re.IGNORECASE), haystack="ABC123"
    )
    runner = CliRunner()
    result = runner.invoke(cli, ["--pattern", "abc"])
    assert result.exit_code == 0, result.output
    assert result.output == "ABC\n"


def test_regex_invalid():
    cli = _make_cli()
    runner = CliRunner()
    result = runner.invoke(cli, ["--pattern", "[a-"])
    assert result.exit_code == 2
    assert "[a-" in result.output
    assert "unterminated character set" in result.output


def test_regex_passthrough():
    compiled = re.compile("a")
    assert click.REGEX.convert(compiled, None, None) is compiled


def test_regex_metavar():
    cli = _make_cli()
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])
    assert "REGEX" in result.output


def test_regex_repr_and_info_dict():
    assert repr(click.REGEX) == "REGEX"
    assert click.REGEX.to_info_dict()["name"] == "regex"
    assert click.types.Regex is click.Regex
