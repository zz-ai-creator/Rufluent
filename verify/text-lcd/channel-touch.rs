#[path = "../../host/channel_touch.rs"]
mod channel_touch;
use i_slint_core::input::TouchPhase;
use slint::winit_030::{winit::event::TouchPhase as Phase, EventResult, WinitWindowAccessor};
use slint::{
    platform::{InternalEvent, WindowEvent},
    ComponentHandle,
};
slint::slint! {
    #[edition = "1.19"]
    export { Channels, RChannelTouch } from "../../gallery/only-channels.slint";
}
fn main() {
    let file = std::env::args().nth(1).unwrap();
    let data: serde_json::Value = serde_json::from_slice(&std::fs::read(file).unwrap()).unwrap();
    let cases = data.as_array().unwrap();
    assert_eq!(cases.len(), 16);
    let mut bad = 0;
    let mut focus = 0;
    let mut total = 0;
    for (n, c) in cases.iter().enumerate() {
        let ui = Channels::new().unwrap();
        let weak = ui.as_weak();
        ui.window().on_winit_window_event(move |_, event| {
            channel_touch::observe(event, || {
                if let Some(window) = weak.upgrade() {
                    window.global::<RChannelTouch>().invoke_cancel();
                }
            });
            EventResult::Propagate
        });
        ui.set_step(c["step"].as_f64().unwrap() as f32);
        ui.set_rtl(c["rtl"].as_bool().unwrap());
        ui.set_vertical(c["vertical"].as_bool().unwrap());
        ui.window()
            .dispatch_event(WindowEvent::WindowActiveChanged(true));
        let steps = c["steps"].as_array().unwrap();
        assert_eq!(steps.len(), 105);
        assert_eq!(ui.get_step(), [7., 2.5, 40., 1.][n / 4]);
        assert_eq!(ui.get_rtl(), n % 4 >= 2);
        assert_eq!(ui.get_vertical(), n % 2 == 1);
        let mut events = 0;
        for (j, s) in steps.iter().enumerate() {
            assert_eq!(s["i"], j / 21);
            events += s["changes"].as_array().unwrap().len();
            assert_eq!(s["events"], events);
            assert_eq!(s["key"] == "Cancel", matches!(j % 21, 8 | 17));
            let phase = match s["key"].as_str().unwrap() {
                "Start" => TouchPhase::Started,
                "Move" => TouchPhase::Moved,
                "End" => TouchPhase::Ended,
                "Cancel" => TouchPhase::Cancelled,
                _ => panic!(),
            };
            // Direct dispatch bypasses Winit's filter, so feed it the same
            // touch phase before injecting the corresponding Slint event.
            let native = match phase {
                TouchPhase::Started => Phase::Started,
                TouchPhase::Moved => Phase::Moved,
                TouchPhase::Ended => Phase::Ended,
                TouchPhase::Cancelled => Phase::Cancelled,
            };
            channel_touch::observe_phase(native, || ui.global::<RChannelTouch>().invoke_cancel());
            ui.window()
                .dispatch_event(WindowEvent::internal(InternalEvent::Touch {
                    id: 1,
                    phase,
                    position: i_slint_core::lengths::LogicalPoint::new(
                        s["x"].as_f64().unwrap() as f32,
                        s["y"].as_f64().unwrap() as f32,
                    ),
                    event_time: None,
                    history: Default::default(),
                }));
            let v = ui.get_shade();
            let actual = [v.h, v.s, v.v, v.a];
            if ui.get_count() != s["events"].as_i64().unwrap() as i32
                || actual
                    .iter()
                    .enumerate()
                    .any(|(i, x)| (*x as f64 - s["model"][i].as_f64().unwrap()).abs() > 0.0001)
            {
                if bad < 5 {
                    println!(
                        "{n}/{j} expected {} {} got {:?} {}",
                        s["model"],
                        s["events"],
                        actual,
                        ui.get_count()
                    );
                }
                bad += 1;
            }
            if (ui.get_focus_index() >= 0) != s["focused"].as_bool().unwrap() {
                focus += 1;
            }
            total += 1;
        }
    }
    println!("{total} samples, {bad} model/event errors, {focus} focus errors");
    assert_eq!(bad + focus, 0);
}
