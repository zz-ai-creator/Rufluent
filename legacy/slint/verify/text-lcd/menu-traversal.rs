use serde_json::{json, Value};
use slint::{platform::WindowEvent, ComponentHandle};
slint::slint! {
    #[edition = "1.19"]
    export { TriggerExample } from "../../gallery/only-menu-trigger.slint";
}

fn replay(case: &Value) -> Vec<Value> {
    let ui = TriggerExample::new().unwrap();
    ui.set_arrow(case["arrow"].as_bool().unwrap());
    ui.set_traversal(true);
    ui.set_context(case["context"].as_bool().unwrap());
    ui.set_locked_link(case["lockedLink"].as_bool().unwrap());
    ui.set_persist(case["persist"].as_bool().unwrap());
    ui.show().unwrap();
    let send = |event| ui.window().dispatch_event(event);
    send(WindowEvent::WindowActiveChanged(true));
    let mut rows = Vec::new();
    for step in case["steps"].as_array().unwrap() {
        let keys = step.as_array().unwrap();
        for key in keys {
            send(WindowEvent::KeyPressed {
                text: key.as_str().unwrap().into(),
            });
        }
        for key in keys.iter().rev() {
            send(WindowEvent::KeyReleased {
                text: key.as_str().unwrap().into(),
            });
        }
        slint::platform::update_timers_and_animations();
        rows.push(json!([ui.get_current().as_str(), ui.get_trace().as_str(), ui.get_destination().as_str()]));
    }
    ui.hide().unwrap();
    rows
}
fn main() {
    let cases: Vec<Value> = serde_json::from_reader(std::io::stdin().lock()).unwrap();
    let rows = cases.iter().map(replay).collect::<Vec<_>>();
    serde_json::to_writer(std::io::stdout().lock(), &rows).unwrap();
}
