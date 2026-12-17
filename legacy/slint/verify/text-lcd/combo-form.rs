#[path = "../../host/editing.rs"]
mod editing;
#[path = "../../host/pattern.rs"]
mod pattern;
use slint::ComponentHandle;
slint::slint! {
    #[edition = "1.19"]
    export { RLimitedEdit } from "../../base/inputs.slint";
    export { Probe, RTextEditing } from "../../reference/combo-form.slint";
}
use serde_json::{json, Value};
use slint::{platform::PointerEventButton, platform::WindowEvent, LogicalPosition};
use std::{cell::RefCell, rc::Rc};

fn replay(c: &Value) -> Vec<Value> {
    let ui = Probe::new().unwrap();
    editing::install(ui.global::<RTextEditing>());
    let validator = RefCell::new(pattern::PatternValidator::default());
    ui.global::<RTextEditing>()
        .on_pattern_mismatch(move |rule, text| validator.borrow_mut().mismatch(&rule, &text));
    ui.set_button(c["button"] == true);
    ui.set_multi(c["multi"] == true);
    ui.set_free(c["free"] == true);
    ui.set_locked(c["locked"] == true);
    ui.set_disabled(c["disabled"] == true);
    ui.set_reverse(c["rtl"] == true);
    ui.set_shortest(c["min"].as_i64().unwrap_or(-1) as i32);
    ui.set_longest(c["max"].as_i64().unwrap_or(-1) as i32);
    ui.set_rule(c["pattern"].as_str().unwrap_or("").into());
    let events = Rc::new(RefCell::new(Vec::<Value>::new()));
    let log = events.clone();
    ui.on_record(move |value| log.borrow_mut().push(json!(value.as_str())));
    let log = events.clone();
    ui.on_edit(move |kind, value| {
        log.borrow_mut()
            .push(json!([kind.as_str(), value.as_str()]))
    });
    let send = |e| ui.window().dispatch_event(e);
    send(WindowEvent::WindowActiveChanged(true));
    ui.invoke_activate();
    let mut rows = Vec::new();
    let mut option_position = None;
    for action in c["steps"].as_array().unwrap() {
        match action.as_str() {
            None if action["row"].is_number() => {
                let position =
                    LogicalPosition::new(150., 78. + 34. * action["row"].as_u64().unwrap() as f32);
                option_position = Some(position);
                send(WindowEvent::PointerMoved { position });
            }
            Some(key @ ("option-down" | "option-up")) => {
                let position = option_position.unwrap();
                let button = PointerEventButton::Left;
                if key == "option-down" {
                    send(WindowEvent::PointerPressed { position, button });
                } else {
                    send(WindowEvent::PointerReleased { position, button });
                }
            }
            None if action["insert"].is_string() => {
                let text = action["insert"].as_str().unwrap();
                ui.global::<RTextEditing>().set_committing_text(true);
                send(WindowEvent::KeyPressed { text: text.into() });
                send(WindowEvent::KeyReleased { text: text.into() });
                ui.global::<RTextEditing>().set_committing_text(false);
            }
            None => {}
            Some("range") => ui.invoke_select(3, 7),
            Some("all") => ui.invoke_select(0, ui.get_data().len() as i32),
            Some("reset") => ui.invoke_reset(),
            Some("custom") => ui.set_message("Rejected".into()),
            Some("clear-error") => ui.set_message("".into()),
            Some(
                key @ ("press" | "release" | "away" | "outside-up" | "back" | "inside"
                | "inside-up"),
            ) => {
                let x = if matches!(key, "away" | "outside-up") {
                    290.
                } else if matches!(key, "inside" | "inside-up") {
                    145.
                } else if ui.get_reverse() {
                    43.
                } else {
                    257.
                };
                let position = LogicalPosition::new(x, 40.);
                let button = PointerEventButton::Left;
                if matches!(key, "press" | "away" | "back" | "inside") {
                    send(WindowEvent::PointerMoved { position });
                }
                match key {
                    "press" => send(WindowEvent::PointerPressed { position, button }),
                    "away" | "back" | "inside" => (),
                    _ => send(WindowEvent::PointerReleased { position, button }),
                }
            }
            Some("clear") => {
                if !ui.get_disabled() {
                    let position =
                        LogicalPosition::new(if ui.get_reverse() { 43. } else { 257. }, 40.);
                    let button = PointerEventButton::Left;
                    send(WindowEvent::PointerMoved { position });
                    send(WindowEvent::PointerPressed { position, button });
                    send(WindowEvent::PointerReleased { position, button });
                }
            }
            Some(key) => {
                let alt = key.starts_with("Alt+");
                if alt {
                    send(WindowEvent::KeyPressed { text: ui.get_alt() });
                }
                let text = match key.strip_prefix("Alt+").unwrap_or(key) {
                    "Enter" => ui.get_enter(),
                    "Escape" => ui.get_escape(),
                    "ArrowUp" => ui.get_up(),
                    "ArrowDown" => ui.get_down(),
                    "Space" => ui.get_kSpace(),
                    "Backspace" => ui.get_kBackspace(),
                    "Delete" => ui.get_kDelete(),
                    "Home" => ui.get_kHome(),
                    "End" => ui.get_kEnd(),
                    "Tab" => ui.get_kTab(),
                    "Shift+Tab" => ui.get_backtab(),
                    "PageDown" => ui.get_kPageDown(),
                    "PageUp" => ui.get_kPageUp(),
                    _ => key.into(),
                };
                send(WindowEvent::KeyPressed { text: text.clone() });
                send(WindowEvent::KeyReleased { text });
                if alt {
                    send(WindowEvent::KeyReleased { text: ui.get_alt() });
                }
            }
        }
        slint::platform::update_timers_and_animations();
        let form = if ui.get_include() {
            json!([[ui.get_field().as_str(), ui.get_data().as_str()]])
        } else {
            json!([])
        };
        let ok = ui.invoke_check();
        rows.push(json!([
            ui.get_expanded(),
            ui.get_text().as_str(),
            ui.get_missing(),
            form,
            *events.borrow(),
            ui.get_trigger(),
            ui.get_clearing(),
            ui.get_expander(),
            ui.get_validates(),
            ui.get_short_text(),
            ui.get_mismatch(),
            ui.get_custom_error(),
            ok,
            ui.get_failures(),
            ui.get_submissions(),
            if c["range"] == true {
                json!([ui.get_start(), ui.get_end()])
            } else {
                Value::Null
            },
            ui.get_ring(),
            ui.get_active()
        ]));
    }
    rows
}
fn main() {
    let cases: Vec<Value> = serde_json::from_reader(std::io::stdin().lock()).unwrap();
    let rows = cases.iter().map(replay).collect::<Vec<_>>();
    serde_json::to_writer(std::io::stdout().lock(), &rows).unwrap();
}
