use i_slint_core::animations::{update_animations, Instant};
use slint::ComponentHandle;
slint::slint! {
    #[edition="1.19"]
    import { RAvatar, AvatarActive } from "../../base/avatar.slint";
    export component Probe inherits Window {
        width:144px; height:144px;
        in property <bool> reduced;
        in property <bool> active;
        in property <bool> unset-state;
        in property <int> size;
        in property <int> style-id;
        face := RAvatar {
            size:root.size; initials:"A"; reduced-motion: root.reduced;
            active:root.unset-state ? AvatarActive.unset : root.active ? AvatarActive.active : AvatarActive.inactive;
            effect:root.style-id == 0 ? ring : root.style-id == 1 ? shadow : ring-shadow;
        }
        out property <float> scale: face.visual-scale;
        out property <float> alpha: face.visual-opacity;
        out property <float> decoration: face.decoration-opacity;
        out property <float> shadow-outset: face.shadow-outset/1px;
        out property <float> outset: face.decoration-outset/1px;
    }
}
fn pacing(reduced: bool) {
    use slint::winit_030::{winit::event::WindowEvent, EventResult, WinitWindowAccessor};
    use std::{
        cell::RefCell,
        rc::Rc,
        time::{Duration, Instant},
    };
    let ui = Probe::new().unwrap();
    ui.set_size(96);
    ui.set_style_id(2);
    ui.set_reduced(reduced);
    let events = Rc::new(RefCell::new(Vec::new()));
    let capture = events.clone();
    ui.window().on_winit_window_event(move |_, event| {
        if matches!(event, WindowEvent::RedrawRequested) {
            capture.borrow_mut().push(Instant::now());
        }
        EventResult::Propagate
    });
    let starts = Rc::new(RefCell::new(Vec::new()));
    for step in 0..=6 {
        let starts = starts.clone();
        let weak = ui.as_weak();
        slint::Timer::single_shot(Duration::from_millis(350 + step * 700), move || {
            let ui = weak.unwrap();
            starts.borrow_mut().push(Instant::now());
            if step == 6 {
                ui.hide().unwrap();
            } else {
                ui.set_active(step % 2 == 0);
            }
        });
    }
    ui.run().unwrap();
    let mut intervals = Vec::new();
    let mut counts = Vec::new();
    assert_eq!(starts.borrow().len(), 7);
    for span in starts.borrow().windows(2) {
        let frames: Vec<_> = events
            .borrow()
            .iter()
            .copied()
            .filter(|t| *t >= span[0] && *t < span[1])
            .collect();
        counts.push(frames.len());
        intervals.extend(
            frames
                .windows(2)
                .map(|f| f[1].duration_since(f[0]).as_micros()),
        );
    }
    intervals.sort_unstable();
    println!("Winit redraw counts reduced={reduced}: {counts:?}");
    if !reduced {
        assert!(!intervals.is_empty());
        println!(
            "Redraw intervals in microseconds p50 {} p95 {}",
            intervals[intervals.len() / 2],
            intervals[intervals.len() * 95 / 100]
        );
    }
    assert!(counts.iter().all(|n| *n > 0));
}
fn main() {
    if let Some(mode) = std::env::args().nth(1) {
        return pacing(mode == "reduced");
    }
    let groups: serde_json::Value =
        serde_json::from_slice(&std::fs::read(".local/avatar-transition/react.json").unwrap())
            .unwrap();
    let mut clock = 1000;
    let mut count = 0;
    let mut changes = 0;
    let mut endpoints = std::collections::HashMap::new();
    for g in groups.as_array().unwrap() {
        let ui = Probe::new().unwrap();
        ui.set_reduced(g["reduced"].as_bool().unwrap());
        ui.set_size(g["size"].as_i64().unwrap() as i32);
        ui.set_style_id(match g["effect"].as_str().unwrap() {
            "ring" => 0,
            "shadow" => 1,
            "ring-shadow" => 2,
            _ => unreachable!(),
        });
        ui.show().unwrap();
        let values = || {
            [
                ui.get_scale(),
                ui.get_alpha(),
                ui.get_decoration(),
                ui.get_outset(),
            ]
        };
        update_animations(Instant::from_millis(clock));
        let _ = values();
        let snapshot = || ui.window().take_snapshot().unwrap().as_bytes().to_vec();
        let mut previous = snapshot();
        let mut elapsed = 0;
        let mut active = false;
        for row in g["rows"].as_array().unwrap() {
            let target = row["active"].as_bool().unwrap();
            if active != target {
                active = target;
                clock += elapsed;
                update_animations(Instant::from_millis(clock));
                ui.set_active(active);
                i_slint_core::properties::ChangeTracker::run_change_handlers();
                let _ = values();
            }
            update_animations(Instant::from_millis(clock + row["ms"].as_u64().unwrap()));
            for (i, v) in values().iter().enumerate() {
                let expected = row["values"][i].as_f64().unwrap() as f32;
                assert!(
                    (v - expected).abs() < if i == 3 { 0.04 } else { 0.002 },
                    "{row} index {i} got {v}"
                );
            }
            let ms = row["ms"].as_u64().unwrap();
            elapsed = ms;
            let key = (ui.get_size(), ui.get_style_id(), active);
            if ui.get_reduced() {
                assert!(
                    snapshot() == endpoints[&key],
                    "Reduced motion did not reach the endpoint"
                );
            } else if row["index"].as_u64().unwrap() >= 2 {
                let frame = snapshot();
                if ms == 0 {
                    assert!(frame == previous, "Jump at reversal {row}");
                }
                previous = frame;
            } else if matches!(ms, 0 | 200 | 500) {
                let frame = snapshot();
                assert_eq!(
                    frame == previous,
                    ms == 0,
                    "Unexpected visual change at {ms} ms for {key:?}"
                );
                if ms == 500 {
                    endpoints.insert(key, frame.clone());
                }
                previous = frame;
            }
            count += 1;
        }
        let mut unset_frame = None;
        let mut was_unset = false;
        for step in g["changes"].as_array().unwrap() {
            clock += 1000;
            update_animations(Instant::from_millis(clock));
            ui.set_unset_state(step["state"] == "unset");
            ui.set_active(step["state"] == "active");
            ui.set_style_id(match step["appearance"].as_str().unwrap() {
                "ring" => 0,
                "shadow" => 1,
                "ring-shadow" => 2,
                _ => unreachable!(),
            });
            i_slint_core::properties::ChangeTracker::run_change_handlers();
            let _ = (values(), ui.get_shadow_outset());
            for frame in step["frames"].as_array().unwrap() {
                update_animations(Instant::from_millis(clock + frame["ms"].as_u64().unwrap()));
                let mut actual = values();
                if frame["ring"] == false && frame["shadow"] == true {
                    actual[3] = ui.get_shadow_outset();
                }
                for (i, v) in actual.iter().enumerate() {
                    let expected = frame["values"][i].as_f64().unwrap() as f32;
                    assert!(
                        (v - expected).abs() < if i == 3 { 0.04 } else { 0.002 },
                        "{} {} {frame} index {i} got {v}",
                        step["state"],
                        step["appearance"]
                    );
                }
                if frame["shadow"] == true {
                    assert!(
                        (ui.get_shadow_outset() - frame["shadowOutset"].as_f64().unwrap() as f32)
                            .abs()
                            < 0.04,
                        "{frame} shadow got {}",
                        ui.get_shadow_outset()
                    );
                }
                let image = snapshot();
                if ui.get_unset_state() {
                    assert!(
                        image == *unset_frame.get_or_insert_with(|| image.clone()),
                        "Returning to unset left a transient decoration"
                    );
                } else if (was_unset && ui.get_active()) || ui.get_reduced() || frame["ms"] == 500 {
                    let key = (ui.get_size(), ui.get_style_id(), ui.get_active());
                    // Some appearances are visited before their independent sequence.
                    if let Some(expected) = endpoints.get(&key) {
                        assert!(
                            &image == expected,
                            "Wrong rendered endpoint for {key:?} at {frame}"
                        );
                    }
                }
                changes += 1;
            }
            was_unset = ui.get_unset_state();
        }
        ui.hide().unwrap();
        clock += 1000;
    }
    assert_eq!(count, 747);
    assert_eq!(changes, 936);
    println!("{count} motion samples and {changes} state and appearance samples passed");
}
