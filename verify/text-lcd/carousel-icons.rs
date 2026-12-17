mod replay;
slint::slint! {
    #[edition = "1.19"]
    export { CarouselExample } from "../../gallery/only-carousel.slint";
}
fn main() -> Result<(), slint::PlatformError> {
    let mut args = std::env::args().skip(1);
    let dir = args.next().unwrap().into();
    let run = args.next().unwrap();
    let ui = CarouselExample::new()?;
    ui.set_testing(true);
    let suite = args.next().unwrap();
    ui.set_rtl(args.next().unwrap() == "1");
    if suite == "carousel-icons" {
        ui.set_scheme(args.next().unwrap().parse().unwrap());
        return replay::replay(ui, dir, run, 120);
    }
    ui.set_resize(suite == "carousel-resize");
    ui.set_play(false);
    ui.set_wide(false);
    ui.set_dark(args.next().unwrap() == "1");
    ui.set_elevated(args.next().unwrap() == "1");
    ui.set_brand(args.next().unwrap() == "1");
    ui.set_circular(args.next().unwrap() == "1");
    ui.set_whitespace(args.next().unwrap() == "1");
    ui.set_batch(args.next().unwrap().parse().unwrap());
    ui.set_align(match args.next().unwrap().as_str() {
        "center" => CarouselAlign::Center,
        "start" => CarouselAlign::Start,
        "end" => CarouselAlign::End,
        _ => panic!("Unsupported alignment"),
    });
    let widths = args.map(|v| v.parse::<f32>().unwrap()).collect::<Vec<_>>();
    ui.set_widths(slint::ModelRc::new(slint::VecModel::from(widths)));
    replay::replay(ui, dir, run, 380)
}
