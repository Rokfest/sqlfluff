//! Where a new statement could start. Mirrors `StatementStartTracker` in the
//! Python lexer.

use sqlfluffrs_types::matcher::{LexedElement, StatementStartRules};

#[derive(Clone, Copy, PartialEq, Eq)]
enum Open {
    Nothing,
    Statement,
    Block,
    /// The first word doesn't yet tell whether this is a block.
    Pending,
}

pub(super) struct StatementStartTracker {
    rules: &'static StatementStartRules,
    open: Open,
    line_start: bool,
    slash_pending: bool,
}

impl StatementStartTracker {
    pub(super) fn new(rules: &'static StatementStartRules) -> Self {
        Self {
            rules,
            open: Open::Nothing,
            line_start: true,
            slash_pending: false,
        }
    }

    pub(super) fn at_statement_start(&self) -> bool {
        self.open == Open::Nothing && self.line_start
    }

    pub(super) fn feed(&mut self, element: &LexedElement) {
        let non_code = element.matcher.statement_start.is_some()
            || matches!(
                element.matcher.name.as_str(),
                "whitespace" | "newline" | "inline_comment" | "block_comment"
            );
        if non_code {
            if element.raw.contains('\n') {
                if self.slash_pending {
                    self.open = Open::Nothing;
                    self.slash_pending = false;
                }
                self.line_start = true;
            }
            return;
        }

        let word = element.raw.to_uppercase();
        let word = word.as_str();
        let line_start = std::mem::replace(&mut self.line_start, false);
        self.slash_pending = word == "/" && line_start;
        if self.slash_pending {
            return;
        }
        if word == ";" {
            if self.open != Open::Block {
                self.open = Open::Nothing;
            }
            self.line_start = true;
        } else if self.open == Open::Pending {
            if self.rules.block_objects.contains(&word) {
                self.open = Open::Block;
            } else if !self.rules.object_modifiers.contains(&word) {
                self.open = Open::Statement;
            }
        } else if self.open == Open::Nothing && line_start {
            if self.rules.block_starters.contains(&word) {
                self.open = Open::Block;
            } else if word == "CREATE" || word == "WITH" {
                self.open = Open::Pending;
            } else if self.rules.sql_starters.contains(&word) {
                self.open = Open::Statement;
            }
        }
    }
}
