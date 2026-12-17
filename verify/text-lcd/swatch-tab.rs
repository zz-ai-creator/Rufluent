mod replay;
slint::slint! {
    #[edition = "1.19"]
    export { Swatches } from "../../gallery/only-swatch-grid.slint";
}
fn main() -> Result<(), slint::PlatformError> {
    let mut args = std::env::args().skip(1);
    let dir = args.next().unwrap().into();
    let run = args.next().unwrap();
    let ui = Swatches::new()?;
    ui.set_tab_mode(true);
    ui.set_dark(args.next().unwrap() == "1");
    ui.set_rtl(args.next().unwrap() == "1");
    ui.set_scale(match args.next().unwrap().as_str() {
        "extra-small" => 0,
        "small" => 1,
        "large" => 3,
        "medium" => 2,
        _ => panic!("Invalid swatch size"),
    });
    ui.set_forced(args.next().unwrap() == "1");
    replay::replay(ui, dir, run, 100)
}
