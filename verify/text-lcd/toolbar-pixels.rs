use slint::{
    platform::{PointerEventButton, WindowEvent},
    ComponentHandle, LogicalPosition,
};

slint::slint! {
    #[edition = "1.19"]
    export { ToolbarAppearanceGallery } from "../../gallery/only-toolbar-appearance.slint";
}

fn main() {
    assert_eq!(std::env::var("RUFLUENT_BACKGROUND_TEST").as_deref(), Ok("1"));
    let dpi: u32 = std::env::args().nth(1).unwrap().parse().unwrap();
    assert!(matches!(dpi, 100 | 125 | 150 | 200));
    // Slint macros read the scale at build time. Track it in Cargo's dep-info.
    assert_eq!(option_env!("SLINT_SCALE_FACTOR").unwrap_or("1").parse::<f32>().unwrap(), dpi as f32 / 100.);
    let suffix = if dpi == 100 { String::new() } else { format!("-{dpi}") };
    for scheme in 0..9 {
        let ui = ToolbarAppearanceGallery::new().unwrap();
        ui.set_scheme(scheme);
        ui.set_reduced_motion(true);
        ui.show().unwrap();
        let w = ui.window();
        let save = |frame| {
            let image = w.take_snapshot().unwrap();
            assert_eq!((image.width(), image.height()), (680 * dpi / 100, 228 * dpi / 100));
            std::fs::write(format!(".local/toolbar-pixels{suffix}/{scheme}-{frame}.rgba"), image.as_bytes()).unwrap();
        };
        let outside = LogicalPosition::new(4., 4.);
        w.dispatch_event(WindowEvent::PointerMoved { position: outside });
        save(0);
        for target in 0..12 {
            let x = [170., 270., 400., 490.][target % 4];
            let position = LogicalPosition::new(x, (46 + target / 4 * 64) as f32);
            let button = PointerEventButton::Left;
            w.dispatch_event(WindowEvent::PointerMoved { position });
            save(1 + target * 2);
            w.dispatch_event(WindowEvent::PointerPressed { position, button });
            save(2 + target * 2);
            w.dispatch_event(WindowEvent::PointerMoved { position: outside });
            w.dispatch_event(WindowEvent::PointerReleased { position: outside, button });
        }
        ui.hide().unwrap();
    }
}
