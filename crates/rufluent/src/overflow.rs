//! Partition an ordered strip from measured border boxes, in CSS pixels.

use std::collections::HashMap;

#[derive(Debug, Clone)]
pub struct OverflowItem {
    pub id: String,
    pub group: Option<String>,
    pub size: u32,
    pub priority: i32,
    pub pinned: bool,
}

#[derive(Debug, Default)]
pub struct OverflowLayout {
    pub capacity: u32,
    pub menu_size: u32,
    pub padding: u32,
    pub minimum_visible: usize,
    pub hide_from_start: bool,
}

/// Return hidden item identifiers in source order. Divider widths count only
/// while the corresponding group contains at least one visible item.
pub fn hidden_items(
    items: &[OverflowItem],
    dividers: &HashMap<String, u32>,
    layout: &OverflowLayout,
) -> Vec<String> {
    let mut remaining = HashMap::<&str, usize>::new();
    let mut used = 0u64;
    for item in items {
        used += u64::from(item.size);
        if let Some(group) = item.group.as_deref() {
            let count = remaining.entry(group).or_default();
            if *count == 0 {
                used += u64::from(dividers.get(group).copied().unwrap_or(0));
            }
            *count += 1;
        }
    }
    let space = u64::from(layout.capacity.saturating_sub(layout.padding));
    if used <= space {
        return Vec::new();
    }
    let mut order: Vec<_> = (0..items.len()).filter(|&i| !items[i].pinned).collect();
    order.sort_unstable_by_key(|&i| {
        let rank = if layout.hide_from_start {
            i
        } else {
            items.len() - i
        };
        (items[i].priority, rank)
    });
    let mut hidden = vec![false; items.len()];
    for i in order
        .into_iter()
        .take(items.len().saturating_sub(layout.minimum_visible))
    {
        let item = &items[i];
        used -= u64::from(item.size);
        hidden[i] = true;
        if let Some(group) = item.group.as_deref() {
            let count = remaining.get_mut(group).expect("counted group");
            *count -= 1;
            if *count == 0 {
                used -= u64::from(dividers.get(group).copied().unwrap_or(0));
            }
        }
        if used + u64::from(layout.menu_size) <= space {
            break;
        }
    }
    items
        .iter()
        .zip(hidden)
        .filter(|(_, hide)| *hide)
        .map(|(item, _)| item.id.clone())
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn strip() -> Vec<OverflowItem> {
        ["Save", "Edit", "Copy", "Undo", "Redo"]
            .into_iter()
            .enumerate()
            .map(|(i, id)| OverflowItem {
                id: id.into(),
                group: (i >= 3).then(|| "history".into()),
                size: 96,
                priority: i32::from(id == "Undo"),
                pinned: id == "Save",
            })
            .collect()
    }

    #[test]
    fn measured_layout_in_both_directions() {
        let mut items = strip();
        let d = HashMap::from([("history".into(), 12)]);
        let mut l = OverflowLayout {
            capacity: 502,
            menu_size: 96,
            padding: 10,
            minimum_visible: 1,
            hide_from_start: false,
        };
        assert!(hidden_items(&items, &d, &l).is_empty());
        l.capacity = 420;
        assert_eq!(hidden_items(&items, &d, &l), ["Copy", "Redo"]);
        items.swap(1, 2);
        assert_eq!(hidden_items(&items, &d, &l), ["Edit", "Redo"]);
        l.hide_from_start = true;
        assert_eq!(hidden_items(&items, &d, &l), ["Copy", "Edit"]);
        for width in [300, 200, 130] {
            l.capacity = width;
            assert_eq!(
                hidden_items(&items, &d, &l),
                ["Copy", "Edit", "Undo", "Redo"]
            );
        }
    }

    #[test]
    fn divider_disappears_with_last_member() {
        let mut items = strip();
        items.truncate(4);
        items[3].priority = -1;
        let d = HashMap::from([("history".into(), 12)]);
        let mut l = OverflowLayout {
            capacity: 328,
            menu_size: 40,
            ..Default::default()
        };
        assert_eq!(hidden_items(&items, &d, &l), ["Undo"]);
        l.capacity = 0;
        l.minimum_visible = 3;
        assert_eq!(hidden_items(&items, &d, &l), ["Undo"]);
        l.minimum_visible = 0;
        items[3].pinned = true;
        assert_eq!(hidden_items(&items, &d, &l), ["Edit", "Copy"]);
        assert!(hidden_items(&[], &d, &l).is_empty());
    }
}
