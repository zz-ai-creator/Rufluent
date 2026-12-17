use slint::ComponentHandle;

slint::slint! {
    #[edition = "1.19"]
    export { ToolbarGallery } from "../../gallery/only-toolbar.slint";
}

fn main() -> Result<(), slint::PlatformError> {
    let mode = std::env::args().nth(1).unwrap_or_default();
    let ui = ToolbarGallery::new()?;
    ui.set_vertical(mode.starts_with("column"));
    ui.set_rtl(mode.ends_with("-rtl"));
    ui.run()
}
