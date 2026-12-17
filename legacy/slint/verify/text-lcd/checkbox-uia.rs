mod replay;
// Track the compiler setting in Cargo even when the Slint macro reads it indirectly.
const BUILD_SCALE: Option<&str> = option_env!("SLINT_SCALE_FACTOR");
slint::slint! {
    #[edition = "1.19"]
    export { CheckboxGallery } from "../../gallery/only-checkbox.slint";
}
mod captions {
    slint::slint! {
        #[edition="1.19"]
        export { Captions } from "../../gallery/only-checkbox-wrap.slint";
    }
}
fn main() -> Result<(), slint::PlatformError> {
    assert_eq!(std::env::var("RUFLUENT_BACKGROUND_TEST").as_deref(),Ok("1"));
    let mut args=std::env::args().skip(1);
    let mode=args.next().unwrap();
    if mode=="--wrap" {
        use slint::ComponentHandle;
        let ui=captions::Captions::new()?;
        ui.show()?;
        ui.window().set_size(slint::LogicalSize::new(896.,480.));
        while let Some(scheme)=args.next() {
            ui.set_scheme(scheme.parse().unwrap());
            let lang=args.next().unwrap();
            ui.set_lang(lang.as_str().into());
            ui.set_label(args.next().unwrap().into());
            for rtl in [false,true] {
                ui.set_rtl(rtl);
                let image=ui.window().take_snapshot()?;
                std::fs::write(format!(".local/checkbox-wrap/{lang}-{rtl}-{scheme}.rgba"),image.as_bytes()).unwrap();
            }
        }
        return ui.hide();
    }
    let ui=CheckboxGallery::new()?;
    assert!(BUILD_SCALE.is_none(), "Rebuild the dynamic probe without SLINT_SCALE_FACTOR");
    ui.set_rtl(mode=="true");
    ui.set_wide(args.next().unwrap()=="true");

    replay::replay(ui, ".local/checkbox-uia".into(), args.next().unwrap(), 100)
}
