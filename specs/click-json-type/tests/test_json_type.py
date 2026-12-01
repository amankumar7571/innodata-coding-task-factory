import click
from click.testing import CliRunner


def _make_cli(**option_kwargs):
    @click.command()
    @click.option("--data", type=click.JSON, **option_kwargs)
    def cli(data):
        click.echo(repr(data))

    return cli


def test_json_object():
    cli = _make_cli()
    runner = CliRunner()
    result = runner.invoke(cli, ["--data", '{"a": 1, "b": [1, 2]}'])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == repr({"a": 1, "b": [1, 2]})


def test_json_scalar_and_list():
    cli = _make_cli()
    runner = CliRunner()
    for raw, expected in [
        ("[1, 2]", [1, 2]),
        ("true", True),
        ('"x"', "x"),
        ("42", 42),
        ("null", None),
    ]:
        result = runner.invoke(cli, ["--data", raw])
        assert result.exit_code == 0, (raw, result.output)
        assert result.output.strip() == repr(expected), raw


def test_json_invalid():
    cli = _make_cli()
    runner = CliRunner()
    for bad in ["{a: 1}", "{"]:
        result = runner.invoke(cli, ["--data", bad])
        assert result.exit_code == 2, (bad, result.output)
        assert "Expecting property name enclosed in double quotes" in result.output
        assert bad in result.output


def test_json_with_multiple():
    cli = _make_cli(multiple=True)
    runner = CliRunner()
    result = runner.invoke(cli, ["--data", '{"a": 1}', "--data", '{"b": 2}'])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == repr(({"a": 1}, {"b": 2}))


def test_json_repr_and_info_dict():
    assert repr(click.JSON) == "JSON"
    assert click.JSON.to_info_dict()["name"] == "json"
    assert click.types.JSON is click.JSON


def test_json_duplicate_keys_rejected():
    cli = _make_cli()
    runner = CliRunner()
    for raw in ['{"a": 1, "a": 2}', '{"o": {"k": 1, "k": 2}}']:
        result = runner.invoke(cli, ["--data", raw])
        assert result.exit_code == 2, (raw, result.output)
        assert "duplicate key" in result.output, result.output


def test_json_strict_constants_rejected():
    cli = _make_cli()
    runner = CliRunner()
    for raw in ["NaN", "Infinity", "-Infinity"]:
        result = runner.invoke(cli, ["--data", raw])
        assert result.exit_code == 2, (raw, result.output)
        assert "non-standard JSON constant" in result.output, result.output


def test_json_from_file(tmp_path):
    data_file = tmp_path / "data.json"
    data_file.write_text('{"from": "file", "n": [1, 2]}')
    cli = _make_cli()
    runner = CliRunner()
    result = runner.invoke(cli, ["--data", f"@{data_file}"])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == repr({"from": "file", "n": [1, 2]})


def test_json_missing_file_rejected():
    cli = _make_cli()
    runner = CliRunner()
    result = runner.invoke(cli, ["--data", "@/no/such/file.json"])
    assert result.exit_code == 2, result.output
    assert "cannot read JSON file" in result.output, result.output


def test_json_error_names_position():
    cli = _make_cli()
    runner = CliRunner()
    result = runner.invoke(cli, ["--data", '{"a": }'])
    assert result.exit_code == 2, result.output
    assert "line 1" in result.output and "column" in result.output, result.output
