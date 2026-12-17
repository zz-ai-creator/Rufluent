//! Name and palette rules adapted from @fluentui/react-avatar. See licenses/microsoft-fluentui.txt.
//! Pass the returned initials and palette name to RAvatar. No GUI dependencies.
pub const COLORS: [&str; 30] = [
    "dark-red",
    "cranberry",
    "red",
    "pumpkin",
    "peach",
    "marigold",
    "gold",
    "brass",
    "brown",
    "forest",
    "seafoam",
    "dark-green",
    "light-teal",
    "teal",
    "steel",
    "blue",
    "royal-blue",
    "cornflower",
    "navy",
    "lavender",
    "purple",
    "grape",
    "lilac",
    "pink",
    "magenta",
    "plum",
    "beige",
    "mink",
    "platinum",
    "anchor",
];

pub fn colorful(id: &str) -> &'static str {
    COLORS[color_index(id)]
}

pub fn color_index(id: &str) -> usize {
    let hash = id.encode_utf16().enumerate().fold(0usize, |hash, (i, c)| {
        let shift = i % 8;
        hash ^ (((c as usize) << shift) + ((c as usize) >> (8 - shift)))
    });
    hash % COLORS.len()
}

pub fn initials(name: &str, size: u16, rtl: bool) -> String {
    let mut clean = String::new();
    let mut rest = name;
    let mut unmatched = false;
    while let Some(c) = rest.chars().next() {
        rest = &rest[c.len_utf8()..];
        if !unmatched && matches!(c, '(' | '{' | '[') {
            if let Some(i) = rest.find([')', '}', ']']) {
                rest = &rest[i + 1..];
                continue;
            }
            unmatched = true;
        }
        if !matches!(c as u32,0..=31 | 33..=47 | 58..=64 | 91..=96 | 123..=191 | 0x250..=0x36f | 0xe000..=0xffff)
        {
            clean.push(c);
        }
    }
    let words: Vec<_> = clean.split_whitespace().collect();
    let Some(first) = words.first().and_then(|n| n.chars().next()) else {
        return String::new();
    };
    if matches!(first as u32,0x600..=0x6ff|0x750..=0x77f|0x8a0..=0x8ff|0x1100..=0x11ff|0x3130..=0x318f|0xa960..=0xa97f|0xac00..=0xd7af|0xd7b0..=0xd7ff|0x3040..=0x30ff|0x3400..=0x4dbf|0x4e00..=0x9fff|0xf900..=0xfaff)
    {
        return String::new();
    }
    if first.is_ascii_digit() {
        // Only the subscriber number may contain internal spaces. Keep the
        // extension marker and the extension digits intact.
        let tail = clean
            .trim()
            .trim_start_matches(|c: char| c.is_ascii_digit() || c.is_whitespace());
        let extension = tail.strip_prefix(['x', 'X']).or_else(|| {
            tail.get(..3)
                .filter(|s| s.eq_ignore_ascii_case("ext"))
                .map(|_| &tail[3..])
        });
        if (tail.is_empty() && clean.bytes().filter(u8::is_ascii_digit).take(2).count() == 2)
            || extension.is_some_and(|digits| {
                let digits = digits.trim_start();
                !digits.is_empty() && digits.bytes().all(|c| c.is_ascii_digit())
            })
        {
            return String::new();
        }
    }
    let mut result = first.to_uppercase().to_string();
    if size > 16 && matches!(words.len(), 2 | 3) {
        result.extend(words.last().unwrap().chars().next().unwrap().to_uppercase());
    }
    if rtl && result.chars().count() > 1 {
        result
            .chars()
            .take(2)
            .collect::<Vec<_>>()
            .into_iter()
            .rev()
            .collect()
    } else {
        result
    }
}

/// Connect the re-exported RAvatarDefaults global before the first window render.
#[macro_export]
macro_rules! install_avatar_defaults {
    ($defaults:expr) => {{
        let defaults = $defaults;
        defaults.on_color_slot(|id| $crate::avatar::color_index(id.as_str()) as i32 + 1);
        defaults.on_initials(|name, size, rtl| {
            $crate::avatar::initials(name.as_str(), size.clamp(0, u16::MAX as i32) as u16, rtl)
                .into()
        });
    }};
}

#[cfg(test)]
mod tests {
    use super::initials;

    #[test]
    fn phone_extension_requires_contiguous_digits() {
        for phone in ["123", "1 2 ext 345", "1 X 2"] {
            assert_eq!(initials(phone, 32, false), "");
        }
        for label in ["1 ext 3 4", "1 e xt 7"] {
            assert_eq!(initials(label, 32, false), "1");
        }
        assert_eq!(initials("1x2 3", 32, false), "13");
    }
}
