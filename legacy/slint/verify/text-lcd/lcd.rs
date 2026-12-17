use slint::ComponentHandle;
slint::slint! {
 #[edition = "1.19"]
 export { TextExample } from "../../gallery/only-text.slint";
}
mod persona {
    slint::slint! {
        #[edition = "1.19"]
        export { People } from "../../gallery/only-persona.slint";
    }
}
mod mixed {
    slint::slint! {
     #[edition = "1.19"]
     export { Demo } from "../../.local/persona-mixed/demo.slint";
    }
}
fn main() -> Result<(), slint::PlatformError> {
    if std::env::args().nth(1).as_deref() == Some("mixed") {
        return mixed::Demo::new()?.run();
    }
    if std::env::args().nth(1).as_deref() == Some("persona") {
        let mut args = std::env::args().skip(2);
        let ui = persona::People::new()?;
        ui.set_scheme(args.next().unwrap().parse().unwrap());
        ui.set_dark(args.next().unwrap() == "1");
        ui.set_rtl(args.next().unwrap() == "1");
        ui.set_compact(args.next().unwrap() == "1");
        ui.set_lines(args.next().unwrap().parse().unwrap());
        return ui.run();
    }
    let ui = TextExample::new()?;
    let id = std::env::args().nth(1).unwrap().parse::<i32>().unwrap();
    ui.set_family(id % 3);
    ui.set_scheme(id / 3);
    ui.run()
}
