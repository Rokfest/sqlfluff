"""LT02 doesn't indent a block comment line past the line length limit."""

from sqlfluff.core import FluffConfig, Linter

FITS_ONLY_UNINDENTED = "word " * 29 + "end"  # 148 characters
TOO_LONG_ALREADY = "word " * 31 + "end"  # 158 characters


def _linter() -> Linter:
    return Linter(
        config=FluffConfig(
            overrides={
                "dialect": "databricks",
                "rules": "LT02,LT05",
                "max_line_length": 150,
            }
        )
    )


def _sql(comment_lines: list[str]) -> str:
    return "\n".join(
        ["WITH src AS ("]
        + comment_lines
        + ["    SELECT 1 AS x", ")", "", "SELECT * FROM src", ""]
    )


def test__LT02_LT05_block_comment_line_left_unindented() -> None:
    """The line is reported by LT02 with the reason, and LT05 isn't triggered."""
    sql = _sql(["    /*", FITS_ONLY_UNINDENTED, "    */"])

    linted = _linter().lint_string(sql, fix=True)

    assert linted.fix_string()[0] == sql
    assert [(v.rule_code(), v.desc()) for v in linted.violations] == [
        (
            "LT02",
            "Expected indent of 4 spaces, but the line would be too long (152 > 150).",
        )
    ]


def test__LT02_LT05_block_comment_fix_is_stable() -> None:
    """Fixing a second time changes nothing."""
    sql = _sql(
        [
            "    /*",
            FITS_ONLY_UNINDENTED,
            FITS_ONLY_UNINDENTED,
            "short line",
            TOO_LONG_ALREADY,
            "    */",
        ]
    )

    once = _linter().lint_string(sql, fix=True).fix_string()[0]
    twice = _linter().lint_string(once, fix=True).fix_string()[0]

    assert once == _sql(
        [
            "    /*",
            FITS_ONLY_UNINDENTED,
            FITS_ONLY_UNINDENTED,
            "    short line",
            f"    {TOO_LONG_ALREADY}",
            "    */",
        ]
    )
    assert twice == once
