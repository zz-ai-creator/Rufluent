#[path = "../../host/table_selection.rs"]
mod table_selection;
use std::io::{self, BufRead};
use table_selection::{Action, Mode, TableSelection as SelectionModel};
slint::slint! {
    #[edition="1.19"]
    import { RDataGridContextProvider } from "../../base/data-grid.slint";
    export component Probe inherits Window {
        in property <bool> radio;
        in property <int> total;
        in property <int> count;
        in property <bool> first;
        grid:= RDataGridContextProvider {
            selection:root.radio ? single : multiple;
            selectable-count:root.total; selected-count:root.count; first-selected-present:root.first;
        }
        out property <bool> all: grid.all-selected;
        out property <bool> some: grid.some-selected;
        out property <bool> mixed: grid.mixed;
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let ui = Probe::new()?;
    let mut state = SelectionModel::new(Mode::Multiple);
    for line in io::stdin().lock().lines() {
        let line = line?;
        let mut fields = line.split('|');
        let mode = fields.next().unwrap();
        let control = fields.next().unwrap();
        let rows = fields.next().unwrap().split(',').filter(|s| !s.is_empty());
        let initial = fields.next().unwrap();
        let command = fields.next().unwrap();
        let key = fields.next().unwrap();
        let mut event = String::from("-");
        let single = mode == "single";
        if command == "mount" {
            state = SelectionModel::new(if single { Mode::Single } else { Mode::Multiple });
        }
        state.set_rows(rows);
        if command == "mount" || command == "replace" {
            state.set_selected(initial.split(',').filter(|s| !s.is_empty()));
        } else if command != "rows" {
            let action = match command {
                "toggle" => Action::Toggle(key),
                "select" => Action::Select(key),
                "deselect" => Action::Deselect(key),
                "clear" => Action::Clear,
                "all" => Action::ToggleAll,
                _ => panic!("Unknown action"),
            };
            if control == "local" {
                if let Some(ids) = state.apply(action) {
                    event = ids.join(",");
                }
            } else if let Some(ids) = state.propose(action) {
                event = ids.join(",");
                if control == "accept" {
                    state.set_selected(ids.iter().map(String::as_str));
                }
            }
        }
        assert_eq!(state.selected_indices().count(), state.selected_count());
        ui.set_radio(single);
        ui.set_total(state.selectable_count() as i32);
        ui.set_count(state.selected_count() as i32);
        ui.set_first(state.first_selected_present());
        let flags = ["A", "B", "C", "D", "旧"]
            .map(|id| if state.contains(id) { "1" } else { "0" })
            .join("");
        println!(
            "{}|{}|{}|{}|{}|{}",
            state.selected().join(","),
            event,
            ui.get_all(),
            ui.get_some(),
            ui.get_mixed(),
            flags
        );
    }
    Ok(())
}
