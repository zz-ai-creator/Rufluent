mod replay;
slint::slint! {
    #[edition = "1.19"]
    export { SplitNavSample } from "../../gallery/only-nav-split.slint";
}
fn main() -> Result<(), slint::PlatformError> {
    let mut args = std::env::args().skip(1);
    let dir = args.next().unwrap().into();
    let run = args.next().unwrap();
    let ui = SplitNavSample::new()?;
    let nested = args.next().unwrap() == "nav-nested";
    ui.set_nested(nested);
    ui.set_dark(args.next().unwrap() == "1");
    ui.set_small(args.next().unwrap() == "1");
    ui.set_rtl(args.next().unwrap() == "1");
    ui.set_slots(args.next().unwrap().into());
    ui.set_mode(args.next().unwrap().parse().unwrap());
    replay::replay(ui, dir, run, if nested { 430 } else { 200 })
}
