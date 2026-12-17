use i_slint_core::animations::{update_animations, Instant};
use slint::ComponentHandle;
slint::slint! {
    #[edition = "1.19"]
    export { TabTransition } from "../tab-transition.slint";
}
fn main() {
    assert_eq!(
        std::env::var("RUFLUENT_BACKGROUND_TEST").as_deref(),
        Ok("1")
    );
    assert_eq!(option_env!("SLINT_SCALE_FACTOR"), Some("1"));
    let rows: Vec<serde_json::Value> =
        serde_json::from_slice(&std::fs::read(".local/tab-transition/motion.json").unwrap())
            .unwrap();
    assert_eq!(rows.len(), 104);
    let mut clock = 1000;
    let mut max = 0f32;
    let mut worst = String::new();
    for (n, group) in rows.chunks_exact(26).enumerate() {
        let ui = TabTransition::new().unwrap();
        ui.set_rtl(n >= 2);
        ui.set_vertical(n % 2 == 1);
        ui.show().unwrap();
        update_animations(Instant::from_millis(clock));
        let b = &group[0]["boxes"];
        let select = |i: usize| {
            ui.invoke_select(
                i.to_string().into(),
                b[i][0].as_f64().unwrap() as f32,
                b[i][1].as_f64().unwrap() as f32,
            )
        };
        select(0);
        assert_eq!(ui.get_pos(), b[0][0].as_f64().unwrap() as f32);
        for (j, row) in group.iter().enumerate() {
            assert_eq!(row["rtl"], n >= 2);
            assert_eq!(row["vertical"], n % 2 == 1);
            ui.set_reduced(j >= 23);
            assert_eq!(row["reduced"].as_bool().unwrap_or(false), j >= 23);
            let i = if j >= 23 {
                [1, 2, 0][j - 23]
            } else if j < 3 {
                1
            } else if j < 13 {
                2
            } else {
                0
            };
            assert_eq!(row["idx"], i);
            let ms = row["elapsed"].as_u64().unwrap();
            if ms == 0 {
                select(i);
            }
            update_animations(Instant::from_millis(clock + ms));
            assert_eq!(ui.get_clock(), (clock + ms) as f32);
            for (axis, val) in [ui.get_pos(), ui.get_extent()].into_iter().enumerate() {
                let expected = row["expected"][axis].as_f64().unwrap() as f32;
                let error = (expected - val).abs();
                if error > max {
                    max = error;
                    worst = format!(
                        "group {n} step {j} at {ms}ms axis {axis}: {val} expected {expected}"
                    );
                }
            }
            let image = ui.window().take_snapshot().unwrap();
            assert_eq!((image.width(), image.height()), (500, 400));
            let vertical = n % 2 == 1;
            let origin = if vertical {
                if n >= 2 {
                    169
                } else {
                    32
                }
            } else {
                73
            };
            let mut strip = Vec::new();
            for along in 0..if vertical { 400 } else { 500 } {
                for cross in origin - 2..=origin + 4 {
                    let index = if vertical {
                        along * 500 + cross
                    } else {
                        cross * 500 + along
                    };
                    let pixel = image.as_slice()[index];
                    strip.extend_from_slice(&[pixel.r, pixel.g, pixel.b]);
                }
            }
            std::fs::write(
                format!(".local/tab-transition/native-{}.rgb", 26 * n + j),
                strip,
            )
            .unwrap();
            if matches!(j, 2 | 12 | 22) {
                clock += ms;
            }
        }
        ui.hide().unwrap();
        clock += 500;
    }
    println!("92 tab motion samples and 12 reduced motion samples, max error {max}, {worst}");
    assert!(max <= 1.);
}
