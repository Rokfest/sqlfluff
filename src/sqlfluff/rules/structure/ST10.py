"""Implementation of Rule ST10."""

from collections.abc import Iterator
from typing import Optional

from sqlfluff.core.parser import BaseSegment
from sqlfluff.core.rules import BaseRule, EvalResultType, LintResult, RuleContext
from sqlfluff.core.rules.crawlers import SegmentSeekerCrawler


class Rule_ST10(BaseRule):
    """Redundant constant expression.

    Including an expression that always evaluates to
    either ``TRUE`` or ``FALSE`` regardless of the input columns is
    unnecessary and makes statements harder to read and understand.

    Constant conditions are sometimes mistakes (by mistyping the column
    name intended), and sometimes the result of incorrect information that
    they are necessary in some circumstances. In the former case, they can
    sometimes result in a cartesian join if it was supposed to be a join
    condition. Given the ambiguity of intent, this rule does not suggest
    an automatic fix, and instead invites the user to resolve the problem
    manually.

    Comparisons containing a function which the dialect's vendor documents as
    returning a new random value on each call (for example ``random()`` in
    PostgreSQL or ``RAND()`` in MySQL) are skipped, including nested calls.
    Seeded calls which are repeatable are still checked, as are all other
    functions, including unknown functions.

    **Anti-pattern**

    .. code-block:: sql

        SELECT *
        FROM my_table
        -- This following WHERE clause is redundant.
        WHERE my_table.col = my_table.col

    **Best practice**

    .. code-block:: sql

        SELECT *
        FROM my_table
        -- Replace with a condition that includes meaningful logic,
        -- or remove the condition entirely.
        WHERE my_table.col > 3
    """

    name = "structure.constant_expression"
    aliases = ()
    groups: tuple[str, ...] = ("all", "structure")
    config_keywords = []
    crawl_behaviour = SegmentSeekerCrawler({"expression"})
    is_fix_compatible = False
    # Functions documented to return a new random value on each call, by dialect.
    # The value lists the argument counts for which that holds, as some forms are
    # seeded and repeatable. ``None`` means any arguments. Dialects do not
    # inherit entries. ClickHouse and Impala are deliberately absent: both document
    # that identical calls within a query return the same value.
    # https://clickhouse.com/docs/sql-reference/functions/random-functions
    # https://impala.apache.org/docs/build/html/topics/impala_math_functions.html
    _nondeterministic_functions: dict[str, dict[str, Optional[set[int]]]] = {
        # https://docs.aws.amazon.com/athena/latest/ug/functions-env3.html
        # https://trino.io/docs/current/functions/math.html#random-functions
        # https://trino.io/docs/current/functions/uuid.html
        "athena": {"RAND": None, "RANDOM": None, "UUID": None},
        # https://cloud.google.com/bigquery/docs/reference/standard-sql/mathematical_functions#rand
        # https://cloud.google.com/bigquery/docs/reference/standard-sql/utility-functions#generate_uuid
        "bigquery": {"RAND": None, "GENERATE_UUID": None},
        # https://docs.databricks.com/aws/en/sql/language-manual/functions/rand
        # https://docs.databricks.com/aws/en/sql/language-manual/functions/random
        # https://docs.databricks.com/aws/en/sql/language-manual/functions/randn
        # https://docs.databricks.com/aws/en/sql/language-manual/functions/uuid
        # https://docs.databricks.com/aws/en/sql/language-manual/functions/randstr
        # https://docs.databricks.com/aws/en/sql/language-manual/functions/uniform
        "databricks": {
            "RAND": {0},
            "RANDOM": {0},
            "RANDN": {0},
            "RANDSTR": {1},
            "UNIFORM": {2},
            "UUID": None,
        },
        # https://public.dhe.ibm.com/ps/products/db2/info/vr7/html/db2s0/sqls0481.htm
        "db2": {"RAND": {0}},
        # RANDOM(seed) is repeatable; RANDOM(a, b) is not.
        # https://doris.apache.org/docs/3.x/sql-manual/sql-functions/scalar-functions/numeric-functions/random/
        # https://doris.apache.org/docs/3.x/sql-manual/sql-functions/scalar-functions/string-functions/uuid/
        # https://doris.apache.org/docs/3.x/sql-manual/sql-functions/scalar-functions/string-functions/random_bytes/
        "doris": {
            "RAND": {0, 2},
            "RANDOM": {0, 2},
            "RANDOM_BYTES": None,
            "UUID": None,
        },
        # https://duckdb.org/docs/stable/sql/functions/numeric
        # https://duckdb.org/docs/stable/sql/functions/utility
        "duckdb": {
            "RANDOM": None,
            "GEN_RANDOM_UUID": None,
            "UUID": None,
            "UUIDV4": None,
            "UUIDV7": None,
        },
        # https://docs.exasol.com/db/latest/sql_references/functions/alphabeticallistfunctions/random.htm
        "exasol": {"RAND": None, "RANDOM": None},
        # https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/dev/table/functions/systemfunctions/
        "flink": {"RAND": {0}, "RAND_INTEGER": {1}, "UUID": None},
        # https://techdocs.broadcom.com/us/en/vmware-tanzu/data-solutions/tanzu-greenplum/7/greenplum-database/ref_guide-function-summary.html
        "greenplum": {"RANDOM": None},
        # https://hive.apache.org/docs/latest/language/languagemanual-udf/
        "hive": {"RAND": {0}},
        # https://mariadb.com/docs/server/reference/sql-functions/numeric-functions/rand
        # https://mariadb.com/docs/server/reference/sql-functions/secondary-functions/encryption-hashing-and-compression-functions/random_bytes
        # https://mariadb.com/docs/server/reference/sql-functions/secondary-functions/miscellaneous-functions/uuid_v4
        "mariadb": {"RAND": {0}, "RANDOM_BYTES": None, "UUID_V4": None},
        # https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/mathematical-functions.html#function_rand
        # https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/encryption-functions.html#function_random-bytes
        "mysql": {"RAND": {0}, "RANDOM_BYTES": None},
        # These are also written without brackets, as a qualified name.
        # https://docs.oracle.com/en/database/oracle/oracle-database/19/arpls/DBMS_RANDOM.html
        "oracle": {
            "DBMS_RANDOM.NORMAL": None,
            "DBMS_RANDOM.RANDOM": None,
            "DBMS_RANDOM.STRING": None,
            "DBMS_RANDOM.VALUE": None,
        },
        # https://www.postgresql.org/docs/current/functions-math.html#FUNCTIONS-MATH-RANDOM-TABLE
        # https://www.postgresql.org/docs/current/functions-uuid.html
        "postgres": {
            "RANDOM": None,
            "RANDOM_NORMAL": None,
            "GEN_RANDOM_UUID": None,
            "UUIDV4": None,
            "UUIDV7": None,
        },
        # https://docs.aws.amazon.com/redshift/latest/dg/r_RANDOM.html
        "redshift": {"RANDOM": None},
        # https://docs.snowflake.com/en/sql-reference/functions/random
        # https://docs.snowflake.com/en/sql-reference/functions/uuid_string
        "snowflake": {"RANDOM": {0}, "UUID_STRING": {0}},
        # https://spark.apache.org/docs/latest/api/sql/math-functions/
        # https://spark.apache.org/docs/latest/api/sql/misc-functions/
        # https://spark.apache.org/docs/latest/api/sql/string-functions/
        "sparksql": {
            "RAND": {0},
            "RANDOM": {0},
            "RANDN": {0},
            "RANDSTR": {1},
            "UNIFORM": {2},
            "UUID": None,
        },
        # https://www.sqlite.org/lang_corefunc.html#random
        "sqlite": {"RANDOM": None, "RANDOMBLOB": None},
        # https://docs.starrocks.io/docs/sql-reference/sql-functions/math-functions/rand/
        # https://docs.starrocks.io/docs/sql-reference/sql-functions/utility-functions/uuid/
        # https://docs.starrocks.io/docs/sql-reference/sql-functions/utility-functions/uuid_numeric/
        "starrocks": {"RAND": None, "RANDOM": None, "UUID": None, "UUID_NUMERIC": None},
        # https://trino.io/docs/current/functions/math.html#random-functions
        # https://trino.io/docs/current/functions/uuid.html
        "trino": {"RAND": None, "RANDOM": None, "UUID": None},
        # https://learn.microsoft.com/en-us/sql/t-sql/functions/rand-transact-sql
        # https://learn.microsoft.com/en-us/sql/t-sql/functions/crypt-gen-random-transact-sql
        "tsql": {"RAND": {0}, "CRYPT_GEN_RANDOM": None},
    }

    def _is_nondeterministic(
        self, operand: BaseSegment, functions: dict[str, Optional[set[int]]]
    ) -> bool:
        """Whether the operand contains a call which can vary on each evaluation."""
        for segment in operand.recursive_crawl("function", "column_reference"):
            if segment.is_type("column_reference"):
                # Only a qualified package member can be a call without brackets.
                name = segment.raw_normalized().upper()
                if "." in name and name in functions:
                    return True
                continue

            function_name = segment.get_child("function_name")
            if function_name is None:
                # Should be unreachable with correctly parsed tree
                continue  # pragma: no cover
            name = function_name.raw_normalized().upper()
            if name not in functions:
                continue
            argument_counts = functions[name]
            if argument_counts is None:
                return True
            brackets = next(segment.recursive_crawl("bracketed"))
            arguments = [
                child
                for child in brackets.segments
                if child.is_code and not child.is_type("start_bracket", "end_bracket")
            ]
            commas = sum(child.is_type("comma") for child in arguments)
            if (commas + 1 if arguments else 0) in argument_counts:
                return True
        return False

    def _eval(self, context: RuleContext) -> EvalResultType:
        return [lint_result for lint_result in self._eval_gen(context)]

    def _eval_gen(self, context: RuleContext) -> Iterator[LintResult]:
        assert context.segment.is_type("expression")
        subsegments = context.segment.segments
        count_subsegments = len(subsegments)
        # The following literal expressions are allowable because they're
        # often included in auto-generated code.
        # NOTE: In future this could become a configuration option.
        allowable_literal_expressions = {"1 = 1", "1 = 0"}
        nondeterministic_functions = self._nondeterministic_functions.get(
            context.dialect.name, {}
        )

        for idx, seg in enumerate(context.segment.segments):
            if seg.is_type("comparison_operator"):
                if seg.raw not in ("=", "!=", "<>"):
                    continue

                lhs_idx, lhs = next(
                    (
                        (i, subsegments[i])
                        for i in range(idx - 1, -1, -1)
                        if not subsegments[i].is_whitespace
                    ),
                    (None, None),
                )

                rhs_idx, rhs = next(
                    (
                        (i, subsegments[i])
                        for i in range(idx + 1, count_subsegments, 1)
                        if not subsegments[i].is_whitespace
                    ),
                    (None, None),
                )
                if lhs is None or rhs is None or lhs_idx is None or rhs_idx is None:
                    # Should be unreachable with correctly parsed tree
                    continue  # pragma: no cover

                if lhs.is_templated or rhs.is_templated:
                    continue

                prev_before_lhs = (
                    next(
                        (
                            subsegments[i]
                            for i in range(lhs_idx - 1, -1, -1)
                            if not subsegments[i].is_whitespace
                        ),
                        None,
                    )
                    if lhs_idx > 0
                    else None
                )

                next_after_rhs = next(
                    (
                        subsegments[i]
                        for i in range(rhs_idx + 1, count_subsegments, 1)
                        if not subsegments[i].is_whitespace
                    ),
                    None,
                )

                # We treat the pieces immediately left and right of `=` as its operands.
                # After AND or OR, that is correct (e.g. `... OR 1 = 2`).
                # After other binary operators, it is not correct (e.g. `num % 2 = 0`
                # on the left, or `flags = flags & @mask` on the right).
                if (
                    prev_before_lhs is not None
                    and prev_before_lhs.is_type("binary_operator")
                    and prev_before_lhs.raw_normalized().upper() not in ("AND", "OR")
                ):
                    continue
                if (
                    next_after_rhs is not None
                    and next_after_rhs.is_type("binary_operator")
                    and next_after_rhs.raw_normalized().upper() not in ("AND", "OR")
                ):
                    continue

                # literals need explicit handling (due to well-defined allow-list)
                if lhs.is_type("literal") and rhs.is_type("literal"):
                    expr_s = f"{lhs.raw_normalized()} {seg.raw} {rhs.raw_normalized()}"
                    if expr_s in allowable_literal_expressions:
                        # ignore based on allowlist
                        continue
                else:
                    if lhs.type != rhs.type:
                        continue
                    if lhs.raw_normalized() != rhs.raw_normalized():
                        continue
                    # Only exempt documented functions that can vary within a statement.
                    if any(
                        self._is_nondeterministic(operand, nondeterministic_functions)
                        for operand in (lhs, rhs)
                    ):
                        continue

                # attach violation to eq/ne operator in expression
                yield LintResult(seg)
