use slint::ComponentHandle;
mod replay;
slint::slint! {
    #[edition = "1.19"]
    export { ListExample } from "../../gallery/only-list.slint";
    export { ListSelection } from "../../base/list.slint";
}
fn main() -> Result<(), slint::PlatformError> {
    assert_eq!(
        std::env::var("RUFLUENT_BACKGROUND_TEST").as_deref(),
        Ok("1")
    );
    let mut args = std::env::args().skip(1);
    let ui = ListExample::new()?;
    // Track the proc macro's environment in Cargo even when this source is unchanged.
    const BUILD_SCALE: Option<&str> = option_env!("SLINT_SCALE_FACTOR");
    let scale_factor = std::env::var("SLINT_SCALE_FACTOR")
        .unwrap()
        .parse()
        .unwrap();
    ui.window()
        .dispatch_event(slint::platform::WindowEvent::ScaleFactorChanged { scale_factor });
    assert_eq!(
        ui.window().scale_factor(),
        scale_factor,
        "build scale: {BUILD_SCALE:?}"
    );
    ui.set_dark(args.next().unwrap() == "1");
    ui.set_rtl(args.next().unwrap() == "1");
    ui.set_mode(match args.next().unwrap().as_str() {
        "none" => ListSelection::None,
        "single" => ListSelection::Single,
        "multiselect" => ListSelection::Multiselect,
        _ => panic!("unknown list selection"),
    });
    ui.set_composite(true);
    ui.set_with_actions(true);
    let run = args.next().unwrap();
    replay::replay(ui, args.next().unwrap().into(), run, 100)
}
