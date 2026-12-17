use slint::ComponentHandle;

slint::slint! {
    #[edition = "1.19"]
    export { MixedTags } from "../../gallery/only-tag-mixed.slint";
}

mod roles {
    slint::slint! {
        #[edition = "1.19"]
        import { RToolbar, RToolbarGroup } from "../../base/toolbar.slint";
        export component Roles inherits Window {
            width: 320px; height: 120px;
            in-out property <int> calls;
            title: "Calls " + calls;
            RToolbar {
                label: "Commands"; items: [{text:"Save"}];
                command(i) => { root.calls += i + 1; }
            }
            RToolbarGroup { y: 60px; label: "Section"; accessible-id: "section-1"; items: [{text:"Copy"}]; }
        }
    }
}

fn main() -> Result<(), slint::PlatformError> {
    let mode = std::env::args().nth(1).unwrap_or_default();
    if mode == "roles" {
        return roles::Roles::new()?.run();
    }
    let ui = MixedTags::new()?;
    ui.set_selectable(mode.starts_with("selectable"));
    ui.set_rtl(mode.ends_with("-rtl"));
    ui.run()
}
