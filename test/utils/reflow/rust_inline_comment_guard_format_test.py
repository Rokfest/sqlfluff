"""The Rust inline comment guard must be laid out as `rustfmt` lays it out."""

from pathlib import Path

REINDENT_RS = (
    Path(__file__).parents[3]
    / "sqlfluffrs"
    / "sqlfluffrs_rules"
    / "src"
    / "reflow"
    / "reindent.rs"
)


def test_inline_comment_guard_is_rustfmt_formatted():
    """The CI `rust-lint` job rejects the split `if i` / `.checked_sub(1)` form."""
    source = REINDENT_RS.read_text(encoding="utf-8")
    assert "fn convert_newlines_to_spaces(" in source
    assert "if i\n            .checked_sub(1)" not in source
