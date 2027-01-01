"""ST06 tests for queries read by position through a cursor or ``INTO``."""

import sys

from sqlfluff.core import FluffConfig, Linter
from sqlfluff.core.parser import BaseSegment


def _linter(dialect: str) -> Linter:
    return Linter(config=FluffConfig(overrides={"dialect": dialect, "rules": "ST06"}))


def _assert_cursor_over_cte_unchanged(dialect: str, name: str, reference: str) -> None:
    sql = (
        f"DECLARE c CURSOR FOR WITH {name} AS (SELECT a + 1 AS x, b FROM t) "
        f"SELECT * FROM {reference};\n"
    )
    result = _linter(dialect).lint_string(sql, fix=True)

    assert result.fix_string()[0] == sql


def test_st06_plain_select_does_not_crawl_once_per_cte(monkeypatch):
    """A query with no cursor or INTO must not re-crawl the WITH for every CTE."""
    real_crawl = BaseSegment.recursive_crawl
    crawls = []

    def counting_crawl(self, *args, **kwargs):
        if sys._getframe(1).f_code.co_filename.endswith("ST06.py"):
            crawls.append(self)
        return real_crawl(self, *args, **kwargs)

    monkeypatch.setattr(BaseSegment, "recursive_crawl", counting_crawl)
    ctes = ", ".join(f"w{i} AS (SELECT a + 1 AS x, b FROM t)" for i in range(20))
    result = _linter("ansi").lint_string(f"WITH {ctes} SELECT * FROM w0;\n")

    assert len(result.violations) == 20
    # A few crawls of the whole WITH are fine; one or more per CTE is not.
    assert len(crawls) <= 3


def test_st06_cursor_wildcard_over_backtick_cte_keeps_order():
    """A quoted CTE name and a bare reference are the same CTE."""
    _assert_cursor_over_cte_unchanged("mysql", "`w`", "w")


def test_st06_cursor_wildcard_over_backtick_reference_keeps_order():
    """A bare CTE name and a quoted reference are the same CTE."""
    _assert_cursor_over_cte_unchanged("mysql", "w", "`w`")


def test_st06_cursor_wildcard_over_bracketed_cte_keeps_order():
    """The same for T-SQL square brackets."""
    _assert_cursor_over_cte_unchanged("tsql", "[w]", "w")
