use slint::ComponentHandle;
use std::path::PathBuf;

slint::slint! {
    #[edition="1.19"]
    export { Sample } from "../../.local/compound-button/sample.slint";
}

fn main() -> Result<(), slint::PlatformError> {
    let dir = PathBuf::from(std::env::args_os().nth(1).unwrap());
    let ui = Sample::new()?;
    ui.show()?;
    let window = ui.window();
    for percent in [100, 125, 150] {
        let scale_factor = percent as f32 / 100.;
        window.dispatch_event(slint::platform::WindowEvent::ScaleFactorChanged { scale_factor });
        window.set_size(slint::LogicalSize::new(1260., 2160.).to_physical(scale_factor));
        let image = window.take_snapshot()?;
        assert_eq!(
            (image.width(), image.height()),
            (1260 * percent / 100, 2160 * percent / 100)
        );
        std::fs::write(dir.join(format!("native-{percent}.rgba")), image.as_bytes()).unwrap();
    }
    Ok(())
}
