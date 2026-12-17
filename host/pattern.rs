//! HTML input pattern validation for application-supplied expressions.
use regress::Regex;

#[derive(Default)]
pub struct PatternValidator {
    last: Option<(String, Option<Regex>)>,
}

impl PatternValidator {
    /// Invalid patterns impose no constraint. Empty values are handled by required.
    pub fn mismatch(&mut self, pattern: &str, value: &str) -> bool {
        if value.is_empty() {
            return false;
        }
        if self.last.as_ref().map(|entry| entry.0.as_str()) != Some(pattern) {
            // regress exposes Unicode escape validation separately from Unicode sets.
            let regex = Regex::with_flags(pattern, "uv")
                .and_then(|_| Regex::with_flags(&format!("^(?:{pattern})$"), "uv"))
                .ok();
            self.last = Some((pattern.to_owned(), regex));
        }
        self.last
            .as_ref()
            .and_then(|entry| entry.1.as_ref())
            .is_some_and(|regex| regex.find(value).is_none())
    }
}

#[cfg(test)]
mod tests {
    use super::PatternValidator;

    #[test]
    fn full_value_and_unicode_sets() {
        let mut validator = PatternValidator::default();
        for (pattern, value, mismatch) in [
            ("[A-Z]{2}", "AB", false),
            ("[A-Z]{2}", "ABX", true),
            ("a|b", "ab", true),
            ("", "a", true),
            ("[", "a", false),
            (r"\8", "a", false),
            (r"\q", "a", false),
            (r"(.)\1", "🙂🙂", false),
            (r"(.)\1", "🙂中", true),
            (r"[\q{ab|CD|中}]", "CD", false),
            (r"[\q{ab|CD|中}]", "a", true),
            ("[0-9]+", "", false),
            (r"\p{Letter}+", "中文", false),
            (r"[\p{Letter}&&\p{ASCII}]+", "中", true),
            (r"[\p{Letter}&&\p{ASCII}]+", "a", false),
            (".", "🙂", false),
            (".", "🙂🙂", true),
        ] {
            assert_eq!(
                validator.mismatch(pattern, value),
                mismatch,
                "{pattern} {value}"
            );
        }
    }
}
