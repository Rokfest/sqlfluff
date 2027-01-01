"""Review tests for LT05 on lines which the root variant doesn't render."""

from sqlfluff.core import FluffConfig, Linter

LONG = "a" * 30


def _lines(sql, rule_config=""):
    config = FluffConfig.from_string(
        "[sqlfluff]\ndialect = ansi\nrules = LT05\nmax_line_length = 20\n" + rule_config
    )
    return [v.line_no for v in Linter(config=config).lint_string(sql).violations]


def _block_noqa_sql(opening, closing):
    return f"SELECT 1\n{opening}\n    , {LONG} /* noqa: LT05 */\n{closing}\n"


def test_lt05_block_comment_noqa_in_macro_body():
    """A block comment noqa applies, as it does on a rendered line."""
    assert _lines(_block_noqa_sql("{% macro m() %}", "{% endmacro %}")) == []


def test_lt05_block_comment_noqa_in_false_branch():
    """A block comment noqa still applies in a branch a variant renders."""
    assert _lines(_block_noqa_sql("{% if False %}", "{% endif %}")) == []


def test_lt05_branch_passed_by_a_variant_is_not_reported_again():
    """A variant renders this line and ignores its comment clause."""
    sql = (
        "SELECT 1;\n{% if False %}\nCREATE TABLE t (\n"
        f"    a int COMMENT '{LONG}'\n)\n{{% endif %}}\n"
    )
    config = "[sqlfluff:rules:layout.long_lines]\nignore_comment_clauses = True\n"
    assert _lines(sql, config) == []
