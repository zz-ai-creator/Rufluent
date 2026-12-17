//! UTF-16 length limits for Rufluent editors with UTF-8 cursor offsets.
/// Length in browser form validation units.
pub fn utf16_length(text: &str) -> i32 {
    i32::try_from(text.encode_utf16().count()).unwrap_or(i32::MAX)
}

/// Extra UTF-8 bytes traversed when Chromium counts CRLF before normalization.
pub fn commit_advance(value: &str, caret: i32, source: &str) -> i32 {
    let Some(tail) = usize::try_from(caret).ok().and_then(|i| value.get(i..)) else {
        return 0;
    };
    let mut units = source.matches("\r\n").count();
    let mut advance = 0usize;
    for ch in tail.chars() {
        if units == 0 {
            break;
        }
        units = units.saturating_sub(ch.len_utf16());
        advance += ch.len_utf8();
    }
    i32::try_from(advance).unwrap_or(0)
}

/// Return the corrected text and caret only when a correction is needed.
pub fn limit_edit(
    previous: &str,
    next: &str,
    caret: i32,
    limit: i32,
    start: i32,
) -> Option<(String, i32)> {
    let budget = usize::try_from(limit).ok()?;
    if next.encode_utf16().count() <= budget {
        return None;
    }
    let offset = usize::try_from(caret).ok()?.min(next.len());
    let suffix = next.get(offset..)?;
    let head = next.get(..offset)?;
    let old_head = previous.strip_suffix(suffix)?;
    let mut remaining = budget.saturating_sub(suffix.encode_utf16().count());
    let mut end = 0;
    for ch in head.chars() {
        if ch.len_utf16() > remaining {
            break;
        }
        remaining -= ch.len_utf16();
        end += ch.len_utf8();
    }
    // Never trim text outside the selection, even for overlong host values.
    if previous.encode_utf16().count() > budget {
        let retained = old_head.get(..usize::try_from(start).ok()?.min(old_head.len()))?;
        if !head.starts_with(retained) {
            return None;
        }
        end = end.max(retained.len());
    }
    Some((
        format!("{}{}", &head[..end], suffix),
        i32::try_from(end).ok()?,
    ))
}

#[cfg(test)]
mod tests {
    use super::limit_edit;
    #[test]
    fn normalized_commit_caret() {
        assert_eq!(super::commit_advance("a中Z", 1, "a\r\n"), 3);
        assert_eq!(super::commit_advance("a中Z", 2, "a\r\n"), 0);
        assert_eq!(super::commit_advance("a🙂Z", 1, "\r\n\r\n"), 4);
        assert_eq!(super::commit_advance("aZ", 1, "a\n"), 0);
    }
    #[test]
    fn form_length() {
        assert_eq!(super::utf16_length("中🙂"), 3);
        assert_eq!(super::utf16_length("e\u{301}"), 2);
        assert_eq!(super::utf16_length(""), 0);
    }
    #[test]
    fn unicode_and_suffix() {
        assert_eq!(limit_edit("Z", "中🙂Z", 7, 3, 0), Some(("中Z".into(), 3)));
        assert_eq!(limit_edit("Z", "中🙂Z", 7, 4, 0), None);
        assert_eq!(limit_edit("", "A🙂中B", 9, 3, 0), Some(("A🙂".into(), 5)));
        assert_eq!(limit_edit("", "🙂", 2, 1, 0), None);
    }
    #[test]
    fn overlong_default() {
        assert_eq!(limit_edit("Z", "🙂", 4, 0, 0), Some(("".into(), 0)));
        assert_eq!(limit_edit("ABC", "AxBC", 2, 0, 1), Some(("ABC".into(), 1)));
        assert_eq!(limit_edit("ABC", "AC", 1, 0, 1), Some(("AC".into(), 1)));
    }
}
