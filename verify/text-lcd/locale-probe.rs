#[path = "../../host/locale.rs"]
mod locale;
use slint::ComponentHandle;
use std::{fs, path::PathBuf};
slint::slint! {
    #[edition="1.19"]
    export { LocaleDemo, FluentFonts } from "../../gallery/only-locale.slint";
}
mod data {
    slint::slint! {
        #[edition="1.19"]
        export { LocaleData } from "../../reference/locale-data.slint";
    }
}

fn main() -> Result<(), slint::PlatformError> {
    let dir = PathBuf::from(std::env::args().nth(1).unwrap());
    if std::env::args().nth(2).as_deref() == Some("data") {
        let ui = data::LocaleData::new()?;
        ui.show()?;
        let scale_factor: f32 = std::env::var("SLINT_SCALE_FACTOR").unwrap().parse().unwrap();
        ui.window().dispatch_event(slint::platform::WindowEvent::ScaleFactorChanged { scale_factor });
        ui.window().set_size(slint::LogicalSize::new(560., 750.).to_physical(scale_factor));
        assert_eq!(ui.window().scale_factor(), scale_factor);
        let image = ui.window().take_snapshot()?;
        fs::write(dir.with_extension("rgba"), image.as_bytes()).unwrap();
        fs::write(dir.with_extension("size"), format!("{} {}", image.width(), image.height())).unwrap();
        ui.invoke_replace_text();
        let replaced = ui.window().take_snapshot()?;

        ui.invoke_restore_text();
        let restored = ui.window().take_snapshot()?;
        assert!(image.as_bytes() == restored.as_bytes(), "Original layout did not return");
        ui.invoke_replace_text();
        ui.invoke_clear_hints();
        let cleared = ui.window().take_snapshot()?;
        let differences = replaced.as_bytes().iter().zip(cleared.as_bytes())
            .filter(|(a,b)| a != b).count();
        fs::write(dir.with_extension("changed"), differences.to_string()).unwrap();
        assert!(image.as_bytes() != replaced.as_bytes(), "Text replacement did not repaint");
        assert_eq!(differences, 0, "Stale typesetting data affected updated text");
        return ui.hide();
    }
    let settings = locale::SystemText::detect();
    let ui = LocaleDemo::new()?;
    locale::install_system_text!(ui.global::<FluentFonts>(), settings);
    assert_eq!(ui.get_system_lang().as_str(), settings.language);
    let sample = "你好，Rufluent！项目自动保存";
    let face = locale::first_supported(
        &["Rufluent missing 123", "Segoe UI", settings.simplified],
        sample,
    )
    .unwrap();
    assert_eq!(face, settings.simplified);
    assert!(!locale::supports("Rufluent missing 123", sample));
    assert!(locale::supports(face, sample));
    let mut log = format!("{settings:?}\n");
    ui.show()?;
    for (i, lang) in ["", "en-US", "zh-CN"].iter().enumerate() {
        ui.set_app_lang((*lang).into());
        let families = ui.get_faces();
        if i > 0 {
            assert_eq!(families.as_str(), format!("{face}|{face}|{face}|Segoe UI"));
        }
        log.push_str(&format!("{lang} {families}\n"));
        let image = ui.window().take_snapshot()?;
        assert_eq!((image.width(), image.height()), (480, 242));
        fs::write(dir.join(format!("{i}.rgba")), image.as_bytes()).unwrap();
    }
    fs::write(dir.join("report.txt"), log).unwrap();
    ui.hide()
}
