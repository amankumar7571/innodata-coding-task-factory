import click
from click.testing import CliRunner

# Help output of _make_plain_cli() on the pristine base (click 8.5.1,
# terminal width 80), captured verbatim. A command with no help_group
# anywhere must produce byte-identical output.
EXPECTED_NO_GROUP_HELP = """\
Usage: cli [OPTIONS]

Options:
  --name TEXT      Your name.
  --count INTEGER  How many.
  --help           Show this message and exit.
"""


def _make_grouped_cli():
    @click.command()
    @click.option("--host", help_group="Connection", help="Host to connect to.")
    @click.option("--port", type=int, help_group="Connection", help="Port.")
    @click.option("--verbose", is_flag=True, help="Verbose output.")
    def cli(host, port, verbose):
        click.echo(f"host={host} port={port} verbose={verbose}")

    return cli


def _make_plain_cli():
    @click.command()
    @click.option("--name", help="Your name.")
    @click.option("--count", default=1, help="How many.")
    def cli(name, count):
        click.echo(f"{name} {count}")

    return cli


def test_grouped_options_help():
    runner = CliRunner()
    result = runner.invoke(_make_grouped_cli(), ["--help"])
    assert result.exit_code == 0
    assert "Connection options:" in result.output
    assert "Options:" in result.output
    options_section, _, connection_section = result.output.partition(
        "Connection options:"
    )
    assert "--verbose" in options_section
    assert "--host" in connection_section
    assert "--port" in connection_section
    assert "--host" not in options_section
    # Ungrouped section comes first.
    assert result.output.index("Options:") < result.output.index(
        "Connection options:"
    )


def test_group_order_follows_declaration():
    @click.command()
    @click.option("--out", help_group="Output", help="Output file.")
    @click.option("--host", help_group="Connection", help="Host.")
    @click.option("--port", help_group="Connection", help="Port.")
    def cli(out, host, port):
        pass

    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert result.output.index("Output options:") < result.output.index(
        "Connection options:"
    )
    # Within a group, options keep declaration order.
    connection_section = result.output.partition("Connection options:")[2]
    assert connection_section.index("--host") < connection_section.index("--port")


def test_no_group_no_change():
    runner = CliRunner()
    result = runner.invoke(_make_plain_cli(), ["--help"])
    assert result.exit_code == 0
    assert result.output == EXPECTED_NO_GROUP_HELP


def test_grouped_option_still_parses():
    runner = CliRunner()
    result = runner.invoke(
        _make_grouped_cli(), ["--host", "example.com", "--port", "8080"]
    )
    assert result.exit_code == 0
    assert "host=example.com port=8080 verbose=False" in result.output


def test_help_group_in_info_dict():
    cli = _make_grouped_cli()
    ctx = click.Context(cli)
    params = {param.name: param for param in cli.get_params(ctx)}
    assert params["host"].to_info_dict()["help_group"] == "Connection"
    assert params["verbose"].to_info_dict()["help_group"] is None
