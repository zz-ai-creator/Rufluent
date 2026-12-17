use ruvis::ui::{taffy::prelude::*, *};

fn inspect(background: u32, foreground: u32, editable: bool) -> u32 {
    let mut scene = Scene::new(200, 32, 1.).unwrap();
    let style = Style {
        size: Size {
            width: length(200.),
            height: length(32.),
        },
        ..Default::default()
    };
    let panel = scene
        .append(
            scene.root(),
            style.clone(),
            Visual::Panel(Ink::Rgb(background), 0.),
        )
        .unwrap();
    if editable {
        scene.text_field(panel, "Name", "Alex").unwrap();
    } else {
        scene
            .append(
                panel,
                style,
                Visual::Text("Alex".into(), 14., 400, Ink::Rgb(foreground)),
            )
            .unwrap();
    }
    scene.render().unwrap();
    let distance = |rgb: u32| -> u32 {
        [0, 8, 16]
            .into_iter()
            .map(|shift: u32| ((rgb >> shift) & 255).abs_diff((background >> shift) & 255))
            .sum()
    };
    let color = scene
        .pixels()
        .iter()
        .map(|pixel| pixel & 0xffffff)
        .max_by_key(|rgb| distance(*rgb))
        .unwrap();
    assert_ne!(color, background, "no visible glyphs");
    color
}

fn main() {
    for (name, bg, fg) in [("light", 0xffffff, 0x242424), ("dark", 0x292929, 0xffffff)] {
        let text = inspect(bg, fg, false);
        let field = inspect(bg, fg, true);
        println!("{name} background #{bg:06x}, text #{text:06x}, editor #{field:06x}");
    }
}
