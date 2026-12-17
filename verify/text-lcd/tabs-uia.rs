mod replay;
use i_slint_core::accessibility::{
    accessible_descendents, accessible_focus_delegate_position, nearest_accessible_item,
    AccessibleStringProperty,
};
use slint::ComponentHandle;
slint::slint! {
    #[edition = "1.19"]
    import { RTabList } from "../../base/tabs.slint";
    export component TabsUia inherits Window {
        in property <string> delegated; title: "TabsUia/" + delegated + "/" + round(group.indicator-position / 1px) + "/" + round(group.indicator-size / 1px);
        width: 500px; height: 320px;
        in property <bool> rtl;
        in property <bool> vertical;
        in property <bool> auto-select;
        group := RTabList {
            x: 16px; y: 16px; width: root.vertical ? 140px : 460px;
            rtl: root.rtl; vertical: root.vertical; select-on-focus: root.auto-select;
            aria-label: "Pages"; selected-value: "B";
            items: [{value:"A",label:"A"},{value:"B",label:"B"},{value:"C",label:"C",disabled:true},{value:"D",label:"D"}];
        }
    }
}
fn main() -> Result<(), slint::PlatformError> {
    assert_eq!(
        std::env::var("RUFLUENT_BACKGROUND_TEST").as_deref(),
        Ok("1")
    );
    let ui = TabsUia::new()?;
    let mut args = std::env::args().skip(1);
    ui.set_rtl(args.next().unwrap() == "1");
    ui.set_vertical(args.next().unwrap() == "1");
    ui.set_auto_select(args.next().unwrap() == "1");
    let weak = ui.as_weak();
    let timer = slint::Timer::default();
    timer.start(
        slint::TimerMode::Repeated,
        std::time::Duration::from_millis(20),
        move || {
            let Some(ui) = weak.upgrade() else { return };
            let inner = i_slint_core::window::WindowInner::from_pub(ui.window());
            let name = inner
                .focus_item
                .borrow()
                .upgrade()
                .and_then(|item| {
                    let parent = nearest_accessible_item(item);
                    let pos = accessible_focus_delegate_position(&parent)?;
                    let child = accessible_descendents(&parent).nth(pos)?;
                    child.accessible_string_property(AccessibleStringProperty::Label)
                })
                .unwrap_or_default();
            if ui.get_delegated() != name {
                ui.set_delegated(name);
            }
        },
    );
    replay::replay(ui, ".local/tabs-uia".into(), args.next().unwrap(), 400)
}
