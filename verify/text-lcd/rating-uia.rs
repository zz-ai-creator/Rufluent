mod replay;
use i_slint_core::accessibility::{
    accessible_descendents, accessible_focus_delegate_position, nearest_accessible_item,
    AccessibleStringProperty,
};
use slint::ComponentHandle;
slint::slint! {
    #[edition = "1.19"]
    import { RRating } from "../../base/rating.slint";
    export component RatingUia inherits Window {
        width:240px; height:192px;
        in property<bool> wrapped;
        in property<string> delegated;
        in property<bool> rtl;
        in property<bool> controlled;
        out property<string> events;
        title:"RatingUia/" + delegated + "/" + events;
        function record(s:string) { events += (events == "" ? "" : ",") + s; }
        RRating {
            x:16px; y:16px; width:root.wrapped ? 61px : 140px; height:self.preferred-height;
            label:"Score"; half:true; default-value:3.5; rtl:root.rtl; controlled:root.controlled;
            selected(v)=>{root.record("Score="+v);}
        }
        RRating {
            x:16px; y:root.wrapped ? 116px : 72px; width:root.wrapped ? 61px : 112px; height:self.preferred-height;
            label:"Rank"; maximum:4; rtl:root.rtl; controlled:root.controlled;
            item-labels:["评分 1","评分 2","评分 3","评分 4"];
            selected(v)=>{root.record("Rank="+v);}
        }
    }
}
fn main() -> Result<(), slint::PlatformError> {
    assert_eq!(std::env::var("RUFLUENT_BACKGROUND_TEST").as_deref(),Ok("1"));
    let mut args=std::env::args().skip(1);
    let ui=RatingUia::new()?;
    ui.set_rtl(args.next().unwrap()=="true");
    ui.set_controlled(args.next().unwrap()=="true");
    ui.set_wrapped(args.next().unwrap()=="true");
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
    replay::replay(ui, ".local/rating-uia".into(), args.next().unwrap(), 150)
}
