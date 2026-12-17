mod replay;

slint::slint! {
    #[edition = "1.19"]
    export { InfoExample } from "../../gallery/only-info.slint";
}

fn main() -> Result<(), slint::PlatformError> {
    let mut args = std::env::args().skip(1);
    let ui = InfoExample::new()?;
    ui.set_dark(args.next().unwrap() == "1");
    ui.set_rtl(args.next().unwrap() == "1");
    ui.set_required(args.next().unwrap() == "1");
    ui.set_standalone(args.next().unwrap() == "1");
    ui.set_top(args.next().unwrap().parse().unwrap());
    ui.set_size(match args.next().unwrap().as_str() {
        "small" => FieldSize::Small,
        "medium" => FieldSize::Medium,
        "large" => FieldSize::Large,
        _ => panic!("invalid field size"),
    });
    ui.set_info(std::env::var("VM_INFO_TEXT").unwrap().into());
    replay::replay(ui, args.next().unwrap().into(), args.next().unwrap(), 120)
}
