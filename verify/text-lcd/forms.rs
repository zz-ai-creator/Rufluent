use slint::ComponentHandle;
mod labels {
    slint::slint! {
     #[edition = "1.19"]
     export { Labels } from "../../gallery/only-label.slint";
    }
}
mod wrap {
    slint::slint! {
     #[edition = "1.19"]
     export { WrapDemo } from "../../gallery/only-field-wrap.slint";
    }
}
mod themes {
    slint::slint! {
     #[edition = "1.19"]
     export { FormGallery } from "../../gallery/only-field-themes.slint";
    }
}
fn main() -> Result<(), slint::PlatformError> {
    let mut args = std::env::args().skip(1);
    let kind = args.next().unwrap();
    let scheme = args.next().unwrap().parse().unwrap();
    let variant = args.next().unwrap();
    match kind.as_str() {
        "label" => {
            let ui = labels::Labels::new()?;
            ui.set_scheme(scheme);
            ui.set_rtl(variant == "1");
            ui.run()
        }
        "field-wrap" | "field-messages" => {
            let ui = wrap::WrapDemo::new()?;
            ui.set_scheme(scheme);
            ui.set_rtl(variant == "1");
            ui.set_horizontal(args.next().unwrap() == "1");
            ui.set_messages(kind == "field-messages");
            ui.run()
        }
        "field-themes" => {
            use themes::InputAppearance::*;
            let ui = themes::FormGallery::new()?;
            ui.set_start(scheme);
            ui.set_appearance(match variant.as_str() {
                "outline" => Outline,
                "underline" => Underline,
                "filled-darker" => FilledDarker,
                "filled-lighter" => FilledLighter,
                "filled-darker-shadow" => FilledDarkerShadow,
                "filled-lighter-shadow" => FilledLighterShadow,
                _ => panic!("Unsupported input appearance"),
            });
            ui.run()
        }
        _ => panic!("Unknown form gallery"),
    }
}
