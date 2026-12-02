import click
from click.testing import CliRunner


def _make_cli(**kwargs):
    @click.command(context_settings={"allow_abbrev": True}, **kwargs)
    @click.option("--verbose", is_flag=True)
    @click.option("--version", is_flag=True)
    @click.option("--output", default="dflt")
    def cli(verbose, version, output):
        click.echo(f"{verbose} {version} {output}")

    return cli


def test_abbrev_unique_prefix():
    runner = CliRunner()
    result = runner.invoke(_make_cli(), ["--verb"])
    assert result.exit_code == 0, result.output
    assert result.output == "True False dflt\n"


def test_abbrev_value_option():
    runner = CliRunner()
    result = runner.invoke(_make_cli(), ["--out", "x"])
    assert result.exit_code == 0, result.output
    assert result.output == "False False x\n"
    result = runner.invoke(_make_cli(), ["--out=x"])
    assert result.exit_code == 0, result.output
    assert result.output == "False False x\n"


def test_abbrev_ambiguous():
    runner = CliRunner()
    result = runner.invoke(_make_cli(), ["--ver"])
    assert result.exit_code == 2
    assert "No such option '--ver'" in result.output


def test_abbrev_disabled_by_default():
    @click.command()
    @click.option("--verbose", is_flag=True)
    def cli(verbose):
        click.echo(verbose)

    runner = CliRunner()
    result = runner.invoke(cli, ["--verb"])
    assert result.exit_code == 2
    assert "No such option '--verb'" in result.output


def test_abbrev_exact_match_wins():
    @click.command(context_settings={"allow_abbrev": True})
    @click.option("--verb", is_flag=True)
    @click.option("--verbose", is_flag=True)
    def cli(verb, verbose):
        click.echo(f"{verb} {verbose}")

    runner = CliRunner()
    result = runner.invoke(cli, ["--verb"])
    assert result.exit_code == 0, result.output
    assert result.output == "True False\n"


def test_abbrev_unknown_still_errors():
    runner = CliRunner()
    result = runner.invoke(_make_cli(), ["--xyz"])
    assert result.exit_code == 2
    assert "No such option '--xyz'" in result.output
