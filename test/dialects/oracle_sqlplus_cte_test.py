"""A CTE name must not be taken for the start of a PL/SQL block."""

from sqlfluff.core import Linter


def test_command_after_cte_named_like_block_object() -> None:
    """The `;` closes a WITH query, so the next PROMPT is still a command."""
    linter = Linter(dialect="oracle")
    failed = []
    for name in ("type", "package", "function", "procedure"):
        sql = (
            f"WITH {name} AS (SELECT 1 FROM dual)\nSELECT * FROM {name};\nPROMPT done\n"
        )
        parsed = linter.parse_string(sql)
        assert parsed.tree is not None
        comments = [s.raw for s in parsed.tree.recursive_crawl("comment")]
        if parsed.violations or comments != ["PROMPT done"]:
            failed.append(name)
    assert failed == []
