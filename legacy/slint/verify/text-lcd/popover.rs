mod replay;

slint::slint! {
    #[edition = "1.19"]
    export { PopExample } from "../../gallery/only-popover.slint";
}

fn main() -> Result<(), slint::PlatformError> {
    let mut args = std::env::args().skip(1);
    let ui = PopExample::new()?;
    ui.set_dark(args.next().unwrap() == "1");
    ui.set_rtl(args.next().unwrap() == "1");
    ui.set_mode(args.next().unwrap().into());
    ui.set_appearance(match args.next().unwrap().as_str() {
        "normal" => PopoverAppearance::Normal,
        "brand" => PopoverAppearance::Brand,
        "inverted" => PopoverAppearance::Inverted,
        _ => panic!("invalid appearance"),
    });
    ui.set_size(match args.next().unwrap().as_str() {
        "small" => PopoverSize::Small,
        "medium" => PopoverSize::Medium,
        "large" => PopoverSize::Large,
        _ => panic!("invalid popover size"),
    });
    let dir = args.next().unwrap();
    let run = args.next().unwrap();
    if let Some(trap) = args.next() {
        ui.set_trap(trap == "1");
        ui.set_dual(true);
        ui.set_surface_label("Options".into());
    }
    replay::replay(ui, dir.into(), run, 120)
}
