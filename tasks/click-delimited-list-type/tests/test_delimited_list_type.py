import click
from click.testing import CliRunner


def _make_cli():
    @click.command()
    @click.option("--tag", type=click.DelimitedList())
    @click.option("--port", type=click.DelimitedList(click.INT))
    @click.option("--colon-port", type=click.DelimitedList(click.INT, separator=":"))
    def cli(tag, port, colon_port):
        click.echo(repr(tag))
        click.echo(repr(port))
        click.echo(repr(colon_port))

    return cli


def test_delimited_strings():
    runner = CliRunner()
    result = runner.invoke(_make_cli(), ["--tag", "a,b,c"])
    assert result.exit_code == 0, result.output
    assert result.output.splitlines()[0] == "['a', 'b', 'c']"


def test_delimited_inner_type():
    runner = CliRunner()
    result = runner.invoke(_make_cli(), ["--port", "80,443"])
    assert result.exit_code == 0, result.output
    assert result.output.splitlines()[1] == "[80, 443]"


def test_delimited_inner_type_failure_names_bad_item():
    runner = CliRunner()
    result = runner.invoke(_make_cli(), ["--port", "80,xx"])
    assert result.exit_code == 2
    assert "xx" in result.output


def test_delimited_custom_separator():
    runner = CliRunner()
    result = runner.invoke(_make_cli(), ["--colon-port", "80:443"])
    assert result.exit_code == 0, result.output
    assert result.output.splitlines()[2] == "[80, 443]"


def test_delimited_custom_separator_rejects_other_separator():
    # With a ":" separator, "80,443" is one item and fails conversion.
    runner = CliRunner()
    result = runner.invoke(_make_cli(), ["--colon-port", "80,443"])
    assert result.exit_code == 2
    assert "80,443" in result.output


def test_delimited_empty_item():
    runner = CliRunner()
    result = runner.invoke(_make_cli(), ["--tag", "a,,c"])
    assert result.exit_code == 2


def test_delimited_whitespace_only_item():
    runner = CliRunner()
    result = runner.invoke(_make_cli(), ["--tag", "a, ,c"])
    assert result.exit_code == 2


def test_delimited_info_dict():
    info = click.DelimitedList(click.INT).to_info_dict()
    assert info["separator"] == ","
    assert info["type"]["name"] == "integer"
    assert info["name"] == "integer"
    assert info["param_type"] == "DelimitedList"
    assert click.DelimitedList(click.INT, separator=":").to_info_dict()["separator"] == ":"
    # `arity` is a property, not an info-dict key.
    assert click.DelimitedList(click.INT).arity == 1
    assert "arity" not in info


def test_delimited_shell_complete_empty():
    cli = _make_cli()
    param = next(p for p in cli.params if p.name == "tag")
    assert param.type.shell_complete(None, param, "") == []
