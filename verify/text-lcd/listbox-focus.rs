use slint::ComponentHandle;
slint::slint! {
    #[edition = "1.19"]
    export { Probe } from "../../reference/listbox-focus.slint";
}
use serde_json::{json, Value};
use slint::{platform::PointerEventButton, platform::WindowEvent, LogicalPosition};
use std::{cell::RefCell, rc::Rc};

fn replay(c: &Value) -> Vec<Value> {
    let ui = Probe::new().unwrap();
    ui.set_manual(c["manual"].as_bool().unwrap());
    ui.set_multi(c["multi"].as_bool().unwrap());
    ui.set_rtl(c["rtl"].as_bool().unwrap());
    ui.set_controlled(c["controlled"].as_bool().unwrap());
    let events = Rc::new(RefCell::new(Vec::new()));
    let log = events.clone();
    ui.on_record(move |v| log.borrow_mut().push(v.to_string()));
    let send = |e| ui.window().dispatch_event(e);
    send(WindowEvent::WindowActiveChanged(true));
    let mut rows = Vec::new();
    for step in c["steps"].as_array().unwrap() {
        match step {
            Value::Null => (),
            Value::String(text) => {
                send(WindowEvent::KeyPressed {
                    text: text.as_str().into(),
                });
                send(WindowEvent::KeyReleased {
                    text: text.as_str().into(),
                });
            }
            Value::Object(point) => {
                let position = LogicalPosition::new(
                    point["x"].as_f64().unwrap() as f32,
                    point["y"].as_f64().unwrap() as f32,
                );
                let button = PointerEventButton::Left;
                send(WindowEvent::PointerMoved { position });
                send(WindowEvent::PointerPressed { position, button });
                send(WindowEvent::PointerReleased { position, button });
            }
            _ => panic!("Invalid listbox event"),
        }
        slint::platform::update_timers_and_animations();
        rows.push(json!([
            ui.get_active(),
            ui.get_focused(),
            ui.get_ring(),
            ui.get_state().as_str(),
            events.borrow().join("-")
        ]));
    }
    rows
}
fn main() {
    let cases: Vec<Value> = serde_json::from_reader(std::io::stdin().lock()).unwrap();
    let rows = cases.iter().map(replay).collect::<Vec<_>>();
    serde_json::to_writer(std::io::stdout().lock(), &rows).unwrap();
}
