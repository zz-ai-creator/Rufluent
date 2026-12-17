mod replay;

slint::slint! {
    #[edition = "1.19"]
    export { FocusDemo } from "../../gallery/only-drawer-focus.slint";
}

fn main() -> Result<(), slint::PlatformError> {
    let mut args = std::env::args().skip(1);
    let ui = FocusDemo::new()?;
    let variant = args.next().unwrap().parse().unwrap();
    ui.set_variant(variant);
    let rtl = args.next().unwrap() == "1";
    ui.set_rtl(rtl);
    if rtl || variant >= 3 {
        ui.set_surface_label("Workspace".into());
    }
    ui.set_reduced_motion(true);
    replay::replay(ui, args.next().unwrap().into(), args.next().unwrap(), 150)
}
