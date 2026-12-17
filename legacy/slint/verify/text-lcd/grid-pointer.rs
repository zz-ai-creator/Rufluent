#[path = "../../host/table_selection.rs"]
#[allow(dead_code)]
mod table_selection;
use slint::Model;
use slint::{
    platform::{PointerEventButton, WindowEvent},
    ComponentHandle, LogicalPosition,
};
use std::{cell::RefCell, io::Write, rc::Rc};
use table_selection::{Action, Mode, TableSelection as SelectionModel};
slint::slint! {
    #[edition="1.19"]
    import { RFluentDataGrid } from "../../base/data-grid.slint";
    import { RVirtualDataGrid } from "../../base/virtual-grid.slint";
    import { TableRecord, TableValue } from "../../base/table.slint";
    export component Probe inherits Window {
        width:480px; height:260px;
        in property <bool> radio;
        in property <bool> reverse;
        in property <bool> recycled;
        in property <[TableRecord]> records;
        in property <int> count;
        in property <[int]> indices;
        public function scroll(index:int) { virtual.scroll-to(index); }
        out property <int> rendered:virtual.rendered-count;
        out property <int> first:virtual.first-visible;
        out property <[int]> projected:virtual.selected-indices;
        callback pick(string,bool);
        callback all(bool);
        grid:=RFluentDataGrid {
            visible:!root.recycled; x:0px;y:0px;width:480px;
            selection:root.radio ? single : multiple; rtl:root.reverse;
            columns:["Name","Owner"];rows:root.recycled ? [] : root.records;selected-count:root.count;
            select-row(id,v)=>{root.pick(id,v);}
            select-all(v)=>{root.all(v);}
        }
        virtual:=RVirtualDataGrid {
            visible:root.recycled; selected-indices:root.indices; x:0px;y:0px;width:480px;height:260px;
            selection:root.radio ? single : multiple; rtl:root.reverse;
            columns:["Name","Owner"];rows:root.records;selected-count:root.count;
            select-row(id,v)=>{root.pick(id,v);}
            select-all(v)=>{root.all(v);}
        }
        out property <[TableRecord]> bound-rows:recycled ? virtual.rows : grid.rows;
        out property <bool> full:recycled ? virtual.all-selected : grid.all-selected;
        out property <bool> mixed:recycled ? virtual.mixed : grid.mixed;
    }
}
fn refresh(ui: &Probe, state: &SelectionModel, ids: &[&str]) {
    ui.set_count(state.selected_count() as i32);
    let indices = state
        .selected_indices()
        .map(|i| i as i32)
        .collect::<Vec<_>>();
    ui.set_indices(slint::ModelRc::new(slint::VecModel::from(indices)));
    let records = ids
        .iter()
        .map(|id| TableRecord {
            id: (*id).into(),
            selected: state.contains(id),
            cells: slint::ModelRc::new(slint::VecModel::from(vec![
                TableValue {
                    text: (*id).into(),
                    ..Default::default()
                },
                TableValue {
                    text: "Mia".into(),
                    ..Default::default()
                },
            ])),
            ..Default::default()
        })
        .collect::<Vec<_>>();
    ui.set_records(slint::ModelRc::new(slint::VecModel::from(records)));
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<_> = std::env::args().collect();
    let steps = std::fs::read_to_string(&args[1])?;
    let mut output = std::fs::File::create(&args[2])?;
    let scrolling = args.get(3).is_some_and(|s| s == "--scroll");
    for recycled in [false, true] {
        if scrolling && !recycled {
            continue;
        }
        let ui = Probe::new()?;
        ui.set_recycled(recycled);
        let pending = Rc::new(RefCell::new(Vec::new()));
        let rows = pending.clone();
        ui.on_pick(move |id, v| rows.borrow_mut().push((Some(id.to_string()), v)));
        let all = pending.clone();
        ui.on_all(move |v| all.borrow_mut().push((None, v)));
        ui.show()?;
        ui.window()
            .dispatch_event(WindowEvent::WindowActiveChanged(true));
        let mut state = SelectionModel::new(Mode::Multiple);
        for line in steps.lines() {
            let mut f = line.split('|');
            let single = f.next().unwrap() == "single";
            let control = f.next().unwrap();
            ui.set_radio(single);
            ui.set_reverse(f.next().unwrap() == "rtl");
            let ids = f
                .next()
                .unwrap()
                .split(',')
                .filter(|id| !id.is_empty())
                .collect::<Vec<_>>();
            let op = f.next().unwrap();
            if op == "mount" {
                state = SelectionModel::new(if single { Mode::Single } else { Mode::Multiple });
                state.set_selected(["B"]);
            }
            if op == "mount" || op == "rows" {
                state.set_rows(ids.iter().copied());
                refresh(&ui, &state, &ids);
                if op == "mount" {
                    ui.invoke_scroll(0);
                }
            } else if op == "scroll" {
                ui.invoke_scroll(f.next().unwrap().parse()?);
            } else if op == "space" {
                ui.window()
                    .dispatch_event(WindowEvent::KeyPressed { text: " ".into() });
                ui.window()
                    .dispatch_event(WindowEvent::KeyReleased { text: " ".into() });
            } else {
                let position =
                    LogicalPosition::new(f.next().unwrap().parse()?, f.next().unwrap().parse()?);
                let button = PointerEventButton::Left;
                for event in [
                    WindowEvent::PointerMoved { position },
                    WindowEvent::PointerPressed { position, button },
                    WindowEvent::PointerReleased { position, button },
                ] {
                    ui.window().dispatch_event(event);
                }
            }
            let mut events = Vec::new();
            for (id, v) in pending.borrow_mut().drain(..) {
                let action = match id.as_deref() {
                    Some(key) if v => Action::Select(key),
                    Some(key) => Action::Deselect(key),
                    None => {
                        assert_ne!(v, ui.get_full());
                        Action::ToggleAll
                    }
                };
                if control == "local" {
                    events.push(state.apply(action).unwrap().join(","));
                } else {
                    let next = state.propose(action).unwrap();
                    events.push(next.join(","));
                    if control == "accept" {
                        state.set_selected(next.iter().map(String::as_str));
                    }
                }
                refresh(&ui, &state, &ids);
            }
            let selected = ui
                .get_bound_rows()
                .iter()
                .filter(|row| row.selected)
                .map(|row| row.id.to_string())
                .collect::<Vec<_>>()
                .join(",");
            let header = if single {
                "-"
            } else if ui.get_mixed() {
                "mixed"
            } else if ui.get_full() {
                "true"
            } else {
                "false"
            };
            let extra = if scrolling {
                let indices = ui
                    .get_projected()
                    .iter()
                    .map(|v| v.to_string())
                    .collect::<Vec<_>>()
                    .join(",");
                assert!(ui.get_rendered() <= 11);
                format!("|{}|{}", ui.get_first(), indices)
            } else {
                String::new()
            };
            writeln!(
                output,
                "{}|{}|{}|{}{}",
                selected,
                header,
                events.len(),
                events.join(";"),
                extra
            )?;
        }
        ui.hide()?;
    }
    Ok(())
}
