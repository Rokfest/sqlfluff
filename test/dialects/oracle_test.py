"""Oracle dialect specific lexer and parser rejection tests.

Verifies that duplicate attributes and mutually-exclusive pairs in Oracle
physical-attribute segments are rejected at parse time (AnySetOf semantics).

Positive/valid-SQL cases belong in the SQL/YAML parse fixtures under
test/fixtures/dialects/oracle/ per project convention.
"""

import pytest

from sqlfluff.core import Linter
from sqlfluff.core.parser import PyLexer


def _violations(sql: str) -> list:
    """Return all parse errors, including unparsable nodes anywhere in the tree.

    Top-level parse failures surface in parsed.violations, but content that
    cannot be matched inside a Bracketed clause is silently wrapped in an
    unparsable tree node without raising a SQLParseError. We collect both so
    that rejection tests for STORAGE(...) sub-parameters work correctly.
    """
    parsed = Linter(dialect="oracle").parse_string(sql)
    violations: list = list(parsed.violations)
    if parsed.tree:
        violations += list(parsed.tree.recursive_crawl("unparsable"))
    return violations


def test_merge_insert_requires_values_clause() -> None:
    """Oracle MERGE insert clauses cannot omit VALUES before WHERE."""
    assert _violations(
        "MERGE INTO target t USING source s ON (t.id = s.id) "
        "WHEN NOT MATCHED THEN INSERT (id) WHERE s.id > 0;"
    )


def test_merge_delete_requires_where_clause() -> None:
    """Oracle MERGE delete clauses cannot omit WHERE."""
    assert _violations(
        "MERGE INTO target t USING source s ON (t.id = s.id) "
        "WHEN MATCHED THEN UPDATE SET t.value = s.value DELETE;"
    )


# OraclePhysicalAttributesSegment - table-level attributes
@pytest.mark.parametrize(
    "sql",
    [
        # Duplicate scalar attributes
        pytest.param(
            "CREATE TABLE t (c NUMBER) PCTFREE 10 PCTFREE 20;",
            id="dup_pctfree",
        ),
        pytest.param(
            "CREATE TABLE t (c NUMBER) PCTUSED 40 PCTUSED 60;",
            id="dup_pctused",
        ),
        pytest.param(
            "CREATE TABLE t (c NUMBER) INITRANS 2 INITRANS 4;",
            id="dup_initrans",
        ),
        pytest.param(
            "CREATE TABLE t (c NUMBER) MAXTRANS 255 MAXTRANS 100;",
            id="dup_maxtrans",
        ),
        # Mutually exclusive pairs
        pytest.param(
            "CREATE TABLE t (c NUMBER) LOGGING NOLOGGING;",
            id="logging_nologging",
        ),
        pytest.param(
            "CREATE TABLE t (c NUMBER) MONITORING NOMONITORING;",
            id="monitoring_nomonitoring",
        ),
        pytest.param(
            "CREATE TABLE t (c NUMBER) ROWDEPENDENCIES NOROWDEPENDENCIES;",
            id="rowdep_norowdep",
        ),
        pytest.param(
            "CREATE TABLE t (c NUMBER) CACHE NOCACHE;",
            id="cache_nocache",
        ),
    ],
)
def test_table_physical_attrs_rejected(sql: str) -> None:
    """Duplicate or mutually-exclusive table physical attributes must produce a parse violation."""
    assert _violations(sql) != [], f"Expected violations but got none for:\n{sql}"


# StorageClauseSegment - STORAGE(...) sub-parameters
@pytest.mark.parametrize(
    "sql",
    [
        pytest.param(
            "CREATE TABLE t (c NUMBER) STORAGE (INITIAL 256K INITIAL 512K);",
            id="storage_dup_initial",
        ),
        pytest.param(
            "CREATE TABLE t (c NUMBER) STORAGE (NEXT 64K NEXT 128K);",
            id="storage_dup_next",
        ),
        pytest.param(
            "CREATE TABLE t (c NUMBER) STORAGE (MAXEXTENTS 100 MAXEXTENTS 200);",
            id="storage_dup_maxextents",
        ),
        pytest.param(
            "CREATE TABLE t (c NUMBER) STORAGE (PCTINCREASE 0 PCTINCREASE 10);",
            id="storage_dup_pctincrease",
        ),
        pytest.param(
            "CREATE TABLE t (c NUMBER) STORAGE (BUFFER_POOL DEFAULT BUFFER_POOL KEEP);",
            id="storage_dup_buffer_pool",
        ),
    ],
)
def test_storage_clause_rejected(sql: str) -> None:
    """Duplicate STORAGE sub-parameters must produce a parse violation."""
    assert _violations(sql) != [], f"Expected violations but got none for:\n{sql}"


