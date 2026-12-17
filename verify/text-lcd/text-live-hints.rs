#[allow(dead_code)]
#[path = "../../host/avatar.rs"]
mod avatar;
use slint::ComponentHandle;
use std::fs;
use std::path::PathBuf;

slint::slint! {
    #[edition="1.19"]
    export { LiveHints, RAvatarDefaults } from "../../.local/text-live-hints/original.slint";
}
mod clean {
    slint::slint! {
        #[edition="1.19"]
        export { LiveHints, RAvatarDefaults } from "../../.local/text-live-hints/clean.slint";
    }
}
fn main() -> Result<(), slint::PlatformError> {
    let dir = PathBuf::from(std::env::args().nth(1).unwrap());
    let original = LiveHints::new()?;
    let clean = clean::LiveHints::new()?;
    install_avatar_defaults!(original.global::<RAvatarDefaults>());
    install_avatar_defaults!(clean.global::<clean::RAvatarDefaults>());
    for window in [original.window(), clean.window()] {
        window.show()?;
    }
    for percent in [100, 125, 150] {
        let scale_factor = percent as f32 / 100.;
        for window in [original.window(), clean.window()] {
            window
                .dispatch_event(slint::platform::WindowEvent::ScaleFactorChanged { scale_factor });
            window.set_size(slint::LogicalSize::new(300., 240.).to_physical(scale_factor));
        }
        let save = |window: &slint::Window, name: &str| -> Result<(), slint::PlatformError> {
            let image = window.take_snapshot()?;
            assert_eq!(
                (image.width(), image.height()),
                (3 * percent, 240 * percent / 100)
            );
            fs::write(dir.join(format!("{name}-{percent}.rgba")), image.as_bytes()).unwrap();
            Ok(())
        };
        save(original.window(), "original")?;
        assert_eq!(original.get_avatar_letters().as_str(), "");
        assert_eq!(original.get_persona_letters().as_str(), "");
        assert_eq!(
            original.get_palette(),
            avatar::color_index("姓名 Alice") as i32 + 1
        );
        let stable = original.get_stable_palette();
        assert_eq!(stable, avatar::color_index("member-1") as i32 + 1);
        original.invoke_change();
        assert_eq!(original.get_stable_palette(), stable);
        for id in ["member-2", "", "𠀀🚀", "member-1"] {
            original.set_identity(id.into());
            assert_eq!(
                original.get_stable_palette(),
                avatar::color_index(id) as i32 + 1
            );
        }
        assert_eq!(
            original.get_palette(),
            avatar::color_index("Alice") as i32 + 1
        );
        assert_eq!(original.get_avatar_letters().as_str(), "A");
        assert_eq!(original.get_persona_letters().as_str(), "A");
        save(original.window(), "changed")?;
        save(clean.window(), "clean")?;
        original.invoke_restore();
        save(original.window(), "restored")?;
    }
    clean.hide()?;
    original.hide()
}
