use slint::{platform::WindowEvent, ComponentHandle, ModelRc, VecModel};
#[path = "../../host/radio_index.rs"]
mod navigation;

slint::slint! {
    #[edition = "1.19"]
    import { RRadioGroup, RadioOption, RadioIndex } from "../../base/radio.slint";
    export { RadioOption, RadioIndex }
    export component Probe inherits Window {
        width:240px; height:160px; background:white;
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
            options:root.rows; model-revision:root.revision;
            navigation-index(v,f)=>{ return root.lookup(v,f); }
        }
    }
}

fn main() -> Result<(), slint::PlatformError> {
    assert_eq!(std::env::var("RUFLUENT_BACKGROUND_TEST").as_deref(),Ok("1"));
    use slint::platform::{Key,update_timers_and_animations};
    use std::time::Instant;
    let scale:f32=std::env::var("SLINT_SCALE_FACTOR").unwrap_or("1".into()).parse().unwrap();
    assert!(option_env!("SLINT_SCALE_FACTOR").is_none(),"compile without a fixed scale");
    let dpi=(scale*100.).round() as u32;
    let dir=if dpi==100 {".local/radio-viewport".to_string()}else{format!(".local/radio-viewport-{dpi}")};
    std::fs::create_dir_all(&dir).unwrap();
    for count in [257,4097] {
        for rtl in [false,true] {
            let ui = Probe::new()?;
            ui.set_rtl(rtl);
            ui.window().dispatch_event(WindowEvent::ScaleFactorChanged{scale_factor:scale});
            ui.show()?;
            ui.window().set_size(slint::LogicalSize::new(240.,160.));
            ui.window().dispatch_event(WindowEvent::WindowActiveChanged(true));
            let rows:Vec<_> = (0..count).map(|i|RadioOption{
                label:format!("Item {i}").into(),value:i.to_string().into(),
                disabled:![0,1,4,5,count/2,count-1].contains(&i),..Default::default()
            }).collect();
            let start=Instant::now();
            let nav=navigation::RadioNavigation::build(&rows).unwrap();
            ui.on_lookup(move |v,f|nav.lookup(v,f));
            ui.set_revision(0);
            ui.set_rows(ModelRc::new(VecModel::from(rows)));
            update_timers_and_animations();
            assert!(ui.get_cached());
            let mut states=String::new();
            use slint::{LogicalPosition,platform::PointerEventButton};
            enum Action { Press(Key), Scroll(f32), Click(f32) }
            use Action::*;
            let actions = [
                Press(Key::Tab),Press(Key::DownArrow),Press(Key::DownArrow),Press(Key::DownArrow),
                Press(Key::DownArrow),Press(Key::DownArrow),Press(Key::DownArrow),Press(Key::UpArrow),
                Scroll(-200000.),Click(48.),Scroll(109.),Click(67.),Scroll(256.),Press(Key::UpArrow),
                Scroll(200000.),Click(142.),Press(Key::UpArrow)
            ];
            let per_direction=actions.len();
            for (j,action) in actions.into_iter().enumerate(){
                if j==16 {
                    std::thread::sleep(std::time::Duration::from_millis(1100));
                    update_timers_and_animations();
                }
                let tick=Instant::now();
                let w=ui.window();
                let outside=LogicalPosition::new(120.,70.);
                match action {
                    Press(key)=>{
                        w.dispatch_event(WindowEvent::KeyPressed{text:key.into()});
                        w.dispatch_event(WindowEvent::KeyReleased{text:key.into()});
                    }
                    Scroll(delta)=>{
                        w.dispatch_event(WindowEvent::PointerMoved{position:outside});
                        w.dispatch_event(WindowEvent::PointerScrolled{position:outside,delta_x:0.,delta_y:-delta});
                    }
                    Click(y)=>{
                        let position=LogicalPosition::new(if rtl {224.}else{16.},y);
                        let button=PointerEventButton::Left;
                        w.dispatch_event(WindowEvent::PointerMoved{position});
                        w.dispatch_event(WindowEvent::PointerPressed{position,button});
                        w.dispatch_event(WindowEvent::PointerReleased{position,button});
                        w.dispatch_event(WindowEvent::PointerMoved{position:outside});
                    }
                }
                update_timers_and_animations();
                let shot=ui.window().take_snapshot()?;
                let elapsed=if j==0 {start.elapsed()}else{tick.elapsed()};
                assert_eq!((shot.width(),shot.height()),(240*dpi/100,160*dpi/100));
                let frame=j+if rtl {per_direction}else{0};
                std::fs::write(format!("{dir}/{count}-{frame}.rgba"),shot.as_bytes()).unwrap();
                states+=&format!("{}|{}|{}|{}|{}|{:.3}\n",ui.get_current(),ui.get_chosen(),ui.get_top(),ui.get_total(),ui.get_ring(),elapsed.as_secs_f64()*1000.);
            }
            std::fs::write(format!("{dir}/{count}-{rtl}.txt"),states).unwrap();
            ui.hide()?;
        }
    }
    Ok(())
}
