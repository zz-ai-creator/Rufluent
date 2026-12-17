mod replay;
slint::slint! {
    #[edition = "1.19"]
    export { InputButtons } from "../../gallery/only-button-input.slint";
}
fn main() -> Result<(), slint::PlatformError> {
    let mut args = std::env::args().skip(1);
    let dir = args.next().unwrap().into();
    let run = args.next().unwrap();
    let ui = InputButtons::new()?;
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
    ui.set_mode(args.next().unwrap().parse().unwrap());
    ui.set_scheme(args.next().unwrap().parse().unwrap());
    ui.set_scale(args.next().unwrap().parse().unwrap());
    replay::replay(ui, dir, run, 75)
}
