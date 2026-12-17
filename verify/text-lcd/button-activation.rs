use slint::ComponentHandle;
slint::slint! {
    #[edition = "1.19"]
    export { Probe } from "../../reference/button-activation.slint";
}
use serde_json::{json, Value};
use slint::platform::WindowEvent;
#[path = "activation-event.rs"]
mod activation_event;
use std::{cell::RefCell, rc::Rc};

fn replay(c: &Value) -> Vec<Value> {
    let ui = Probe::new().unwrap();
    ui.set_kind(c["kind"].as_str().unwrap().into());
    ui.set_disabled(c["disabled"].as_bool().unwrap());
    ui.set_reachable(c["reachable"].as_bool().unwrap());
    let events = Rc::new(RefCell::new(Vec::new()));
    let log = events.clone();
    ui.on_record(move |v| log.borrow_mut().push(v.to_string()));
    let send = |e| ui.window().dispatch_event(e);
    send(WindowEvent::WindowActiveChanged(true));
    let mut rows = Vec::new();
    for step in c["steps"].as_array().unwrap() {
        activation_event::dispatch(step, &send);
        rows.push(json!([
            ui.get_focused(),
            ui.get_ring(),
            ui.get_pressed(),
            *events.borrow(),
            ui.get_checked(),
            ui.get_down()
        ]));
    }
    rows
}
fn main() {
    let cases: Vec<Value> = serde_json::from_reader(std::io::stdin().lock()).unwrap();
    let rows = cases.iter().map(replay).collect::<Vec<_>>();
    serde_json::to_writer(std::io::stdout().lock(), &rows).unwrap();
}
