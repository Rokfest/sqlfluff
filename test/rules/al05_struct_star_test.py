"""AL05 must keep a table alias used to expand the fields of a struct column.

https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-star
"""

import sqlfluff


def test__al05_keeps_alias_used_by_struct_star():
    """`t.col.*` is alias `t`, struct column `col`, then all of its fields."""
    sql = "SELECT t.col.* FROM tbl AS t\n"
    unused = "SELECT col.* FROM tbl AS t\n"
    for dialect in ("sparksql", "databricks"):
        violations = sqlfluff.lint(sql, dialect=dialect, rules=["AL05"])
        # No codes at all: neither AL05 nor a parse error, which would hide it.
        assert [v["code"] for v in violations] == [], dialect
        assert sqlfluff.fix(sql, dialect=dialect, rules=["AL05"]) == sql
        # An alias that the star does not go through is still unused.
        fixed = sqlfluff.fix(unused, dialect=dialect, rules=["AL05"])
        assert fixed == "SELECT col.* FROM tbl\n", dialect
