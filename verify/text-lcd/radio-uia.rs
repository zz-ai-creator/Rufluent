mod replay;
use i_slint_core::accessibility::{
    accessible_descendents, accessible_focus_delegate_position, nearest_accessible_item,
    AccessibleStringProperty,
};
use slint::{ComponentHandle, ModelRc, VecModel};
#[path = "../../host/radio_index.rs"]
mod navigation;

slint::slint! {
    #[edition = "1.19"]
    import { RRadioGroup, RadioOption, RadioIndex } from "../../base/radio.slint";
    export { RadioOption, RadioIndex }
    export component Probe inherits Window {
        width:240px; height:160px; background:white;
        in property<string> delegated;
        out property<int> changes;
        title:"RadioUia/" + delegated + "/" + group.value + "/" + changes;
        in property<[RadioOption]> rows;
        in property<int> revision:-1;
        callback lookup(string,string)->RadioIndex;
        out property<bool> cached:group.using-index;
        out property<int> current:group.index;
        out property<string> chosen:group.value;
        in property<bool> rtl;
        out property<bool> ring:group.show-focus;
        out property<float> top:group.scroll-top/1px;
        out property<float> total:group.scroll-height/1px;
        group := RRadioGroup {
            width:240px; height:160px; scrollable:true; rtl:root.rtl;
            selected(v)=>{root.changes+=1;}
            label:"Choices"; options:root.rows; model-revision:root.revision;
            navigation-index(v,f)=>{ return root.lookup(v,f); }
        }
    }
}

fn main() -> Result<(), slint::PlatformError> {
    assert_eq!(std::env::var("RUFLUENT_BACKGROUND_TEST").as_deref(),Ok("1"));
    let mut args=std::env::args().skip(1);
    let count:i32=args.next().unwrap().parse().unwrap();
    let ui=Probe::new()?;
    ui.set_rtl(args.next().unwrap()=="true");
    let rows:Vec<_> = (0..count).map(|i|RadioOption{
        label:format!("Item {i}").into(),value:i.to_string().into(),
        disabled:![0,1,4,5,count/2,count-1].contains(&i),..Default::default()
    }).collect();

    let nav=navigation::RadioNavigation::build(&rows).unwrap();
    ui.on_lookup(move |v,f|nav.lookup(v,f));
    ui.set_revision(0);
    ui.set_rows(ModelRc::new(VecModel::from(rows)));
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
    replay::replay(ui, ".local/radio-uia".into(), args.next().unwrap(), 140)
}
