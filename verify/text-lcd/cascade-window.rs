use slint::ComponentHandle;

slint::slint! {
    #[edition = "1.19"]
    export { CascadeGallery } from "../../gallery/only-cascade.slint";
}

fn main() -> Result<(), slint::PlatformError> {
    let ui = CascadeGallery::new()?;
    let args: Vec<_> = std::env::args().skip(1).collect();
    ui.set_dark(args[0] == "1");
    ui.set_edge(args[1] == "1");
    ui.set_rtl(args[2] == "1");
    ui.run()
}
