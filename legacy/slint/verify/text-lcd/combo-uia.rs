slint::slint! {
    #[edition = "1.19"]
    export { RLimitedEdit } from "../../base/inputs.slint";
    export { ComboSample, RTextEditing } from "../../gallery/only-combobox.slint";
}
mod dropdown {
    slint::slint! {
        #[edition = "1.19"]
        export { DropdownGallery } from "../../gallery/only-fluent-dropdown.slint";
    }
}

mod restricted {
    slint::slint! {
        #[edition = "1.19"]
        import { REditableCombobox } from "../../base/combobox.slint";
        export component Restricted inherits Window {
            width: 300px; height: 240px;
            in property <bool> rtl;
            for name[i] in ["Read only", "Disabled"]: REditableCombobox {
                x: 20px; y: 20px + i*60px; width: 250px;
                label: name; rtl: root.rtl; enabled: i == 0; read-only: i == 0;
                default-value: "Design";
                items: [{value:"Design",text:"Design"}];
            }
        }
    }
}
#[path = "../../host/editing.rs"]
mod editing;

fn main() -> Result<(), slint::PlatformError> {
    let mut args = std::env::args().skip(1);
    let page = args.next().unwrap();
    let rtl = args.next().unwrap() == "rtl";
    if page == "restricted" {
        let ui = restricted::Restricted::new()?;
        ui.set_rtl(rtl);
        ui.run()
    } else if page == "combobox" {
        let ui = ComboSample::new()?;
        editing::install(ui.global::<RTextEditing>());
        ui.set_rtl(rtl);
        ui.run()
    } else {
        let ui = dropdown::DropdownGallery::new()?;
        ui.set_rtl(rtl);
        ui.run()
    }
}
