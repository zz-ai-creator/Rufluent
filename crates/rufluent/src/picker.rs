use ruvue_runtime::events::Modifiers;

/// Resolve the first matching registered option in list order.
pub(crate) fn selected_label(
    owner: &str,
    keys: &[String],
    rows: &[ruvue_runtime::app::WebElement],
) -> String {
    let prefix = format!("{owner}-");
    rows.iter()
        .find(|row| {
            row.id()
                .strip_prefix(&prefix)
                .is_some_and(|id| keys.iter().any(|v| v == id))
        })
        .map(|row| row.text_content())
        .unwrap_or_default()
}

/// A multiselect request toggles one value, preserving the order of the others.
/// The owner decides whether to accept the resulting selection.
pub(crate) fn toggle_option(mut values: Vec<String>, value: &str) -> Vec<String> {
    if let Some(index) = values.iter().position(|v| v == value) {
        values.remove(index);
    } else {
        values.push(value.to_owned());
    }
    values
}

/// The last typing or list-navigation key determines what Space does.
/// Closing the popup with Escape, a click or blur leaves that choice alone.
pub(crate) fn typing_change(key: &str, modifiers: Modifiers, open: bool) -> Option<bool> {
    if key != " "
        && key.encode_utf16().count() == 1
        && !modifiers.alt_key
        && !modifiers.ctrl_key
        && !modifiers.meta_key
    {
        return Some(true);
    }
    match key {
        "ArrowDown" | "ArrowUp" => Some(false),
        "Home" | "End" | "PageUp" | "PageDown" if open => Some(false),
        "Enter" if !open => Some(false),
        _ => None,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn option_toggle_preserves_selection_order() {
        let values = toggle_option(vec!["D".into(), "B".into()], "A");
        assert_eq!(values, ["D", "B", "A"]);
        assert_eq!(toggle_option(values, "B"), ["D", "A"]);
        assert!(toggle_option(vec!["A".into()], "A").is_empty());
        assert_eq!(toggle_option(vec![], "Blue"), ["Blue"]);
    }

    #[test]
    fn query_keys_use_dom_length_and_allow_shift() {
        let mut modifiers = Modifiers::default();
        for key in ["a", "茶", "é"] {
            assert_eq!(typing_change(key, modifiers, false), Some(true));
        }
        for key in ["😀", " ", "Process", "Escape", "Backspace", "Tab"] {
            assert_eq!(typing_change(key, modifiers, true), None);
        }
        modifiers.shift_key = true;
        assert_eq!(typing_change("A", modifiers, true), Some(true));
        for index in 0..3 {
            let modifier = Modifiers {
                ctrl_key: index == 0,
                alt_key: index == 1,
                meta_key: index == 2,
                ..modifiers
            };
            assert_eq!(typing_change("a", modifier, false), None);
        }
    }

    #[test]
    fn navigation_and_selection_have_distinct_space_behavior() {
        let modifiers = Modifiers::default();
        for key in ["Home", "End", "PageDown", "PageUp"] {
            assert_eq!(typing_change(key, modifiers, false), None);
            assert_eq!(typing_change(key, modifiers, true), Some(false));
        }
        assert_eq!(typing_change("Enter", modifiers, false), Some(false));
        assert_eq!(typing_change("Enter", modifiers, true), None);
        for open in [false, true] {
            for key in ["ArrowUp", "ArrowDown"] {
                assert_eq!(typing_change(key, modifiers, open), Some(false));
            }
        }
    }
}
