use slint::{ComponentHandle,ModelRc,VecModel};
slint::slint! {
    #[edition="1.19"]
    export { Samples } from "../../.local/rating-display/sample.slint";
}
mod wrapped {
    slint::slint! {
        #[edition="1.19"]
        import { RRatingDisplay } from "../../base/rating.slint";
        export component Wrap inherits Window {
            width:256px; height:256px; background:white;
            in property <string> lang;
            in property <string> score;
            in property <string> total;
            in property <int> variant;
            in property <bool> rtl;
            in property <length> extent;
            RRatingDisplay {
                x:8px; y:8px; width:root.extent; height:self.preferred-height;
                lang:root.lang; rtl:root.rtl; value:3.5; count:123;
                size:root.variant == 0 ? small : root.variant == 1 ? medium : root.variant == 2 ? large : extra-large;
                value-text:root.score; count-text:root.total;
            }
        }
    }
    use slint::ComponentHandle;
    pub fn capture(dir:&str) -> Result<(),slint::PlatformError> {
        let rows:serde_json::Value=serde_json::from_slice(&std::fs::read(format!("{dir}/wrap.json")).unwrap()).unwrap();
        let ui=Wrap::new()?;
        ui.show()?;
        ui.window().set_size(slint::LogicalSize::new(256.,256.));
        for (i,row) in rows.as_array().unwrap().iter().enumerate(){
            ui.set_extent(row["style"]["width"].as_f64().unwrap() as f32);
            ui.set_variant(match row["size"].as_str().unwrap(){
                "small"=>0,"medium"=>1,"large"=>2,"extra-large"=>3,_=>unreachable!()
            });
            ui.set_lang(row["lang"].as_str().unwrap_or("en-US").into());
            ui.set_rtl(row["rtl"].as_bool().unwrap());
            ui.set_score(row["valueText"].as_str().unwrap().into());
            ui.set_total(row["countText"].as_str().unwrap().into());
            let image=ui.window().take_snapshot()?;
            assert_eq!((image.width(),image.height()),(256,256));
            std::fs::write(format!("{dir}/wrap-{i}.rgba"),image.as_bytes()).unwrap();
        }
        ui.hide()
    }
}
mod color_probe {
    slint::slint! {
        #[edition="1.19"]
        export component Check inherits Window {
            width:64px; height:48px;
            in property<bool> opaque;
            background: opaque ? white : transparent;
            Rectangle { x:0px; y:0px; width:8px; height:8px; background:#df1234; }
            Rectangle { x:8px; y:0px; width:8px; height:8px; background:#1234df; }
            Rectangle { x:16px; y:0px; width:8px; height:8px; background:#ff000080; }
            Text { x:0px; y:12px; width:64px; height:24px; font-size:14px; text:"Review"; color:black; }
        }
    }
}
fn check_color(rgb: bool) -> Result<(),slint::PlatformError> {
    let probe=color_probe::Check::new()?;
    probe.show()?;
    probe.window().set_size(slint::LogicalSize::new(64.,48.));
    for opaque in [false,true,false] {
        probe.set_opaque(opaque);
        let shot=probe.window().take_snapshot()?;
        let bytes=shot.as_bytes();
        assert_eq!(&bytes[0..4],&[223,18,52,255]);
        assert_eq!(&bytes[32..36],&[18,52,223,255]);
        if !opaque {
            assert_eq!(&bytes[64..68],&[255,0,0,128]);
            assert_eq!(&bytes[96..100],&[0,0,0,0]);
        } else {
            assert!(bytes.chunks_exact(4).all(|p|p[3]==255));
        }
        let channels=bytes[64*12*4..].chunks_exact(4).any(|p|p[0]!=p[1]||p[1]!=p[2]);
        assert_eq!(channels,rgb&&opaque);
    }
    probe.hide()
}
fn main() -> Result<(),slint::PlatformError> {
    assert_eq!(std::env::var("RUFLUENT_BACKGROUND_TEST").as_deref(),Ok("1"));
    let dir=".local/rating-display";
    let tests:serde_json::Value=serde_json::from_slice(&std::fs::read(format!("{dir}/tests.json")).unwrap()).unwrap();
    let counts:Vec<i32>=tests["fixtures"].as_array().unwrap().iter().map(|f|f["count"].as_i64().unwrap_or(-1) as i32).collect();
    let ui=Samples::new()?;
    ui.set_counts(ModelRc::new(VecModel::from(counts)));
    ui.show()?;
    ui.window().set_size(slint::LogicalSize::new(336.,496.));
    let capture=std::env::args().nth(1).map(|s|s.parse::<u64>().unwrap());
    let profile=std::env::var("RUFLUENT_SNAPSHOT_TEXT").unwrap_or_default();
    let prefix=match profile.as_str() {"rgb"=>"rgb-","fractional"=>"fractional-",_=>""};
    if capture.is_none() && profile=="rgb"{wrapped::capture(dir)?;}
    if capture.is_none(){check_color(profile=="rgb")?;}
    for c in tests["cases"].as_array().unwrap(){
        if capture.is_some() && capture!=c["id"].as_u64(){continue;}
        let locale=c["locale"].as_str().unwrap();
        ui.set_rtl(c["rtl"].as_bool().unwrap());
        ui.set_sep(match locale {"fr-FR"=>"\u{202f}","de-DE"=>".",_=>","}.into());
        ui.set_lakh(locale=="hi-IN");
        let image=ui.window().take_snapshot()?;
        assert_eq!((image.width(),image.height()),(336,496));
        let names=c["names"].as_array().unwrap().iter().map(|v|v.as_str().unwrap()).collect::<Vec<_>>().join("|");
        assert_eq!(ui.get_names().as_str(),names);
        if capture.is_some(){return ui.run();}
        std::fs::write(format!("{dir}/{prefix}{}.rgba",c["id"]),image.as_bytes()).unwrap();
    }
    ui.hide()
}
