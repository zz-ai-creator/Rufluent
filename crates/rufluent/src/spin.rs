/// Use the browser's fixed/exponential notation boundaries for finite spin values.
pub(crate) fn number_text(n: f64) -> String {
    if n == 0.0 {
        "0".into()
    } else if n.abs() >= 1e21 && n.is_finite() {
        format!("{n:e}").replace('e', "e+")
    } else if n.abs() < 1e-6 {
        format!("{n:e}")
    } else {
        n.to_string()
    }
}

/// Fluent counts the fractional digits of the printed mantissa, excluding the exponent.
pub(crate) fn step_precision(step: f64) -> i32 {
    let text = number_text(step);
    let mantissa = text.split_once('e').map_or(text.as_str(), |(m, _)| m);
    mantissa
        .split_once('.')
        .map_or(0, |(_, digits)| digits.len() as i32)
}

/// Read a leading finite decimal as Fluent's spin editor does on commit
/// and when stepping from draft text. An incomplete exponent is a suffix.
pub(crate) fn parse_draft(text: &str) -> Option<f64> {
    let text =
        text.trim_start_matches(|c: char| c == '\u{feff}' || (c.is_whitespace() && c != '\u{85}'));
    let bytes = text.as_bytes();
    let mut end = usize::from(matches!(bytes.first(), Some(b'+' | b'-')));
    while bytes.get(end).is_some_and(u8::is_ascii_digit) {
        end += 1;
    }
    if bytes.get(end) == Some(&b'.') {
        end += 1;
        while bytes.get(end).is_some_and(u8::is_ascii_digit) {
            end += 1;
        }
    }
    if matches!(bytes.get(end), Some(b'e' | b'E')) {
        let mut exponent = end + 1;
        if matches!(bytes.get(exponent), Some(b'+' | b'-')) {
            exponent += 1;
        }
        if bytes.get(exponent).is_some_and(u8::is_ascii_digit) {
            end = exponent;
            while bytes.get(end).is_some_and(u8::is_ascii_digit) {
                end += 1;
            }
        }
    }
    text[..end].parse::<f64>().ok().filter(|v| v.is_finite())
}

#[cfg(test)]
mod tests {
    use super::{number_text, parse_draft, step_precision};

    #[test]
    fn exponent_boundaries() {
        for (n, display, precision) in [
            (-0.0, "0", 0),
            (1e-6, "0.000001", 6),
            (1e-7, "1e-7", 0),
            (-1.25e-7, "-1.25e-7", 2),
            (0.025, "0.025", 3),
            (1e20, "100000000000000000000", 0),
            (1e21, "1e+21", 0),
            (1.25e21, "1.25e+21", 2),
        ] {
            assert_eq!(number_text(n), display);
            assert_eq!(step_precision(n), precision);
            assert_eq!(parse_draft(display), Some(n));
        }
    }

    #[test]
    fn units_and_exponents() {
        for (text, expected) in [
            ("3.5 kg", 3.5),
            ("\u{feff}\u{a0}+.75m", 0.75),
            ("-2.E-2 cm", -0.02),
            ("4e+", 4.0),
            ("3,25", 3.0),
            ("0x10", 0.0),
            ("1.2.3", 1.2),
            ("8\u{2103}", 8.0),
        ] {
            assert_eq!(parse_draft(text), Some(expected), "{text}");
        }
    }

    #[test]
    fn invalid_or_nonfinite_drafts() {
        for text in ["", " ", "-.", "abc2", "e3", "Infinity", "1e999", "\u{85}3"] {
            assert_eq!(parse_draft(text), None, "{text}");
        }
    }
}
