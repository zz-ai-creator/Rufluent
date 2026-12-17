//! Include next to the Slint-generated RTextEditing and RLimitedEdit types.
use super::{RLimitedEdit, RTextEditing};
#[allow(dead_code)]
#[path = "limits.rs"]
mod limits;
#[cfg(windows)]
#[allow(dead_code, unused_imports)]
#[path = "words.rs"]
mod words;

pub fn install(edit: RTextEditing<'_>) {
    edit.on_utf16_length(|text| limits::utf16_length(&text));
    edit.on_limit_edit(|previous, next, caret, limit, start| {
        match limits::limit_edit(&previous, &next, caret, limit, start) {
            Some((text, caret)) => RLimitedEdit {
                clipped: true,
                text: text.into(),
                caret,
            },
            None => RLimitedEdit {
                clipped: false,
                text: next,
                caret,
            },
        }
    });
    edit.on_commit_advance(|value, caret, source| limits::commit_advance(&value, caret, &source));
    #[cfg(windows)]
    {
        edit.on_emoji_backspace(|value, caret| words::emoji_backspace(&value, caret));
        edit.on_opposite_run(|s, rtl, start, end| words::opposite_run(&s, rtl, start, end));
        edit.on_grapheme_span(|s, caret, forward| words::grapheme_span(&s, caret, forward));
    }
}
