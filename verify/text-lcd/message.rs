mod replay;
mod standard {
    slint::slint! {
        #[edition = "1.19"]
        export { MessageGallery } from "../../gallery/only-message-bar.slint";
    }
}
mod provider {
    slint::slint! {
        #[edition = "1.19"]
        export { MessageGallery } from "../../gallery/only-message-provider.slint";
    }
}

fn main() -> Result<(), slint::PlatformError> {
    let mut args = std::env::args().skip(1);
    let dir = args.next().unwrap().into();
    let run = args.next().unwrap();
    let suite = args.next().unwrap();
    let scheme = args.next().unwrap().parse::<i32>().unwrap();
    let rtl = args.next().unwrap() == "1";
    if suite == "message-provider" {
        let ui = provider::MessageGallery::new()?;
        ui.set_scheme(scheme);
        ui.set_rtl(rtl);
        replay::replay(ui, dir, run, 90)
    } else {
        let ui = standard::MessageGallery::new()?;
        ui.set_dark(scheme == 1);
        ui.set_rtl(rtl);
        replay::replay(ui, dir, run, 90)
    }
}
