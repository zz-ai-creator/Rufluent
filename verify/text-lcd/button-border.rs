use i_slint_core::animations::{update_animations, Instant};
use slint::{platform::WindowEvent, ComponentHandle};
slint::slint! {
    #[edition = "1.19"]
    import { RFluentButton } from "../../base/fluent-buttons.slint";
    export component Probe inherits Window {
        in property <int> scheme;
        width: 300px; height: 100px;
        out property <float> height-px: button.height / 1phx;
        out property <float> pixels: (button.preferred-height - 22px) / 2phx;
        public function enter() { button.restore-focus(true); }
        public function leave() { other.restore-focus(true); }
        button := RFluentButton { label: "Save"; size: small; theme-index: root.scheme; width: 120px; height: self.preferred-height; }
        other := RFluentButton { label: "Next"; x: 150px; }
    }
}
fn main() {
    let rows: Vec<serde_json::Value> =
        serde_json::from_slice(&std::fs::read(".local/button-border.json").unwrap()).unwrap();
    assert_eq!(rows.len(), 20);
    let mut clock = 1000;
    let mut count = 0;
    let mut errors = 0;
    for pair in rows.chunks_exact(2) {
        let ui = Probe::new().unwrap();
        let scale = pair[0]["scale"].as_f64().unwrap() as f32;
        ui.set_scheme(pair[0]["scheme"].as_i64().unwrap() as i32);
        ui.window().dispatch_event(WindowEvent::ScaleFactorChanged {
            scale_factor: scale,
        });
        ui.window()
            .dispatch_event(WindowEvent::WindowActiveChanged(true));
        update_animations(Instant::from_millis(clock));
        let _ = ui.get_pixels();
        for (i, row) in pair.iter().enumerate() {
            if i == 0 {
                ui.invoke_enter()
            } else {
                ui.invoke_leave()
            }
            for (j, t) in row["times"].as_array().unwrap().iter().enumerate() {
                let ms = t.as_u64().unwrap();
                update_animations(Instant::from_millis(clock + ms));
                let expected = row["samples"][j]["border"].as_f64().unwrap() as f32;
                let actual = ui.get_pixels();
                let height = row["samples"][j]["height"].as_f64().unwrap() as f32;
                assert!(
                    (height - ui.get_height_px()).abs() < 0.02,
                    "scale {scale} expected {height}, actual {}",
                    ui.get_height_px()
                );
                if (expected - actual).abs() > 0.001 {
                    errors += 1;
                    if errors < 12 {
                        println!("{scale} {i} {ms}ms expected {expected} actual {actual}");
                    }
                }
                count += 1;
            }
            clock += 200;
            update_animations(Instant::from_millis(clock));
        }
    }
    println!("{count} samples {errors} errors");
    assert_eq!(count, 260);
    assert_eq!(errors, 0);
}
