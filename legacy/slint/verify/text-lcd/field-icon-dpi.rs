use slint::{platform::WindowEvent, ComponentHandle, LogicalSize};

slint::slint! {
    #[edition="1.19"]
    export { FieldIconProbe } from "../field-icons.slint";
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let ui = FieldIconProbe::new()?;
    if let Some(path) = std::env::args().nth(2) {
        ui.set_custom_path(path.into());
    }
    ui.show()?;
    let scale_factor = std::env::var("SLINT_SCALE_FACTOR")?.parse::<f32>()?;
    let size = LogicalSize::new(768., 432.).to_physical(scale_factor);
    ui.window()
        .dispatch_event(WindowEvent::ScaleFactorChanged { scale_factor });
    ui.window().set_size(size);
    let image = ui.window().take_snapshot()?;
    assert_eq!((image.width(), image.height()), (size.width, size.height));
    std::fs::write(std::env::args_os().nth(1).unwrap(), image.as_bytes())?;
    ui.hide()?;
    Ok(())
}
