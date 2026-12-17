use slint::ComponentHandle;

mod checkbox {
    slint::slint! {
        #[edition = "1.19"]
        export { CheckboxGallery } from "../../gallery/only-checkbox.slint";
    }
}

mod switch {
    slint::slint! {
        #[edition = "1.19"]
        export { SwitchGallery } from "../../gallery/only-switch.slint";
    }
}

fn main() -> Result<(), slint::PlatformError> {
    match std::env::args().nth(1).as_deref() {
        Some("checkbox") => checkbox::CheckboxGallery::new()?.run(),
        Some("switch") => switch::SwitchGallery::new()?.run(),
        _ => panic!("expected checkbox or switch"),
    }
}
