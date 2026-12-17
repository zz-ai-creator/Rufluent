use ruvis::ui::{taffy::prelude::*, *};

fn main() {
    let mut scene = Scene::new(96, 32, 1.).unwrap();
    let style = Style {
        size: Size {
            width: length(96.),
            height: length(32.),
        },
        border: Rect::length(1.),
        ..Default::default()
    };
    let id = scene
        .append(scene.root(), style, Visual::Panel(Ink::Rgb(0xffffff), 0.))
        .unwrap();
    scene.control(id, "Save", Role::Button).unwrap();
    for (name, input, border) in [
        ("rest", Input::Blur, 0xd1d1d1),
        ("focus", Input::Tab(false), 0x000000),
        ("press", Input::Down(48, 16), 0xb3b3b3),
    ] {
        scene
            .set_decoration(
                id,
                Decoration {
                    border: Some(Ink::Rgb(border)),
                    radii: [4.; 4],
                    shadow: None,
                },
            )
            .unwrap();
        scene.dispatch(input);
        scene.render().unwrap();
        let actual = scene.pixels()[31 * 96 + 48];
        println!("{name} expected #{border:06x} actual #{actual:06x}");
    }
}
