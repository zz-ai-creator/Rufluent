slint::slint! {
    #[edition = "1.19"]
    export { SliderGallery } from "../../gallery/only-slider.slint";
}
mod colors {
    slint::slint! {
        #[edition = "1.19"]
        export { ColorArea } from "../../gallery/only-color-area.slint";
    }
}
mod channels {
    slint::slint! {
        #[edition = "1.19"]
        export { Channels } from "../../gallery/only-channels.slint";
    }
}
fn main() -> Result<(), slint::PlatformError> {
    let mut args = std::env::args().skip(1);
    let page = args.next().unwrap();
    let rtl = args.next().unwrap() == "rtl";
    match page.as_str() {
        "slider" => {
            let ui = SliderGallery::new()?;
            ui.set_rtl(rtl);
            ui.run()
        }
        "color-area" => {
            let ui = colors::ColorArea::new()?;
            ui.set_rtl(rtl);
            ui.run()
        }
        "channels" => {
            let ui = channels::Channels::new()?;
            ui.set_rtl(rtl);
            ui.set_vertical(true);
            ui.run()
        }
        _ => panic!("Unknown page {page}"),
    }
}
