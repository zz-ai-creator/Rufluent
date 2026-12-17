use slint::ComponentHandle;
use std::io::{self, Write};
slint::slint! {
 #[edition = "1.19"]
 export { IconMemory } from "../../.local/icon-memory.slint";
}
fn main() -> Result<(), slint::PlatformError> {
    assert_eq!(
        std::env::var("RUFLUENT_BACKGROUND_TEST").as_deref(),
        Ok("1")
    );
    assert_eq!(option_env!("SLINT_SCALE_FACTOR"), Some("1.25"));
    let ui = IconMemory::new()?;
    ui.window()
        .dispatch_event(slint::platform::WindowEvent::ScaleFactorChanged { scale_factor: 1.25 });
    ui.show()?;
    ui.window().set_size(slint::LogicalSize::new(480., 480.));
    let args: Vec<_> = std::env::args().collect();
    let count: i32 = args[1].parse().unwrap();
    ui.set_enhanced(args[2] == "1");
    let cycle = args.get(3).is_some_and(|arg| arg == "cycle");
    if !cycle {
        ui.set_count(count);
    }
    let mut previous = 0;
    let cycles: i32 = args[4].parse().unwrap();
    assert!(matches!(cycles, 30 | 120));
    for i in 0..=2 * cycles {
        let visible = if cycle && i % 2 == 0 { 0 } else { count };
        if cycle {
            ui.set_count(visible);
        }
        ui.set_tick(if cycle { i / 2 } else { i });
        let shot = ui.window().take_snapshot()?;
        assert_eq!((shot.width(), shot.height()), (600, 600));
        if cycle {
            assert_eq!(ui.get_created(), ((i + 1) / 2) * count);
            if visible == 0 {
                assert!(shot
                    .as_slice()
                    .iter()
                    .all(|p| p.r == 255 && p.g == 255 && p.b == 255));
            }
        }
        if cycle || matches!(i, 0 | 1 | 6 | 30 | 60) {
            let mut checksum = 0u64;
            for tile in 0..visible as usize {
                let start = (tile / 20) * 30 * 600 + tile % 20 * 30;
                let mut ink = 0;
                for y in 0..30 {
                    for x in 0..30 {
                        let p = shot.as_slice()[start + y * 600 + x];
                        ink += 255u64 - p.r as u64;
                        checksum = checksum.wrapping_mul(31).wrapping_add(p.r as u64);
                    }
                }
                assert!(ink > 1000);
            }
            if i == 1 && count > 0 {
                assert_ne!(checksum, previous);
            }
            previous = checksum;
            println!("{i} {checksum}");
            io::stdout().flush().unwrap();
            let mut ack = String::new();
            assert!(io::stdin().read_line(&mut ack).unwrap() > 0);
        }
    }
    ui.hide()
}
