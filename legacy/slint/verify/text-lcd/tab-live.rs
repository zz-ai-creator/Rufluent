use slint::ComponentHandle;
slint::slint! {
 #[edition = "1.19"]
 import { RTabList } from "../../base/tabs.slint";
 export component LiveTabs inherits Window {
    width:600px; height:400px; background:white;
    in property <bool> rtl;
    in property <bool> vertical;
    in property <string> choice:"A";
    out property <float> pos: tabs.indicator-position/1px;
    out property <float> extent: tabs.indicator-size/1px;
    tabs := RTabList {
        x:32px; y:32px; width:root.vertical ? 140px : 410px;
        items:[{value:"A",label:"Home"},{value:"B",label:"Workspace settings"},{value:"C",label:"View"}];
        vertical:root.vertical; rtl:root.rtl; selected-value:root.choice;
    }
 }
}
fn main() -> Result<(), slint::PlatformError> {
    assert_eq!(
        std::env::var("RUFLUENT_BACKGROUND_TEST").as_deref(),
        Ok("1")
    );
    assert_eq!(option_env!("SLINT_SCALE_FACTOR"), Some("1"));
    let mode = std::env::var("RUFLUENT_TAB_TRACE").unwrap();
    let ui = LiveTabs::new()?;
    ui.set_vertical(mode.starts_with('v'));
    ui.set_rtl(mode.ends_with('r'));
    let weak = ui.as_weak();
    let worker = std::thread::spawn(move || {
        for (delay, id) in [
            (450, "B"),
            (50, "C"),
            (420, "A"),
            (420, "B"),
            (420, "C"),
            (420, ""),
        ] {
            std::thread::sleep(std::time::Duration::from_millis(delay));
            weak.upgrade_in_event_loop(move |ui| {
                println!("step,{id},{},{}", ui.get_pos(), ui.get_extent());
                if id.is_empty() {
                    slint::quit_event_loop().unwrap();
                } else {
                    ui.set_choice(id.into());
                }
            })
            .unwrap();
        }
    });
    ui.run()?;
    worker.join().unwrap();
    Ok(())
}
