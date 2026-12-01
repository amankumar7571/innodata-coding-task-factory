import click
from click.testing import CliRunner


def _make_cli(choices, case_sensitive=True):
    @click.command()
    @click.option("--color", type=click.Choice(choices, case_sensitive=case_sensitive))
    def cli(color):
        click.echo(color)

    return cli


def test_choice_typo_suggests():
    runner = CliRunner()
    result = runner.invoke(_make_cli(["red", "green", "blue"]), ["--color", "blu"])
    assert result.exit_code == 2
    assert "'blu' is not one of 'red', 'green', 'blue'." in result.output
    assert "Did you mean 'blue'?" in result.output


def test_choice_no_suggestion_when_far():
    runner = CliRunner()
    result = runner.invoke(_make_cli(["red", "green", "blue"]), ["--color", "xyz"])
    assert result.exit_code == 2
    assert "'xyz' is not one of 'red', 'green', 'blue'." in result.output
    assert "Did you mean" not in result.output


def test_choice_multiple_suggestions():
    runner = CliRunner()
    result = runner.invoke(
        _make_cli(["push", "pull", "pause"]), ["--color", "puse"]
    )
    assert result.exit_code == 2
    assert "(Did you mean one of: 'pause', 'push'?)" in result.output


def test_choice_case_insensitive_suggestion():
    runner = CliRunner()
    result = runner.invoke(
        _make_cli(["red", "green", "blue"], case_sensitive=False),
        ["--color", "BLU"],
    )
    assert result.exit_code == 2
    assert "Did you mean 'blue'?" in result.output


def test_choice_at_most_three_suggestions():
    # Four choices are all close to "at", but n=3 caps the suggestion.
    runner = CliRunner()
    result = runner.invoke(
        _make_cli(["cat", "bat", "rat", "hat"]), ["--color", "at"]
    )
    assert result.exit_code == 2
    assert "Did you mean one of:" in result.output
    suggestion = result.output.split("Did you mean one of:")[1]
    assert suggestion.count("'") == 6  # exactly three quoted names
    assert "'bat'" not in suggestion  # the 4th close match is dropped


def test_choice_cutoff_boundary():
    # difflib ratio vs 'blue': "bxu" is 0.571 (below the 0.6 cutoff),
    # "bl" is 0.667 (above it). The cutoff is pinned, not approximate.
    runner = CliRunner()
    below = runner.invoke(_make_cli(["red", "green", "blue"]), ["--color", "bxu"])
    assert below.exit_code == 2
    assert "Did you mean" not in below.output
    above = runner.invoke(_make_cli(["red", "green", "blue"]), ["--color", "bl"])
    assert above.exit_code == 2
    assert "Did you mean 'blue'?" in above.output


def test_choice_case_sensitive_no_suggestion():
    # Case-sensitive choice: "BLU" matches nothing (ratio 0.0 vs 'blue').
    runner = CliRunner()
    result = runner.invoke(_make_cli(["red", "green", "blue"]), ["--color", "BLU"])
    assert result.exit_code == 2
    assert "Did you mean" not in result.output
