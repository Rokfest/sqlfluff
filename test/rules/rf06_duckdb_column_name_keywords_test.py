"""RF06 removes quotes from names that DuckDB takes unquoted."""

import sqlfluff


def test__rf06_duckdb_unquotes_column_name_keywords() -> None:
    """DuckDB accepts these unquoted as column and table names."""
    names = ["columns", "generated", "map", "struct", "try_cast", "tuple"]
    quoted = ", ".join(f'"{name}"' for name in names)

    fixed = sqlfluff.fix(f"SELECT {quoted} FROM t\n", dialect="duckdb", rules=["RF06"])

    assert fixed == f"SELECT {', '.join(names)} FROM t\n"
