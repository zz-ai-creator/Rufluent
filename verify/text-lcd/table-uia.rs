use slint::ComponentHandle;
slint::slint! {
    #[edition="1.19"]
    export { TableExamples } from "../../gallery/only-table.slint";
}
mod grid {
    slint::slint! {
        #[edition="1.19"]
        export { GridSample } from "../../gallery/only-grid.slint";
    }
}
mod selection {
    slint::slint! {
        #[edition="1.19"]
        export { TableSelectExamples } from "../../gallery/only-table-select.slint";
    }
}
mod virtual_grid {
    use slint::{
        platform::{Key, WindowEvent},
        ComponentHandle,
    };
    use std::{fs, path::PathBuf, time::Duration};
    slint::slint! {
        #[edition="1.19"]
        export { GridWindow } from "../../gallery/only-grid-virtual.slint";
    }
    pub fn run() -> Result<(), slint::PlatformError> {
        let ui = GridWindow::new()?;
        ui.set_rtl(std::env::args().any(|a| a == "rtl"));
        if std::env::args().any(|a| a == "multiple") {
            use slint::{Model, VecModel};
            use std::rc::Rc;
            ui.set_selection_mode(TableSelection::Multiple);
            let source = ui.get_records();
            let size = std::env::args()
                .find_map(|s| s.strip_prefix("rows=")?.parse::<usize>().ok())
                .unwrap_or(source.row_count());
            let rows = Rc::new(VecModel::from(
                (0..size)
                    .map(|i| {
                        let mut row = source.row_data(i % source.row_count()).unwrap();
                        row.id = format!("file-{}", i + 1).into();
                        row.selection_label = format!("File {}", i + 1).into();
                        row
                    })
                    .collect::<Vec<_>>(),
            ));
            let indices = Rc::new(VecModel::<i32>::default());
            ui.set_records(rows.clone().into());
            ui.set_selection_indices(indices.clone().into());
            let records = rows.clone();
            let selected = indices.clone();
            ui.on_change_row(move |id, value| {
                let Some(i) = id
                    .strip_prefix("file-")
                    .and_then(|s| s.parse::<usize>().ok())
                    .and_then(|i| i.checked_sub(1))
                else {
                    return;
                };
                let Some(mut row) = records.row_data(i) else {
                    return;
                };
                if row.disabled || row.selected == value {
                    return;
                }
                row.selected = value;
                records.set_row_data(i, row);
                if value {
                    selected.push(i as i32);
                } else if let Some(pos) = selected.iter().position(|n| n == i as i32) {
                    selected.remove(pos);
                }
            });
            ui.on_change_all(move |value| {
                if !value {
                    indices.set_vec(Vec::new());
                }
                let mut next = Vec::new();
                // Publish one model reset instead of invalidating every selected row separately.
                let mut batch: Vec<_> = rows.iter().collect();
                for (i, row) in batch.iter_mut().enumerate() {
                    if !row.disabled {
                        row.selected = value;
                    }
                    if row.selected {
                        next.push(i as i32);
                    }
                }
                rows.set_vec(batch);
                indices.set_vec(next);
            });
        }
        let file = PathBuf::from(std::env::args_os().nth(2).unwrap());
        let weak = ui.as_weak();
        let timer = slint::Timer::default();
        timer.start(
            slint::TimerMode::Repeated,
            Duration::from_millis(25),
            move || {
                let Ok(command) = fs::read_to_string(&file) else {
                    return;
                };
                let Some(ui) = weak.upgrade() else { return };
                let win = ui.window();
                let press = |key: Key| {
                    win.dispatch_event(WindowEvent::KeyPressed { text: key.into() });
                    win.dispatch_event(WindowEvent::KeyReleased { text: key.into() });
                };
                match command.as_str() {
                    "middle" => ui.invoke_jump(11),
                    "start" => ui.invoke_jump(0),
                    "down" => press(Key::DownArrow),
                    "end" | "home" => {
                        win.dispatch_event(WindowEvent::WindowActiveChanged(true));
                        if ui.get_cursor() < 0 {
                            press(Key::Tab);
                        }
                        win.dispatch_event(WindowEvent::KeyPressed {
                            text: Key::Control.into(),
                        });
                        press(if command == "end" {
                            Key::End
                        } else {
                            Key::Home
                        });
                        win.dispatch_event(WindowEvent::KeyReleased {
                            text: Key::Control.into(),
                        });
                    }
                    _ => panic!("Unexpected test command"),
                }
                fs::remove_file(&file).unwrap();
            },
        );
        ui.run()
    }
}
fn main() -> Result<(), slint::PlatformError> {
    if std::env::args().nth(1).as_deref() == Some("virtual") {
        return virtual_grid::run();
    }
    let selectable = std::env::args().any(|a| a == "selection");
    if std::env::args().any(|a| a == "grid") {
        let ui = grid::GridSample::new()?;
        ui.set_plain(!selectable);
        ui.set_single(std::env::args().any(|a| a == "single"));
        ui.set_rtl(std::env::args().any(|a| a == "rtl"));
        return ui.run();
    }
    if selectable {
        let ui = selection::TableSelectExamples::new()?;
        ui.set_flex(std::env::args().any(|a| a == "flex"));
        ui.set_rtl(std::env::args().any(|a| a == "rtl"));
        return ui.run();
    }
    let ui = TableExamples::new()?;
    ui.set_flex(std::env::args().any(|a| a == "flex"));
    ui.set_rtl(std::env::args().any(|a| a == "rtl"));
    ui.run()
}
