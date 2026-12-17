slint::slint! {
    #[edition = "1.19"]
    export { SpinGallery } from "../../gallery/only-spin.slint";
}

mod values {
    slint::slint! {
        #[edition = "1.19"]
        export { SpinValueGallery } from "../../gallery/only-spin-value.slint";
    }
}

mod editors {
    slint::slint! {
        #[edition = "1.19"]
        import { RInput } from "../../base/field.slint";
        import { RTextArea } from "../../base/inputs.slint";
        export component Editors inherits Window {
            title: "Spin/Editors";
            width: 360px; height: 280px;
            VerticalLayout {
                RInput { label: "Name"; value: "Alpha"; }
                RTextArea { label: "Notes"; value: "Beta"; }
                RInput { label: "Locked"; value: "Gamma"; read-only: true; }
                RInput { label: "Secret"; value: "private-value"; input-type: password; }
            }
        }
    }
}

fn main() -> Result<(), slint::PlatformError> {
    if std::env::args().nth(1).as_deref() == Some("editors") {
        return editors::Editors::new()?.run();
    }
    if std::env::args().nth(1).as_deref() == Some("values") {
        let ui = values::SpinValueGallery::new()?;
        ui.set_upper(1e30);
        ui.set_lower(-1e30);
        return ui.run();
    }
    SpinGallery::new()?.run()
}
