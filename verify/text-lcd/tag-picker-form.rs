#[path = "../../host/editing.rs"]
mod editing;
#[path = "../../host/pattern.rs"]
mod pattern;
use slint::ComponentHandle;
slint::slint! {
    #[edition = "1.19"]
    export { RLimitedEdit } from "../../base/inputs.slint";
    export { TagEntry } from "../../base/tag-picker.slint";
    export { Probe, RTextEditing } from "../../reference/tag-picker-form.slint";
}
use serde_json::{json, Value};
use slint::{platform::WindowEvent, Model, SharedString, VecModel};
use std::{cell::RefCell, rc::Rc};

fn replay(c: &Value) -> Vec<Value> {
    let ui = Probe::new().unwrap();
    editing::install(ui.global::<RTextEditing>());
    let validator = RefCell::new(pattern::PatternValidator::default());
    ui.global::<RTextEditing>()
        .on_pattern_mismatch(move |rule, text| validator.borrow_mut().mismatch(&rule, &text));
    ui.set_button(c["button"] == true);
    ui.set_disabled(c["disabled"] == true);
    ui.set_locked(c["locked"] == true);
    ui.set_reverse(c["rtl"] == true);
    ui.set_shortest(c["min"].as_i64().unwrap_or(-1) as i32);
    ui.set_longest(c["max"].as_i64().unwrap_or(-1) as i32);
    ui.set_field(c["name"].as_str().unwrap().into());
    let tags = Rc::new(VecModel::<TagEntry>::default());
    let entry = |v: SharedString| TagEntry {
        value: v.clone(),
        text: v,
        ..Default::default()
    };
    if c["populated"] == true {
        tags.push(entry("Design".into()));
    }
    ui.set_tags(tags.clone().into());
    let events = Rc::new(RefCell::new(Vec::<Value>::new()));
    let log = events.clone();
    let model = tags.clone();
    ui.on_record(move |kind, v| {
        let key = kind.as_str();
        log.borrow_mut().push(json!([
            if key == "dismiss" { "option" } else { key },
            v.as_str()
        ]));
        let index = model.iter().position(|t| t.value == v);
        match (key, index) {
            ("option", None) => model.push(entry(v)),
            ("dismiss", Some(i)) => {
                model.remove(i);
            }
            _ => {}
        }
    });
    let send = |e| ui.window().dispatch_event(e);
    send(WindowEvent::WindowActiveChanged(true));
    ui.invoke_start();
    let mut rows = Vec::new();
    for action in c["actions"].as_array().unwrap() {
        match action.as_str() {
            Some("reset") => ui.invoke_reset(),
            Some("custom") => ui.set_error("Rejected".into()),
            Some("clear") => ui.set_error("".into()),
            _ if action.is_null() => {}
            _ if action["raw"].is_string() => {
                ui.invoke_replace(action["raw"].as_str().unwrap().into())
            }
            _ if action["from"].is_number() => ui.invoke_select(
                action["from"].as_i64().unwrap() as i32,
                action["to"].as_i64().unwrap() as i32,
            ),
            _ => {
                if action["fill"].is_string() {
                    ui.invoke_select(0, ui.get_data().len() as i32);
                }
                let key = action
                    .as_str()
                    .or(action["fill"].as_str())
                    .or(action["insert"].as_str())
                    .unwrap();
                let text = match key {
                    "Space" | "Space:down" | "Space:up" => ui.get_space(),
                    "Enter" => ui.get_enter(),
                    "Escape" => ui.get_escape(),
                    "Delete" => ui.get_del(),
                    "ArrowDown" => ui.get_down(),
                    "Backspace" => ui.get_back(),
                    _ => key.into(),
                };
                if key != "Space:up" {
                    send(WindowEvent::KeyPressed { text: text.clone() });
                }
                if key != "Space:down" {
                    send(WindowEvent::KeyReleased { text });
                }
            }
        }
        slint::platform::update_timers_and_animations();
        let data = ui.get_data();
        let form = if ui.get_include() {
            json!([[c["name"], data.as_str()]])
        } else {
            json!([])
        };
        let ok = ui.invoke_check();
        rows.push(json!([
            data.as_str(),
            form,
            ui.get_validates(),
            ui.get_short_text(),
            ui.get_message().as_str(),
            ok,
            ui.get_failures(),
            events.take(),
            tags.iter().map(|t| t.text.to_string()).collect::<Vec<_>>()
        ]));
    }
    rows
}
fn main() {
    let cases: Vec<Value> = serde_json::from_reader(std::io::stdin().lock()).unwrap();
    let rows = cases.iter().map(replay).collect::<Vec<_>>();
    serde_json::to_writer(std::io::stdout().lock(), &rows).unwrap();
}
