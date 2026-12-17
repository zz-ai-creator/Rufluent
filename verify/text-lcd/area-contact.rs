use i_slint_core::input::TouchPhase;
use slint::{
    platform::{InternalEvent, PointerEventButton, WindowEvent},
    ComponentHandle,
};
slint::slint! {
 #[edition = "1.19"]
 export { ColorArea } from "../../gallery/only-color-area.slint";
}
fn main() {
    let file = std::env::args().nth(1).unwrap();
    let data: serde_json::Value = serde_json::from_slice(&std::fs::read(file).unwrap()).unwrap();
    let cases = data.as_array().unwrap();

    assert_eq!(cases.len(), 18);
    let mut bad = 0;
    let mut total = 0;
    for (n, c) in cases.iter().enumerate() {
        let ui = ColorArea::new().unwrap();
        let keyboard = n >= 16;
        let (width, height) = match n {
            0..=7 => (320, 300),
            8 | 9 => (200, 200),
            10 | 11 => (301, 319),
            12 | 13 => (400, 400),
            _ => (300, 300),
        };
        if !keyboard {
            assert_eq!(c["width"], width);
            assert_eq!(c["height"], height);
            assert_eq!(c["square"], n >= 14);
            ui.set_square(n >= 14);
            ui.set_area_width(width as f32);
            ui.set_area_height(height as f32);
        }
        let rtl = if n < 8 { n >= 4 } else { n % 2 == 1 };
        ui.set_rtl(rtl);
        assert_eq!(c["rtl"], rtl);
        let kind = if keyboard {
            "keyboard"
        } else if n < 8 {
            ["left", "right", "middle", "touch"][n % 4]
        } else {
            "left"
        };
        assert_eq!(c["button"], kind);
        let steps = c["steps"].as_array().unwrap();
        assert_eq!(
            steps.len(),
            if keyboard {
                25
            } else if n >= 8 {
                width as usize + 6
            } else if kind == "touch" {
                12
            } else {
                16
            }
        );
        ui.window()
            .dispatch_event(WindowEvent::WindowActiveChanged(true));
        for (j, s) in steps.iter().enumerate() {
            let key = s["key"].as_str().unwrap();
            if keyboard {
                use slint::platform::Key;
                let k = match key {
                    "Tab" => Key::Tab,
                    "Shift+Tab" => Key::Backtab,
                    "ArrowLeft" => Key::LeftArrow,
                    "ArrowRight" => Key::RightArrow,
                    "ArrowUp" => Key::UpArrow,
                    "ArrowDown" => Key::DownArrow,
                    "PageUp" => Key::PageUp,
                    "PageDown" => Key::PageDown,
                    "Home" => Key::Home,
                    "End" => Key::End,
                    _ => panic!("{key}"),
                };
                ui.window()
                    .dispatch_event(WindowEvent::KeyPressed { text: k.into() });
                ui.window()
                    .dispatch_event(WindowEvent::KeyReleased { text: k.into() });
            } else {
                let x = s["x"].as_f64().unwrap() as f32;
                let y = s["y"].as_f64().unwrap() as f32;
                let event = if kind == "touch" {
                    let phase = match key {
                        "Start" => TouchPhase::Started,
                        "Move" => TouchPhase::Moved,
                        "End" => TouchPhase::Ended,
                        "Cancel" => TouchPhase::Cancelled,
                        _ => panic!(),
                    };
                    WindowEvent::internal(InternalEvent::Touch {
                        id: 1,
                        phase,
                        position: i_slint_core::lengths::LogicalPoint::new(x, y),
                        event_time: None,
                        history: Default::default(),
                    })
                } else {
                    let button = match kind {
                        "left" => PointerEventButton::Left,
                        "right" => PointerEventButton::Right,
                        _ => PointerEventButton::Middle,
                    };
                    let position = slint::LogicalPosition::new(x, y);
                    match key {
                        "Start" => WindowEvent::PointerPressed { button, position },
                        "Move" => WindowEvent::PointerMoved { position },
                        "End" => WindowEvent::PointerReleased { button, position },
                        _ => panic!(),
                    }
                };
                ui.window().dispatch_event(event);
            }
            total += 1;
            let v = ui.get_shade();
            let actual = [v.h, v.s, v.v, v.a];
            if keyboard {
                assert_eq!(
                    ui.get_value_focused(),
                    s["label"] == "Value",
                    "axis at {n}/{j}"
                );
            }
            if ui.get_area_focused() != s["focus"].as_bool().unwrap()
                || ui.get_count() != s["events"].as_i64().unwrap() as i32
                || actual
                    .iter()
                    .enumerate()
                    .any(|(i, x)| (*x as f64 - s["model"][i].as_f64().unwrap()).abs() > 0.0001)
            {
                if bad < 6 {
                    println!(
                        "{n}/{j} {actual:?} {} {} vs {s}",
                        ui.get_count(),
                        ui.get_area_focused()
                    );
                }
                bad += 1;
            }
        }
    }
    println!("ColorArea {total} steps, {bad} differences");
    assert_eq!(bad, 0);
}
