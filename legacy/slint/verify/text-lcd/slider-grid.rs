use slint::{platform::{Key, WindowEvent, PointerEventButton}, LogicalPosition, ComponentHandle};
use std::io::{self, BufRead};

slint::slint! {
    #[edition = "1.19"]
    import { RSlider } from "../../base/slider.slint";
    export component GridProbe inherits Window {
        width: 240px; height: 240px;
        in property <bool> controlled;
        in property <bool> accepted;
        in-out property <string> events;
        in property <float> lower;
        in property <float> upper;
        in property <float> unit;
        in-out property <float> raw <=> item.value;
        in property <bool> vertical;
        in property <bool> rtl;
        public function activate() { item.focus(); }
        out property <string> data: item.form-value;
        item := RSlider {
            x: 0px; y: 0px;
            width: root.vertical ? 32px : 240px;
            height: root.vertical ? 240px : 32px;
            controlled: root.controlled;
            changed(v) => {
                root.events += "," + v;
                if root.accepted { self.value = v; }
            }
            minimum: root.lower; maximum: root.upper; step: root.unit; vertical: root.vertical; rtl: root.rtl;
        }
    }
}

fn main() -> Result<(), slint::PlatformError> {
    let ui = GridProbe::new()?;
    ui.window().dispatch_event(WindowEvent::WindowActiveChanged(true));
    ui.invoke_activate();
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let mut parts = line.split_whitespace();
        let mut values = parts.by_ref().take(4).map(|s| s.parse::<f32>().unwrap());
        ui.set_lower(values.next().unwrap());
        ui.set_upper(values.next().unwrap());
        ui.set_unit(values.next().unwrap());
        let raw = values.next().unwrap();
        let command = parts.next();
        if !matches!(command.and_then(|s| s.split_once(':')), Some(("moved" | "released", _))) {
            ui.set_raw(raw);
            ui.set_events(Default::default());
        }
        if let Some(code) = command {
            ui.set_vertical(parts.next() == Some("true"));
            ui.set_rtl(parts.next() == Some("true"));
            if let Some((action, pos)) = code.split_once(':') {
                ui.set_controlled(parts.next() == Some("true"));
                ui.set_accepted(parts.next() == Some("true"));
                let pos = pos.parse::<f32>().unwrap();
                let position = if ui.get_vertical() {
                    LogicalPosition::new(16., pos)
                } else {
                    LogicalPosition::new(pos, 16.)
                };
                ui.window().dispatch_event(WindowEvent::PointerMoved { position });
                let button = PointerEventButton::Left;
                match action {
                    "pressed" => ui.window().dispatch_event(WindowEvent::PointerPressed { position, button }),
                    "released" => ui.window().dispatch_event(WindowEvent::PointerReleased { position, button }),
                    "moved" => (),
                    _ => panic!("Unknown action {action}"),
                }
                println!("{}{}", ui.get_data(), ui.get_events());
                continue;
            }
            let key = match code {
                "ArrowLeft" => Key::LeftArrow,
                "ArrowRight" => Key::RightArrow,
                "ArrowUp" => Key::UpArrow,
                "ArrowDown" => Key::DownArrow,
                "PageUp" => Key::PageUp,
                "PageDown" => Key::PageDown,
                "Home" => Key::Home,
                "End" => Key::End,
                _ => panic!("Unknown key {code}"),
            };
            ui.window().dispatch_event(WindowEvent::KeyPressed { text: key.into() });
            ui.window().dispatch_event(WindowEvent::KeyReleased { text: key.into() });
        }
        println!("{}", ui.get_data());
    }
    Ok(())
}
