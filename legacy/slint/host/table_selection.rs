//! Ordered, stable-ID table selection. Keep this outside recycled Slint rows.
use std::collections::{HashMap, HashSet};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Mode {
    Single,
    Multiple,
}

#[derive(Clone, Copy, Debug)]
pub enum Action<'a> {
    Select(&'a str),
    Deselect(&'a str),
    Toggle(&'a str),
    ToggleAll,
    Clear,
}

#[derive(Clone, Debug, Default)]
struct Ids {
    order: Vec<String>,
    members: HashSet<String>,
}

impl Ids {
    fn insert(&mut self, key: &str) {
        if self.members.insert(key.to_owned()) {
            self.order.push(key.to_owned());
        }
    }
    fn remove(&mut self, key: &str) {
        if self.members.remove(key) {
            self.order.retain(|s| s != key);
        }
    }
    fn collect<'a>(keys: impl IntoIterator<Item = &'a str>) -> Self {
        let mut ids = Self::default();
        for key in keys {
            ids.insert(key);
        }
        ids
    }
}

#[derive(Clone, Debug, Default)]
struct RowIndex {
    order: Vec<String>,
    positions: HashMap<String, usize>,
}

#[derive(Clone, Debug)]
pub struct TableSelection {
    mode: Mode,
    rows: RowIndex,
    selected: Ids,
    count: usize,
}

impl TableSelection {
    pub fn new(mode: Mode) -> Self {
        Self {
            mode,
            rows: RowIndex::default(),
            selected: Ids::default(),
            count: 0,
        }
    }

    /// Supply all selectable IDs, including offscreen rows. Removing a row
    /// does not discard its selection or alter the order of selected keys.
    pub fn set_rows<'a>(&mut self, rows: impl IntoIterator<Item = &'a str>) {
        self.set_indexed_rows(rows.into_iter().enumerate());
    }

    /// Keep physical model indices when nonselectable rows are omitted.
    pub fn set_indexed_rows<'a>(&mut self, rows: impl IntoIterator<Item = (usize, &'a str)>) {
        self.rows = RowIndex::default();
        for (index, id) in rows {
            if !self.rows.positions.contains_key(id) {
                self.rows.positions.insert(id.to_owned(), index);
                self.rows.order.push(id.to_owned());
            }
        }
        self.recount();
    }

    /// Set defaults once, or accept a controlled value from the host.
    pub fn set_selected<'a>(&mut self, selected: impl IntoIterator<Item = &'a str>) {
        self.selected = Ids::collect(selected);
        self.recount();
    }

    fn recount(&mut self) {
        self.count = self
            .selected
            .members
            .iter()
            .filter(|id| self.rows.positions.contains_key(*id))
            .count();
    }

    pub fn selected(&self) -> &[String] {
        &self.selected.order
    }
    pub fn contains(&self, key: &str) -> bool {
        self.selected.members.contains(key)
    }
    /// Model indices for RVirtualDataGrid's offscreen accessibility nodes.
    /// Rebuild on row order or selection changes, never on viewport changes.
    pub fn selected_indices(&self) -> impl Iterator<Item = usize> {
        let mut result = Vec::with_capacity(self.count);
        if self.selected.order.len() < self.rows.order.len() / 4 {
            // Sparse selections should not scan every row after each click.
            result.extend(
                self.selected
                    .order
                    .iter()
                    .filter_map(|id| self.rows.positions.get(id).copied()),
            );
            result.sort_unstable();
        } else {
            result.extend(
                self.rows
                    .order
                    .iter()
                    .filter(|key| self.contains(key))
                    .map(|key| self.rows.positions[key]),
            );
        }
        result.into_iter()
    }
    pub fn selected_count(&self) -> usize {
        self.count
    }
    pub fn selectable_count(&self) -> usize {
        self.rows.order.len()
    }
    pub fn first_selected_present(&self) -> bool {
        self.selected
            .order
            .first()
            .is_some_and(|id| self.rows.positions.contains_key(id))
    }

    /// Return the proposed selection in callback order without committing it.
    /// A single-select grid has no toggle-all event.
    pub fn propose(&self, action: Action<'_>) -> Option<Vec<String>> {
        let mut next = self.selected.clone();
        let mut count = self.count;
        Self::update(self.mode, &self.rows, &mut next, &mut count, action)?;
        Some(next.order)
    }

    /// Apply an uncontrolled action in place. Repeated selections still emit a payload.
    pub fn apply(&mut self, action: Action<'_>) -> Option<&[String]> {
        Self::update(
            self.mode,
            &self.rows,
            &mut self.selected,
            &mut self.count,
            action,
        )?;
        Some(self.selected())
    }

    fn update(
        mode: Mode,
        rows: &RowIndex,
        selected: &mut Ids,
        count: &mut usize,
        action: Action<'_>,
    ) -> Option<()> {
        use Action::*;
        if mode == Mode::Single {
            if matches!(action, ToggleAll) {
                return None;
            }
            *selected = Ids::default();
            *count = 0;
        }
        let action = match action {
            Toggle(key) if selected.members.contains(key) => Deselect(key),
            Toggle(key) => Select(key),
            ToggleAll if *count == rows.order.len() => Clear,
            other => other,
        };
        match action {
            Select(key) => {
                if !selected.members.contains(key) {
                    selected.insert(key);
                    *count += usize::from(rows.positions.contains_key(key));
                }
            }
            Deselect(key) => {
                if selected.members.contains(key) {
                    selected.remove(key);
                    *count -= usize::from(rows.positions.contains_key(key));
                }
            }
            ToggleAll => {
                for key in &rows.order {
                    selected.insert(key);
                }
                *count = rows.order.len();
            }
            Clear => {
                *selected = Ids::default();
                *count = 0;
            }
            Toggle(_) => unreachable!(),
        }
        Some(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sparse_reorder_and_filter() {
        let ids = (0..100_000).map(|n| n.to_string()).collect::<Vec<_>>();
        let mut model = TableSelection::new(Mode::Multiple);
        model.set_selected(["99999", "2", "50000", "removed"]);
        model.set_rows(ids.iter().map(String::as_str));
        assert_eq!(
            model.selected_indices().collect::<Vec<_>>(),
            [2, 50000, 99999]
        );
        model.set_indexed_rows(
            ids.iter()
                .rev()
                .enumerate()
                .filter(|(i, _)| *i != 49999)
                .map(|(i, id)| (i, id.as_str())),
        );
        assert_eq!(model.selected_indices().collect::<Vec<_>>(), [0, 99997]);
        assert_eq!(model.selected_count(), 2);
        assert_eq!(model.selected(), ["99999", "2", "50000", "removed"]);
    }

    #[test]
    fn dense_selection_preserves_gaps() {
        let mut model = TableSelection::new(Mode::Multiple);
        model.set_indexed_rows([(1, "A"), (4, "C"), (7, "D")]);
        model.apply(Action::ToggleAll);
        assert_eq!(model.selected_indices().collect::<Vec<_>>(), [1, 4, 7]);
        model.apply(Action::Deselect("C"));
        assert_eq!(model.selected_indices().collect::<Vec<_>>(), [1, 7]);
    }
}
