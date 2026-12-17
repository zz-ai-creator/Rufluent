use serde_json::Value;
use slint::{platform::PointerEventButton, platform::WindowEvent, LogicalPosition};

pub fn dispatch(step: &Value, send: &impl Fn(WindowEvent)) {
    let kind = step["type"].as_str().unwrap();
    if let Some(text) = step["text"].as_str() {
        let text = text.into();
        send(match kind {
            "key-pressed" => WindowEvent::KeyPressed { text },
            "key-released" => WindowEvent::KeyReleased { text },
            _ => panic!("Unexpected key event"),
        });
    } else {
        let point = &step["position"];
        let position = LogicalPosition::new(
            point["x"].as_f64().unwrap() as f32,
            point["y"].as_f64().unwrap() as f32,
        );
        let button = PointerEventButton::Left;
        send(match kind {
            "pointer-moved" => WindowEvent::PointerMoved { position },
            "pointer-pressed" => WindowEvent::PointerPressed { position, button },
            "pointer-released" => WindowEvent::PointerReleased { position, button },
            _ => panic!("Unexpected pointer event"),
        });
    }
    slint::platform::update_timers_and_animations();
}
