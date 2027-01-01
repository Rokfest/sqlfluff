"""A block comment line holding a Jinja comment isn't indented past the limit."""

from sqlfluff.core import FluffConfig, Linter

# 148 characters: fits in column 1, would be 152 once indented.
LINE = "word " * 28 + "{# c #}" + "s"


def test__LT02_LT05_block_comment_line_with_jinja_comment_left_unindented() -> None:
    """The fix must not trade the LT02 for an LT05 which can't be fixed."""
    assert len(LINE) == 148
    sql = "\n".join(
        [
            "WITH src AS (",
            "    /*",
            LINE,
            "    */",
            "    SELECT 1 AS x",
            ")",
            "",
            "SELECT * FROM src",
            "",
        ]
    )
    linter = Linter(
        config=FluffConfig(
            overrides={
                "dialect": "databricks",
                "rules": "LT02,LT05",
                "max_line_length": 150,
            }
        )
    )

    linted = linter.lint_string(sql, fix=True)

    assert linted.fix_string()[0] == sql
    assert [(v.rule_code(), v.desc()) for v in linted.violations] == [
        (
            "LT02",
            "Expected indent of 4 spaces, but the line would be too long (152 > 150).",
        )
    ]
