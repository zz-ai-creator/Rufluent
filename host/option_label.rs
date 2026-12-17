/// Convert HTML option child text to a SelectOption label before building the model.
/// Do not apply to the value or to an explicit label attribute.
pub fn option_label(text: &str) -> String {
    text.split_ascii_whitespace().collect::<Vec<_>>().join(" ")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_html_spaces_collapse() {
        assert_eq!(option_label(" \tBlue\r\n  Sky\u{c} "), "Blue Sky");
        assert_eq!(option_label("\t\r \n"), "");
        assert_eq!(
            option_label(" \u{a0}中文\u{b} A\u{3000} "),
            "\u{a0}中文\u{b} A\u{3000}"
        );
    }
}
