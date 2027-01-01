"""Tests for LT05 on lines inside Jinja blocks which don't render."""

import pytest

from sqlfluff.core import FluffConfig, Linter

LONG = "a" * 30


def _lint(sql, fix=False, extra_config=""):
    config = FluffConfig.from_string(
        "[sqlfluff]\ndialect = ansi\nrules = LT05\nmax_line_length = 20\n"
        + extra_config
    )
    return Linter(config=config).lint_string(sql, fix=fix)


@pytest.mark.parametrize("fix", [False, True])
@pytest.mark.parametrize(
    "sql,line_no",
    [
        # Neither variant renders the macro body.
        (f"{{% macro m() %}}\n{LONG}\n{{% endmacro %}}\nSELECT 1\n", 2),
        # One variant renders the branch and one doesn't.
        (f"SELECT 1\n{{% if False %}}\n    , {LONG}\n{{% endif %}}\n", 3),
        (f"{{% if True %}}\nSELECT 1\n{{% else %}}\n{LONG}\n{{% endif %}}\n", 4),
    ],
)
def test_lt05_unrendered_line_reported_once(sql, line_no, fix):
    """A line is reported once, even with several variants."""
    linted = _lint(sql, fix=fix)
    assert [v.line_no for v in linted.violations] == [line_no]


@pytest.mark.parametrize(
    "noqa",
    ["-- noqa", "-- noqa: LT05", "-- x -- noqa: LT05", "'--' -- noqa: LT05"],
)
def test_lt05_unrendered_noqa(noqa):
    """A noqa comment applies to a line in an unrendered block."""
    sql = f"{{% macro m() %}}\n{LONG} {noqa}\n{LONG}\n{{% endmacro %}}\nSELECT 1\n"
    assert [v.line_no for v in _lint(sql).violations] == [3]


def test_lt05_unrendered_noqa_range():
    """Range directives apply to lines in unrendered blocks too."""
    sql = (
        "{% macro m() %}\n-- noqa: disable=LT05\n"
        f"{LONG}\n-- noqa: enable=LT05\n{LONG}\n{{% endmacro %}}\nSELECT 1\n"
    )
    assert [v.line_no for v in _lint(sql).violations] == [5]


def test_lt05_unrendered_noqa_does_not_leak():
    """A range directive in an unrendered block leaves rendered lines alone."""
    sql = f"{{% macro m() %}}\n-- noqa: disable=all\n{{% endmacro %}}\n-- {LONG}\n"
    assert [v.line_no for v in _lint(sql).violations] == [4]


def test_lt05_rendered_noqa_range_covers_unrendered():
    """A range directive in rendered code covers unrendered lines."""
    sql = f"-- noqa: disable=LT05\n{{% macro m() %}}\n{LONG}\n{{% endmacro %}}\n"
    assert _lint(sql).violations == []


def test_lt05_unrendered_malformed_noqa():
    """A malformed noqa in an unrendered block is reported."""
    sql = f"{{% macro m() %}}\n{LONG} -- noqa LT05\n{{% endmacro %}}\nSELECT 1\n"
    violations = [(v.rule_code(), v.line_no) for v in _lint(sql).violations]
    assert violations == [("PRS", 2), ("LT05", 2)]


def test_lt05_unrendered_disabled_noqa():
    """With noqa disabled the line is reported."""
    sql = f"{{% macro m() %}}\n{LONG} -- noqa\n{{% endmacro %}}\nSELECT 1\n"
    linted = _lint(sql, extra_config="disable_noqa = True\n")
    assert [v.line_no for v in linted.violations] == [2]


@pytest.mark.parametrize(
    "sql",
    [
        f"{{% for x in [] %}}\n{LONG}\n{{% endfor %}}\nSELECT 1\n",
        f"{{% macro m() %}}\n{LONG}\n{{% endmacro %}}\nSELECT 1\n",
    ],
)
def test_lt05_unrendered_fix_leaves_lines(sql):
    """Fixing doesn't change lines in a block which doesn't render."""
    assert _lint(sql, fix=True).fix_string()[0] == sql


@pytest.mark.parametrize(
    "line,reported",
    [
        # A later line of a block comment carries the directive.
        (f"{LONG} /* x\nnoqa: LT05 */", [2]),
        (f"/* x\nnoqa: LT05,{LONG} */", []),
        # Neither a string nor a template comment is a SQL comment.
        (f"{LONG} '/* noqa */'", [2]),
        (f"{LONG} {{# -- noqa #}}", [2]),
    ],
)
def test_lt05_unrendered_noqa_comments(line, reported):
    """Comments are found in unrendered lines as the dialect lexes them."""
    sql = f"{{% macro m() %}}\n{line}\n{{% endmacro %}}\nSELECT 1\n"
    assert [v.line_no for v in _lint(sql).violations] == reported


def test_lt05_partly_rendered_line_is_left_to_the_rule():
    """A line which also has rendered code isn't measured as plain text."""
    sql = (
        "CREATE TABLE t (\n    a int\n{% for x in [] %}\n    x\n{% endfor %} "
        f"COMMENT '{LONG}'\n)\n"
    )
    config = "[sqlfluff:rules:layout.long_lines]\nignore_comment_clauses = True\n"
    assert _lint(sql, extra_config=config).violations == []


def test_lt05_tag_line_in_macro_reported_once():
    """A line with a tag which the rule already reports isn't reported twice."""
    sql = (
        f"{{% macro m() %}}\n    {{% if x %}} {LONG}\n    {{% endif %}}\n"
        "{% endmacro %}\nSELECT 1\n"
    )
    assert [v.line_no for v in _lint(sql).violations] == [2]
