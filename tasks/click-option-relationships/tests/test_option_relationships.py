import pytest

import click
from click.testing import CliRunner


def _make_cli():
    @click.command()
    @click.option(
        "--json", "json_", is_flag=True, conflicts_with=["--yaml"], envvar="TEST_JSON"
    )
    @click.option("--yaml", is_flag=True)
    @click.option("--output", requires=["--format"])
    @click.option("--format", "format_", envvar="TEST_FORMAT")
    def cli(json_, yaml, output, format_):
        click.echo(f"json={json_} yaml={yaml} output={output} format={format_}")

    return cli


def test_conflicting_options_rejected():
    runner = CliRunner()
    result = runner.invoke(_make_cli(), ["--json", "--yaml"])
    assert result.exit_code == 2
    assert "--json" in result.output
    assert "--yaml" in result.output
    assert "conflicts with" in result.output


def test_conflict_not_triggered_by_default():
    runner = CliRunner()
    result = runner.invoke(_make_cli(), ["--json"])
    assert result.exit_code == 0
    assert "json=True" in result.output


def test_requires_option_missing():
    runner = CliRunner()
    result = runner.invoke(_make_cli(), ["--output", "out.txt"])
    assert result.exit_code == 2
    assert "--output" in result.output
    assert "--format" in result.output
    assert "requires" in result.output


def test_requires_satisfied_via_envvar():
    runner = CliRunner()
    result = runner.invoke(
        _make_cli(), ["--output", "out.txt"], env={"TEST_FORMAT": "json"}
    )
    assert result.exit_code == 0
    assert "format=json" in result.output


def test_requires_satisfied_on_commandline():
    runner = CliRunner()
    result = runner.invoke(
        _make_cli(), ["--output", "out.txt", "--format", "json"]
    )
    assert result.exit_code == 0


def test_requires_not_satisfied_by_default():
    @click.command()
    @click.option("--output", requires=["--format"])
    @click.option("--format", "format_", default="json")
    def cli(output, format_):
        click.echo("ok")

    runner = CliRunner()
    result = runner.invoke(cli, ["--output", "out.txt"])
    assert result.exit_code == 2
    assert "--format" in result.output


def test_unknown_relationship_target_raises():
    with pytest.raises(ValueError):

        @click.command()
        @click.option("--json", is_flag=True, conflicts_with=["--nope"])
        def cli(json):
            pass


def test_conflict_via_envvar_counts_as_supplied():
    runner = CliRunner()
    result = runner.invoke(_make_cli(), ["--yaml"], env={"TEST_JSON": "1"})
    assert result.exit_code == 2
    assert "--json" in result.output
    assert "--yaml" in result.output


def test_count_zero_is_not_supplied():
    @click.command()
    @click.option("--verbose", "-v", count=True, conflicts_with=["--quiet"])
    @click.option("--quiet", is_flag=True)
    def cli(verbose, quiet):
        click.echo(f"verbose={verbose} quiet={quiet}")

    runner = CliRunner()
    assert runner.invoke(cli, ["--quiet"]).exit_code == 0
    result = runner.invoke(cli, ["-v", "--quiet"])
    assert result.exit_code == 2
    assert "--verbose" in result.output
    assert "--quiet" in result.output
