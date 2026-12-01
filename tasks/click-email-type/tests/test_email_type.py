import click
from click.testing import CliRunner


def _make_cli():
    @click.command()
    @click.option("--email", type=click.EMAIL)
    def cli(email):
        click.echo(email)

    return cli


def test_email_valid():
    cli = _make_cli()
    runner = CliRunner()
    result = runner.invoke(cli, ["--email", "User@Example.COM"])
    assert result.exit_code == 0, result.output
    assert result.output == "user@example.com\n"
    result = runner.invoke(cli, ["--email", "First.Last+tag@sub.example.co.uk"])
    assert result.exit_code == 0, result.output
    assert result.output == "first.last+tag@sub.example.co.uk\n"


def test_email_invalid():
    cli = _make_cli()
    runner = CliRunner()
    for bad in ["not-an-email", "a@b", "@example.com", "a@@b.com", "", "a b@c.com"]:
        result = runner.invoke(cli, ["--email", bad])
        assert result.exit_code == 2, (bad, result.output)
        assert "is not a valid email address" in result.output, result.output
        if bad:
            assert bad in result.output, result.output


def test_email_in_help():
    cli = _make_cli()
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "EMAIL" in result.output


def test_email_repr_and_info_dict():
    assert repr(click.EMAIL) == "EMAIL"
    assert click.EMAIL.to_info_dict()["name"] == "email"
    assert click.Email is click.types.EmailParamType
