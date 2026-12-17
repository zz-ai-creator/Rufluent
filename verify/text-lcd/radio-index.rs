use slint::{platform::WindowEvent, ComponentHandle, ModelRc, VecModel};
#[path = "../../host/radio_index.rs"]
mod navigation;

slint::slint! {
    #[edition = "1.19"]
    import { RRadioGroupProvider, RadioOption, RadioIndex } from "../../base/radio.slint";
    export { RadioOption, RadioIndex }
    export component Probe inherits Window {
        width:240px; height:160px;
        in property<[RadioOption]> rows;
        in property<int> revision:-1;
        callback lookup(string,string)->RadioIndex;
        out property<bool> cached:group.using-index;
        out property<int> current:group.index;
        out property<string> chosen:group.value;
        group := RRadioGroupProvider {
            options:root.rows; model-revision:root.revision;
            navigation-index(v,f)=>{ return root.lookup(v,f); }
        }
    }
}

fn main() -> Result<(), slint::PlatformError> {
    let ui = Probe::new()?;
    ui.window().dispatch_event(WindowEvent::WindowActiveChanged(true));
    let rows: Vec<_> = (0..4097).map(|i| RadioOption {
        value:i.to_string().into(), disabled:i!=2048 && i!=4096, ..Default::default()
    }).collect();
    assert!(navigation::RadioNavigation::build(&[rows[0].clone(),rows[0].clone()]).is_err());
    let index = navigation::RadioNavigation::build(&rows).unwrap();
    ui.on_lookup(move |v,f| index.lookup(v,f));
    ui.set_revision(0);
    ui.set_rows(ModelRc::new(VecModel::from(rows)));
    slint::platform::update_timers_and_animations();
    assert!(ui.get_cached());
    assert_eq!(ui.get_current(),2048);
    use slint::platform::Key;
    for key in [Key::Tab, Key::RightArrow] {
        ui.window().dispatch_event(WindowEvent::KeyPressed { text:key.into() });
        ui.window().dispatch_event(WindowEvent::KeyReleased { text:key.into() });
    }
    assert_eq!(ui.get_chosen(),"4096");
    println!("4097 rows, duplicate detection, Tab and ArrowRight passed");
    Ok(())
}
