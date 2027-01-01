"""ST06 must keep the column order of exported queries (issue #16)."""

from sqlfluff.core import FluffConfig, Linter

_QUERY = "SELECT upper(a) AS u, b FROM t"


def _assert_unchanged(*cases: tuple[str, str]) -> None:
    """Fix each ``(dialect, sql)`` with ST06 and require that none changes."""
    changed = []
    for dialect, sql in cases:
        config = FluffConfig(overrides={"dialect": dialect, "rules": "ST06"})
        linted = Linter(config=config).lint_string(sql, fix=True)
        assert "PRS" not in [v.rule_code() for v in linted.violations], sql
        fixed = linted.fix_string()[0]
        if fixed != sql:
            changed.append((dialect, fixed))
    assert not changed


def test_with_before_insert_overwrite_directory() -> None:
    """A CTE read by ``SELECT *`` into a directory keeps its column order."""
    _assert_unchanged(
        *(
            (
                dialect,
                f"WITH c AS ({_QUERY})\n"
                f"INSERT OVERWRITE DIRECTORY '/x'{using}\n"
                "SELECT * FROM c;\n",
            )
            for dialect, using in (
                ("hive", ""),
                ("sparksql", " USING csv"),
                ("databricks", " USING csv"),
            )
        )
    )


def test_duckdb_copy_from_first() -> None:
    """A ``FROM``-first query passes its source's column order to the export."""
    _assert_unchanged(
        ("duckdb", f"COPY (FROM ({_QUERY})) TO 'x.csv';\n"),
        ("duckdb", f"COPY (WITH c AS ({_QUERY}) FROM c) TO 'x.csv';\n"),
    )


def test_create_external_table_as_select() -> None:
    """``CREATE EXTERNAL TABLE ... AS SELECT`` writes the query to files."""
    _assert_unchanged(
        (
            "tsql",
            "CREATE EXTERNAL TABLE x WITH (LOCATION='/p', DATA_SOURCE=d, "
            f"FILE_FORMAT=f) AS {_QUERY};\n",
        ),
        (
            "redshift",
            "CREATE EXTERNAL TABLE s.x STORED AS PARQUET LOCATION 's3://b' "
            f"AS {_QUERY};\n",
        ),
    )
