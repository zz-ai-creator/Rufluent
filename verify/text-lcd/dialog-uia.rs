mod replay;

slint::slint! {
    #[edition = "1.19"]
    export { Demo } from "../../gallery/only-dialog-v9.slint";
}

fn main() -> Result<(), slint::PlatformError> {
    let mut args = std::env::args().skip(1);
    let ui = Demo::new()?;
    ui.set_mode(args.next().unwrap().parse().unwrap());
    let rtl = args.next().unwrap() == "1";
    ui.set_rtl(rtl);
    if rtl {
        ui.set_surface_label("Confirm changes".into());
        ui.set_description("Review before saving".into());
    }
    let keep = args.next().unwrap() == "1";
    ui.set_keep(keep);
    ui.set_retain_keyboard(keep);
    ui.set_reduced_motion(true);
    replay::replay(ui, args.next().unwrap().into(), args.next().unwrap(), 150)
}
