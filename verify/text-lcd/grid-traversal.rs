use serde_json::{json, Value};
use slint::{platform::WindowEvent, ComponentHandle};
slint::slint! {
    #[edition = "1.19"]
    export { GridSample } from "../../gallery/only-grid.slint";
}

fn replay(case: &Value) -> Vec<Value> {
    let ui = GridSample::new().unwrap();
    ui.set_traversal(true);
    ui.set_plain(case["plain"].as_bool().unwrap());
    ui.set_static_header(case["staticHeader"].as_bool().unwrap());
    ui.set_mode(case["mode"].as_str().unwrap().into());
    ui.set_single(case["single"].as_bool().unwrap());
    ui.set_rtl(case["rtl"].as_bool().unwrap());
    ui.set_dark(case["dark"].as_bool().unwrap());
    let send = |event| ui.window().dispatch_event(event);
    send(WindowEvent::WindowActiveChanged(true));
    let mut rows = Vec::new();
    for step in case["steps"].as_array().unwrap() {
        if let Some(target) = step.as_str() {
            let x = match target {
                "Next" => 45.,
                "Previous" => 190.,
                _ => panic!("Unexpected target {target}"),
            };
            let position = slint::LogicalPosition::new(x, 201.);
            let button = slint::platform::PointerEventButton::Left;
            send(WindowEvent::PointerMoved { position });
            send(WindowEvent::PointerPressed { position, button });
            send(WindowEvent::PointerReleased { position, button });
        }
        let keys = step.as_array().map(Vec::as_slice).unwrap_or_default();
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
        rows.push(json!(ui.get_traversal_state().as_str()));
    }
    rows
}
fn main() {
    let cases: Vec<Value> = serde_json::from_reader(std::io::stdin().lock()).unwrap();
    let rows = cases.iter().map(replay).collect::<Vec<_>>();
    serde_json::to_writer(std::io::stdout().lock(), &rows).unwrap();
}
