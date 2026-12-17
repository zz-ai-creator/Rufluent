use ruvis::ui::{taffy::prelude::*, *};

fn activation(dx: i32, return_inside: bool) -> bool {
    let mut scene = Scene::new(180, 60, 1.).unwrap();
    let style = Style {
        size: Size {
            width: length(96.),
            height: length(32.),
        },
        ..Default::default()
    };
    let button = scene
        .append(scene.root(), style, Visual::Panel(Ink::Rgb(0xffffff), 0.))
        .unwrap();
    scene.control(button, "Save", Role::Button).unwrap();
    scene.render().unwrap();
    assert_eq!(scene.hit_test(48, 16), Some(button));
    assert_eq!(scene.dispatch(Input::Down(48, 16)), None);
    scene.pointer_move(48 + dx, 16);
    let x = if return_inside { 48 } else { 48 + dx };
    scene.pointer_move(x, 16);
    assert_eq!(scene.captured(), Some(button));
    scene.dispatch(Input::Up(x, 16)) == Some(button)
}

fn main() {
    let mut failures = 0;
    for (dx, back) in [
        (0, false),
        (3, false),
        (4, false),
        (16, false),
        (64, false),
        (64, true),
    ] {
        let expected = back || dx < 48;
        let actual = activation(dx, back);
        println!("move={dx} return={back} expected={expected} actual={actual}");
        failures += usize::from(expected != actual);
    }
    if failures != 0 {
        std::process::exit(1);
    }
}
