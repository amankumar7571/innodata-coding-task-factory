import click
from click.testing import CliRunner


def _make_cli():
    @click.command()
    @click.option("--dur", type=click.DURATION)
    def cli(dur):
        click.echo(dur.total_seconds())

    return cli


def test_duration_units():
    cli = _make_cli()
    runner = CliRunner()
    cases = [
        ("90s", 90.0),
        ("5m", 300.0),
        ("2h", 7200.0),
        ("1d", 86400.0),
        ("1h30m", 5400.0),
        ("90", 90.0),
        ("1.5h", 5400.0),
        ("1H30M", 5400.0),
        ("1h 30m", 5400.0),
        ("30m1h", 5400.0),
        ("1h30m15s", 5415.0),
    ]
    for raw, expected in cases:
        result = runner.invoke(cli, ["--dur", raw])
        assert result.exit_code == 0, (raw, result.output)
        assert float(result.output.strip()) == expected, raw


def test_duration_invalid():
    cli = _make_cli()
    runner = CliRunner()
    for bad in ["5x", "h", "1h30x", "", "-5m"]:
        result = runner.invoke(cli, ["--dur", bad])
        assert result.exit_code == 2, (bad, result.output)
        assert "not a valid duration" in result.output, result.output
        if bad:
            assert bad in result.output, result.output


def test_duration_on_argument():
    @click.command()
    @click.argument("dur", type=click.DURATION)
    def cli(dur):
        click.echo(dur.total_seconds())

    runner = CliRunner()
    result = runner.invoke(cli, ["2m"])
    assert result.exit_code == 0, result.output
    assert float(result.output.strip()) == 120.0


def test_duration_metavar():
    cli = _make_cli()
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "DURATION" in result.output


def test_duration_repr_and_info_dict():
    assert repr(click.DURATION) == "DURATION"
    assert click.DURATION.to_info_dict()["name"] == "duration"
    assert click.Duration is click.types.DurationParamType
