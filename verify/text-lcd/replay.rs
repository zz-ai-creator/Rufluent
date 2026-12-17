use slint::{
    platform::{Key, PointerEventButton, WindowEvent},
    ComponentHandle, LogicalPosition, SharedString,
};
use std::{
    fs,
    path::PathBuf,
    thread,
    time::{Duration, Instant},
};
fn key(s: &str) -> SharedString {
    match s {
        "Escape" => Key::Escape,
        "Tab" => Key::Tab,
        "F10" => Key::F10,
        "ContextMenu" => Key::Menu,
        "Home" => Key::Home,
        "End" => Key::End,
        "Space" => Key::Space,
        "Enter" => Key::Return,
        "ArrowUp" => Key::UpArrow,
        "ArrowDown" => Key::DownArrow,
        "ArrowLeft" => Key::LeftArrow,
        "ArrowRight" => Key::RightArrow,
        _ if s.chars().count() == 1 => return s.into(),
        _ => panic!("Unknown key {s}"),
    }
    .into()
}
fn wait(ms: u64) {
    thread::sleep(Duration::from_millis(ms))
}
pub fn replay<C: ComponentHandle + 'static>(
    ui: C,
    dir: PathBuf,
    run: String,
    settle_ms: u64,
) -> Result<(), slint::PlatformError> {
    ui.show()?;
    ui.window()
        .set_position(slint::PhysicalPosition::new(12, 48));
    let weak = ui.as_weak();
    // A failed action must stop the event loop as well as the worker.
    struct Quit;
    impl Drop for Quit {
        fn drop(&mut self) {
            let _ = slint::quit_event_loop();
        }
    }
    let worker = thread::spawn(move || {
        let _quit = Quit;
        let send = |event: WindowEvent| {
            weak.upgrade_in_event_loop(move |c| c.window().dispatch_event(event))
                .unwrap()
        };
        wait(1600);
        send(WindowEvent::WindowActiveChanged(true));
        send(WindowEvent::PointerMoved {
            position: LogicalPosition::new(2., 2.),
        });
        let actions = fs::read_to_string(dir.join(format!("steps-{run}.txt"))).unwrap();
        for (i, line) in actions.lines().enumerate() {
            let mut fields = line.split_whitespace();
            let action = fields.next().unwrap();
            if let Some(percent) = action.strip_prefix("dpi") {
                let scale_factor = match percent {
                    "100" => 1.0,
                    "125" => 1.25,
                    "150" => 1.5,
                    "175" => 1.75,
                    "200" => 2.0,
                    _ => panic!("Unsupported DPI {percent}"),
                };
                weak.upgrade_in_event_loop(move |c| {
                    let window = c.window();
                    let logical = window.size().to_logical(window.scale_factor());
                    window.dispatch_event(WindowEvent::ScaleFactorChanged { scale_factor });
                    assert_eq!(window.scale_factor(), scale_factor);
                    window.set_size(logical.to_physical(scale_factor));
                    window.request_redraw();
                })
                .unwrap();
            } else if let Some(x) = fields.next() {
                let position = LogicalPosition::new(
                    x.parse().unwrap(),
                    fields.next().unwrap().parse().unwrap(),
                );
                send(WindowEvent::PointerMoved { position });
                if action == "right" {
                    send(WindowEvent::PointerPressed {
                        position,
                        button: PointerEventButton::Right,
                    });
                    wait(32);
                    send(WindowEvent::PointerReleased {
                        position,
                        button: PointerEventButton::Right,
                    });
                }
                if matches!(action, "click" | "down") {
                    send(WindowEvent::PointerPressed {
                        position,
                        button: PointerEventButton::Left,
                    });
                }
                if action == "click" {
                    wait(32);
                }
                if matches!(action, "click" | "up") {
                    send(WindowEvent::PointerReleased {
                        position,
                        button: PointerEventButton::Left,
                    });
                }
            } else if action == "wait" {
                wait(800);
            } else if action != "base" {
                match action.split_once('-') {
                    Some(("press", k)) => send(WindowEvent::KeyPressed { text: key(k) }),
                    Some(("repeat", k)) => send(WindowEvent::KeyPressRepeated { text: key(k) }),
                    Some(("release", k)) => send(WindowEvent::KeyReleased { text: key(k) }),
                    _ => {
                        let shifted = action.strip_prefix("Shift+");
                        if shifted.is_some() {
                            send(WindowEvent::KeyPressed {
                                text: Key::Shift.into(),
                            });
                        }
                        let text = key(shifted.unwrap_or(action));
                        send(WindowEvent::KeyPressed { text: text.clone() });
                        wait(32);
                        send(WindowEvent::KeyReleased { text });
                        if shifted.is_some() {
                            send(WindowEvent::KeyReleased {
                                text: Key::Shift.into(),
                            });
                        }
                    }
                }
            }
            wait(settle_ms);
            let marker = dir.join(format!("ready-{run}-{i}"));
            fs::write(&marker, []).unwrap();
            let now = Instant::now();
            while marker.exists() {
                if now.elapsed() > Duration::from_millis(6500) {
                    panic!("No capture acknowledgement for step {i}");
                }
                wait(15);
            }
        }
    });
    slint::run_event_loop()?;
    worker.join().unwrap();
    ui.hide()
}
