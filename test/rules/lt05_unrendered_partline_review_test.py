"""Review tests for LT05 on a block line which is followed by rendered code."""

from sqlfluff.core import FluffConfig, Linter

LONG = "a" * 30


def _lines(sql):
    config = FluffConfig.from_string(
        "[sqlfluff]\ndialect = ansi\nrules = LT05\nmax_line_length = 20\n"
    )
    return [v.line_no for v in Linter(config=config).lint_string(sql).violations]


def test_lt05_long_macro_line_before_rendered_code():
    """The long text is in the macro, and no rendered line measures it."""
    assert _lines(f"{{% macro m() %}}\n{LONG} {{% endmacro %}} SELECT 1\n") == [2]


def test_lt05_long_macro_line_before_rendered_comment():
    """A rendered comment after the closing tag doesn't measure the macro."""
    sql = f"{{% macro m() %}}\n{LONG} {{% endmacro %}} -- c\nSELECT 1\n"
    assert _lines(sql) == [2]


def test_lt05_long_loop_line_before_rendered_code():
    """The long text is in the loop, and no rendered line measures it."""
    sql = f"SELECT 1\n{{% for x in [] %}}\n    , {LONG}{{% endfor %}}, 2\n"
    assert _lines(sql) == [3]
