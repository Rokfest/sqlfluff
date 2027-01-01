"""ST05 handling of ORDER BY names when looking for outer columns (#14)."""

from sqlfluff.core import FluffConfig, Linter


def _lint(sql: str, dialect: str):
    config = FluffConfig(overrides={"dialect": dialect, "rules": "ST05"})
    return Linter(config=config).lint_string(sql, fix=True)


def test_order_by_of_a_set_expression_does_not_crash():
    """An ORDER BY outside every select of the subquery is linted, not a crash."""
    sql = (
        "SELECT a.id FROM a\n"
        "JOIN (SELECT id FROM t UNION SELECT id FROM u ORDER BY id) AS b\n"
        "    ON a.id = b.id;\n"
    )
    for dialect in ("ansi", "postgres"):
        violations = _lint(sql, dialect).violations
        assert [v.rule_code() for v in violations] == ["ST05"]
        assert "Unexpected exception" not in violations[0].desc()


def test_window_order_by_name_is_not_a_select_alias():
    """A window's ORDER BY can't see select aliases, so `w` may be q's column."""
    sql = (
        "SELECT q.id, x.w\n"
        "FROM q\n"
        "CROSS APPLY (\n"
        "    SELECT c.v AS w, ROW_NUMBER() OVER (ORDER BY w) AS n FROM c\n"
        ") AS x;\n"
    )
    assert _lint(sql, "tsql").fix_string()[0] == sql
