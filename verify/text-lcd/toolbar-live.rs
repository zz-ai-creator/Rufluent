use slint::{
    platform::{PointerEventButton, WindowEvent},
    ComponentHandle, LogicalPosition,
};
use std::{thread, time::Duration};

slint::slint! {
    #[edition = "1.19"]
    export { ToolbarAppearanceGallery } from "../../gallery/only-toolbar-appearance.slint";
}

fn main() -> Result<(), slint::PlatformError> {
    assert_eq!(std::env::var("RUFLUENT_BACKGROUND_TEST").as_deref(), Ok("1"));
    assert_eq!(option_env!("SLINT_SCALE_FACTOR"), Some("1"));
    let ui = ToolbarAppearanceGallery::new()?;
    ui.set_reduced_motion(std::env::args().nth(1).as_deref() == Some("reduced"));
    let weak = ui.as_weak();
    let worker = thread::spawn(move || {
        thread::sleep(Duration::from_millis(550));
        for i in 0..56 {
            weak.upgrade_in_event_loop(move |ui| {
                if i == 8 { println!("active"); }
                let position = LogicalPosition::new(170., 110.);
                let button = PointerEventButton::Left;
                let event = match i % 4 {
                    0 => WindowEvent::PointerMoved { position },
                    1 => WindowEvent::PointerPressed { position, button },
                    2 => WindowEvent::PointerReleased { position, button },
                    _ => WindowEvent::PointerMoved { position: LogicalPosition::new(4., 4.) },
                };
                ui.window().dispatch_event(event);
            }).unwrap();
            thread::sleep(Duration::from_millis(80));
        }
        for (delay,phase) in [(0,"settle"), (300,"idle"), (1200,"done")] {
            thread::sleep(Duration::from_millis(delay));
            weak.upgrade_in_event_loop(move |_| {
                println!("{phase}");
                if phase == "done" {
                    slint::Timer::single_shot(Duration::from_millis(150), || slint::quit_event_loop().unwrap());
                }
            }).unwrap();
        }
    });
    ui.run()?;
    worker.join().unwrap();
    Ok(())
}
