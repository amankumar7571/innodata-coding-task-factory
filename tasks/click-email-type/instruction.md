# Email parameter type

## Goal
Add `click.Email` (`click.types.Email`), a parameter type that validates an email
address and returns it lower-cased.

## Base
Work in `/app`: a `pallets/click` checkout at tag `8.5.1`, commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Do not change the base commit.

## API
- `EmailParamType(ParamType[str])`, `name = "email"`, metavar `EMAIL`.
- Module-level singleton `EMAIL = EmailParamType()`, exported from `click/__init__.py`
  as `EMAIL` and `Email`.

## Behaviour (pinned)
- Accept: `user@example.com`, `First.Last+tag@sub.example.co.uk`. Return the value
  lower-cased (document this in the class docstring).
- Reject: `not-an-email`, `a@b`, `@example.com`, `a@@b.com`, empty string, values with
  whitespace inside. Each rejection fails with `BadParameter` whose message contains
  the value and the words `not a valid email address`.
- Validation rule: strip surrounding whitespace, then require the regex
  `[^@\s]+@[^@\s]+\.[^@\s]+` to fully match (plus explicit empty-local/domain guards).
- `to_info_dict()["name"] == "email"`; `repr(EMAIL) == "EMAIL"`.

## Constraints
- No other type changes.

## Verify
The graded feature tests live in `/tests` and are verifier-only — you cannot see
or run them. Verify your work with the smoke check below (run it in `/app`) and
the regression subset `python -m pytest /app/tests/test_types -q`.

```python
python - <<'EOF'
import click
from click.testing import CliRunner

@click.command()
@click.option("--email", type=click.EMAIL)
def cli(email):
    click.echo(email)

r = CliRunner()
assert r.invoke(cli, ["--email", "User@Example.COM"]).output == "user@example.com\n"
assert r.invoke(cli, ["--email", "not-an-email"]).exit_code == 2
assert repr(click.EMAIL) == "EMAIL"
print("smoke ok")
EOF
```
