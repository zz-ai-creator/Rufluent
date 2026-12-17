use slint::ComponentHandle;
slint::slint! {
    #[edition = "1.19"]
    export { Spinners } from "../../gallery/only-spinner.slint";
}
fn main() -> Result<(), slint::PlatformError> {
    let mut args = std::env::args().skip(1);
    let ui = Spinners::new()?;
    ui.set_scheme(args.next().unwrap().parse().unwrap());
    ui.set_dark(args.next().unwrap() == "1");
    ui.set_rtl(args.next().unwrap() == "1");
    ui.set_reduced(args.next().unwrap() == "1");
    ui.set_phase(args.next().unwrap().parse().unwrap());
    let label = args.next().unwrap();
    if !label.is_ascii() {
        ui.set_family("Microsoft YaHei".into());
    }
    ui.set_label(label.into());
    ui.run()
}