# INMEMORY subclause AnySetOf enforcement
@pytest.mark.parametrize(
    "sql",
    [
        pytest.param(
            "CREATE TABLE t (c NUMBER) INMEMORY PRIORITY LOW PRIORITY HIGH;",
            id="inmemory_dup_priority",
        ),
    ],
)
def test_inmemory_subclauses_rejected(sql: str) -> None:
    """Duplicate INMEMORY subclauses must produce a parse violation."""
    assert _violations(sql) != [], f"Expected violations but got none for:\n{sql}"


# OracleIndexPhysicalAttributesSegment - index-level attributes
@pytest.mark.parametrize(
    "sql",
    [
        # Duplicate scalar attributes
        pytest.param(
            "CREATE INDEX i ON t (c) PCTFREE 10 PCTFREE 20;",
            id="index_dup_pctfree",
        ),
        # Mutually exclusive pairs
        pytest.param(
            "CREATE INDEX i ON t (c) LOGGING NOLOGGING;",
            id="index_logging_nologging",
        ),
        pytest.param(
            "CREATE INDEX i ON t (c) NOSORT REVERSE;",
            id="index_nosort_reverse",
        ),
        pytest.param(
            "CREATE INDEX i ON t (c) VISIBLE INVISIBLE;",
            id="index_visible_invisible",
        ),
    ],
)
def test_index_physical_attrs_rejected(sql: str) -> None:
    """Duplicate or mutually-exclusive index physical attributes must produce a parse violation."""
    assert _violations(sql) != [], f"Expected violations but got none for:\n{sql}"


_COMMAND_TYPES = ("prompt_command", "accept_command", "remark_command")


def _commands(sql: str) -> list[str]:
    """The SQL*Plus free text commands lexed from `sql`."""
    segments, _ = PyLexer(dialect="oracle").lex(sql)
    return [s.raw for s in segments if s.is_type(*_COMMAND_TYPES)]


@pytest.mark.parametrize(
    "command",
    [
        "PROMPT",
        "PROMPT it's done",
        "prompt hello (there); it's done",
        "Prompt---",
        "ACCEPT v PROMPT 'Enter; value'",
        "acc v",
        "REM it's a remark",
        "remark (unbalanced",
    ],
)
@pytest.mark.parametrize(
    "before",
    [
        "",
        "  ",
        "SELECT 1 FROM dual;\n",
        "SELECT 1 FROM dual; ",
        "SELECT 1 FROM dual\n/\n",
        "BEGIN\n  NULL;\nEND;\n/\n",
        "CREATE OR REPLACE PROCEDURE p IS BEGIN NULL; END;\n/\n",
        "SET SCAN OFF\n",
        "-- comment\n",
        "/* comment */\n",
        "PROMPT first\n",
    ],
)
def test_sqlplus_command_at_statement_start(before: str, command: str) -> None:
    """A command takes the rest of its line where a statement could start."""
    assert _commands(f"{before}{command}\r\nSELECT 1 FROM dual;")[-1] == command


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT x FROM PROMPT_LOG;",
        "SELECT acc FROM t\nWHERE x = 1;",
        "SELECT a, rem FROM t\nWHERE x = 1;",
        "SELECT a,\n    rem\nFROM t;",
        "SELECT a\n/ rem\nFROM t;",
        "UPDATE t\nSET\nacc = 1;",
        "SET ECHO OFF\nSELECT\nacc FROM t;",
        "BEGIN\n    NULL;\n    rem := 1;\n    acc := 2;\nEND;",
        "DECLARE\n    x NUMBER;\n    acc NUMBER;\nBEGIN NULL; END;",
        "CREATE OR REPLACE PACKAGE p AS\n    x NUMBER;\n    rem NUMBER;\nEND;",
        "CREATE TABLE t (\n    acc NUMBER,\n    rem NUMBER\n);",
        "WITH a AS (SELECT 1 FROM dual)\nSELECT\nrem FROM a;",
        "(\nSELECT\nrem FROM t);",
        "prompt_log.write(1);",
        # An unlexable character is code too, so `rem` doesn't start its line.
        "\u00a7 rem x",
        "WITH FUNCTION f RETURN NUMBER IS\n"
        "    x NUMBER;\n"
        "    rem NUMBER;\n"
        "BEGIN RETURN 1; END;\n"
        "SELECT f FROM dual;",
        "REMOVE_ROWS;",
    ],
)
def test_sqlplus_command_words_inside_statement(sql: str) -> None:
    """Inside a statement the command words are ordinary words."""
    assert _commands(sql) == []
