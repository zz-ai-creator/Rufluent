#[path = "../../host/editing.rs"]
mod editing;
use slint::ComponentHandle;

slint::slint! {
    #[edition = "1.19"]
    export { RTextEditing, RLimitedEdit } from "../../base/inputs.slint";
    export { PickerDemo } from "../../gallery/only-tag-picker.slint";
}

fn main() -> Result<(), slint::PlatformError> {
    let mut args = std::env::args().skip(1);
    let ui = PickerDemo::new()?;
    editing::install(ui.global::<RTextEditing>());
    ui.set_scheme(args.next().unwrap().parse().unwrap());
    ui.set_dark(args.next().unwrap() == "1");
    ui.set_rtl(args.next().unwrap() == "1");
    ui.set_field_width(args.next().unwrap().parse().unwrap());
    ui.set_size(match args.next().unwrap().as_str() {
        "medium" => PickerSize::Medium,
        "large" => PickerSize::Large,
        "extra-large" => PickerSize::ExtraLarge,
        _ => panic!("Invalid TagPicker size"),
    });
    let entries = args
        .map(|name| TagEntry {
            text: name.as_str().into(),
            value: name.into(),
            ..Default::default()
        })
        .collect::<Vec<_>>();
    ui.set_initial(slint::ModelRc::new(slint::VecModel::from(entries)));
    ui.run()
}
