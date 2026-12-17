use slint::ComponentHandle;
use std::{env, fs, path::PathBuf, time::Instant};
slint::slint! {
 #[edition = "1.19"]
 export { ImageGallery } from "../../gallery/only-image.slint";
 export { BitmapGallery } from "../../.local/image-window/bitmap.slint";
}
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let dir = PathBuf::from(env::args().nth(1).unwrap());
    let scale: f32 = env::var("SLINT_SCALE_FACTOR")?.parse()?;
    let mut id = 0;
    macro_rules! capture {
        ($ui:ident) => {{
            $ui.window()
                .dispatch_event(slint::platform::WindowEvent::ScaleFactorChanged {
                    scale_factor: scale,
                });
            let start_id = id;
            $ui.show()?;
            assert_eq!($ui.window().scale_factor(), scale);
            $ui.window().set_size(slint::LogicalSize::new(840., 708.));
            for rtl in [false, true] {
                for scheme in 0..9 {
                    for bordered in [false, true] {
                        for shadow in [false, true] {
                            $ui.set_rtl(rtl);
                            $ui.set_scheme(scheme);
                            $ui.set_bordered(bordered);
                            $ui.set_shadow(shadow);
                            let shot = $ui.window().take_snapshot()?;
                            assert_eq!(
                                (shot.width(), shot.height()),
                                ((840. * scale) as u32, (708. * scale) as u32)
                            );
                            fs::write(dir.join(format!("native-{id}.raw")), shot.as_bytes())?;
                            id += 1;
                        }
                    }
                }
            }
            // Keep the shadow mounted while changing its dependencies.
            // Compare to fresh mounts captured above, including RTL and LTR.
            for scheme in (0..9).rev() {
                let rtl = scheme % 2 == 0;
                let bordered = scheme % 3 == 0;
                $ui.set_scheme(scheme);
                $ui.set_rtl(rtl);
                $ui.set_bordered(bordered);
                let frame = $ui.window().take_snapshot()?;
                let index = start_id + 36 * (rtl as i32) + 4 * scheme + 2 * (bordered as i32) + 1;
                let expected = fs::read(dir.join(format!("native-{index}.raw")))?;
                assert!(
                    frame.as_bytes() == expected.as_slice(),
                    "Stale shadow in frame {index}"
                );
            }
            $ui.hide()?;
        }};
    }
    let memory = env::args().any(|v| v == "--memory");
    if memory || env::args().any(|v| v == "--perf") {
        let ui = ImageGallery::new()?;
        ui.window()
            .dispatch_event(slint::platform::WindowEvent::ScaleFactorChanged {
                scale_factor: scale,
            });
        ui.show()?;
        assert_eq!(ui.window().scale_factor(), scale);
        ui.window().set_size(slint::LogicalSize::new(840., 708.));
        if memory {
            ui.set_shadow(env::args().any(|v| v == "--shadow"));
            for _ in 0..8 {
                let shot = ui.window().take_snapshot()?;
                assert_eq!(
                    (shot.width(), shot.height()),
                    ((840. * scale) as u32, (708. * scale) as u32)
                );
            }
            println!("ready");
            std::io::stdin().read_line(&mut String::new())?;
            ui.hide()?;
            return Ok(());
        }
        let mut samples = [vec![], vec![]];
        let mut first = None;
        for on in [false, true, true, false] {
            ui.set_shadow(on);
            for i in 0..16 {
                let start = Instant::now();
                let shot = ui.window().take_snapshot()?;
                let ms = start.elapsed().as_secs_f64() * 1000.;
                assert_eq!(
                    (shot.width(), shot.height()),
                    ((840. * scale) as u32, (708. * scale) as u32)
                );
                if i >= 4 {
                    samples[on as usize].push(ms);
                }
                if i == 3 {
                    let base = first.get_or_insert_with(|| shot.as_bytes().to_vec());
                    assert_eq!(base.as_slice() != shot.as_bytes(), on);
                }
            }
        }
        for (i, s) in samples.iter_mut().enumerate() {
            s.sort_by(f64::total_cmp);
            println!("{scale},{i},{:.3},{:.3}", (s[11] + s[12]) / 2., s[22]);
        }
        ui.hide()?;
        return Ok(());
    }
    if !env::args().any(|v| v == "--alpha") {
        let svg = ImageGallery::new()?;
        capture!(svg);
    }
    let bitmap = BitmapGallery::new()?;
    bitmap.set_bitmap(slint::Image::load_from_path(&dir.join("landscape.png")).unwrap());
    capture!(bitmap);
    println!("Captured {id} frames");
    Ok(())
}
