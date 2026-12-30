//! Name handling adapted from @fluentui/react-avatar (see licenses/react-avatar.txt).

fn phone(name: &str) -> bool {
    let compact = name.replace(' ', "").to_ascii_lowercase();
    let digits = |s: &str| !s.is_empty() && s.bytes().all(|b| b.is_ascii_digit());
    (compact.len() >= 2 && digits(&compact))
        || ["ext", "x"].iter().any(|sep| {
            compact
                .split_once(sep)
                .is_some_and(|(a, b)| digits(a) && digits(b))
        })
}

/// Derive Fluent initials. An empty result requests the fallback icon.
pub fn initials(name: &str, rtl: bool, first_only: bool) -> String {
    let mut cleaned = String::new();
    // Only a closed annotation is removed. Keep words after an unmatched opener.
    let mut enclosure = None;
    for c in name.chars() {
        if matches!(c, '(' | '[' | '{') {
            enclosure.get_or_insert(cleaned.len());
        } else if matches!(c, ')' | ']' | '}') {
            if let Some(start) = enclosure.take() {
                cleaned.truncate(start);
            }
        } else if !matches!(c as u32, 0..=31 | 33..=47 | 58..=64 | 91..=96 | 123..=191
            | 0x250..=0x36f | 0xe000..=0xffff)
        {
            cleaned.push(c);
        }
    }
    let mut words = cleaned.split_whitespace();
    let Some(first) = words.next().and_then(|s| s.chars().next()) else {
        return String::new();
    };
    if matches!(first as u32, 0x600..=0x6ff | 0x750..=0x77f | 0x8a0..=0x8ff
        | 0x1100..=0x11ff | 0x3130..=0x318f | 0xa960..=0xa97f | 0xac00..=0xd7af
        | 0xd7b0..=0xd7ff | 0x3040..=0x30ff | 0x3400..=0x4dbf | 0x4e00..=0x9fff
        | 0xf900..=0xfaff)
        || (first.is_ascii_digit() && phone(&cleaned))
    {
        return String::new();
    }
    let mut result = first.to_uppercase().collect::<String>();
    if !first_only {
        let second = words.next();
        let third = words.next();
        if words.next().is_none()
            && let Some(last) = third.or(second).and_then(|word| word.chars().next())
        {
            result.extend(last.to_uppercase());
        }
    }
    if rtl && result.chars().count() > 1 {
        return result
            .chars()
            .take(2)
            .collect::<Vec<_>>()
            .into_iter()
            .rev()
            .collect();
    }
    result
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn names() {
        for (source, expected) in [
            ("Ada (team) Lovelace", "AL"),
            ("Mary  Ann Smith", "MS"),
            ("a b c d", "A"),
            ("Kim [contractor", "KC"),
            ("+1 555-1234 ext 5", ""),
            ("42", ""),
            ("7", "7"),
            ("张伟", ""),
            ("𠀀华 Lee", "𠀀L"),
            ("Éva", "É"),
            ("", ""),
            ("山田 太郎", ""),
            ("نور", ""),
        ] {
            assert_eq!(initials(source, false, false), expected, "{source}");
        }
        assert_eq!(initials("Ada Lovelace", true, false), "LA");
        assert_eq!(initials("Ada Lovelace", false, true), "A");
    }
}
