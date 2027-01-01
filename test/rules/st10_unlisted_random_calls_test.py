"""ST10 must skip every vendor-documented random call (#19)."""

from sqlfluff import lint


def _st10_codes(sql, dialect):
    return [v["code"] for v in lint(sql, dialect=dialect, rules=["ST10"])]


def test_st10_skips_postgres_random_normal():
    """https://www.postgresql.org/docs/current/functions-math.html ."""
    assert _st10_codes("SELECT random_normal() = random_normal();\n", "postgres") == []


def test_st10_skips_starrocks_uuid():
    """https://docs.starrocks.io/docs/sql-reference/sql-functions/utility-functions/uuid/ ."""
    assert _st10_codes("SELECT uuid() = uuid();\n", "starrocks") == []


def test_st10_skips_doris_uuid():
    """https://doris.apache.org/docs/3.x/sql-manual/sql-functions/scalar-functions/string-functions/uuid/ ."""
    assert _st10_codes("SELECT uuid() = uuid();\n", "doris") == []
