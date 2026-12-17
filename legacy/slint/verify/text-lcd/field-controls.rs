use slint::ComponentHandle;

slint::slint! {
    #[edition = "1.19"]
    export { FieldControls } from "../../gallery/only-field-controls.slint";
}

fn main() -> Result<(), slint::PlatformError> {
    let mut args = std::env::args().skip(1);
    let ui = FieldControls::new()?;
    ui.set_scheme(args.next().unwrap().parse().unwrap());
    ui.set_error(args.next().unwrap() == "1");
    ui.run()
}
