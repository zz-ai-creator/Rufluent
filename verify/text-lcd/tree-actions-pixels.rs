use slint::{
    platform::{Key, PointerEventButton, WindowEvent},
    ComponentHandle, LogicalSize,
};
use std::{fs, path::PathBuf};
slint::slint! {
    #[edition="1.19"]
    export { TreeActionVisibility } from "../../base/tree.slint";
    export { TreeActionsDemo } from "../../gallery/only-tree-actions.slint";
}
fn main() -> Result<(), slint::PlatformError> {
    let dir = PathBuf::from(std::env::args().nth(1).unwrap());
    let scale: f32 = std::env::var("SLINT_SCALE_FACTOR")
        .unwrap()
        .parse()
        .unwrap();
    let mut id = 0;
    let controlled = std::env::var_os("RUFLUENT_TREE_CONTROLLED").is_some();
    for group in 0..if controlled { 8 } else { 24 } {
        let pointer_only = group >= 16;
        let disabled = group >= 8;
        let ui = TreeActionsDemo::new()?;
        let rtl = group & 2 != 0;
        ui.set_small(group & 1 != 0);
        ui.set_rtl(rtl);
        ui.set_dark(group & 4 != 0);
        ui.set_disable_edit(disabled);
        ui.set_disable_delete(disabled);
        ui.set_focusable_delete(disabled);
        ui.show()?;
        let win = ui.window();
        let size = LogicalSize::new(380., 180.).to_physical(scale);
        win.dispatch_event(WindowEvent::ScaleFactorChanged {
            scale_factor: scale,
        });
        win.set_size(size);
        assert_eq!(win.scale_factor(), scale);
        win.dispatch_event(WindowEvent::WindowActiveChanged(true));
        if controlled {
            ui.set_alpha_visibility(TreeActionVisibility::Shown);
            ui.set_beta_visibility(TreeActionVisibility::Hidden);
        }
        let expected: &[i32] = if controlled {
            &[-1, -1, -1, -1]
        } else if pointer_only {
            &[-1, -1, -1]
        } else if disabled {
            &[-1, 1, 1, -1, -1, -1, 1, 1]
        } else {
            &[-1, -1, 0, 1, 1, 0, 0]
        };
        for (i, &action) in expected.iter().enumerate() {
            if controlled && i == 1 {
                ui.set_alpha_visibility(TreeActionVisibility::Hidden);
                ui.set_beta_visibility(TreeActionVisibility::Shown);
            }
            let step = if controlled {
                [0, 0, 1, 2][i]
            } else if pointer_only {
                i + 4
            } else if disabled {
                [1, 2, 4, 5, 6, 4, 5, 6][i]
            } else {
                i
            };
            let second = disabled && i >= 5;
            if step > 0 && step < 4 {
                let key = match step {
                    1 => Key::Tab,
                    3 if rtl => Key::LeftArrow,
                    _ => Key::RightArrow,
                };
                win.dispatch_event(WindowEvent::KeyPressed { text: key.into() });
                win.dispatch_event(WindowEvent::KeyReleased { text: key.into() });
            }
            if step >= 4 {
                let y = if group & 1 != 0 { 32. } else { 36. };
                let position = slint::LogicalPosition::new(
                    if second {
                        if rtl {
                            40.
                        } else {
                            340.
                        }
                    } else if rtl {
                        64.
                    } else {
                        316.
                    },
                    y,
                );
                if step == 4 {
                    win.dispatch_event(WindowEvent::PointerMoved {
                        position: slint::LogicalPosition::new(160., y),
                    });
                    win.dispatch_event(WindowEvent::PointerMoved { position });
                } else if step == 6 {
                    win.dispatch_event(WindowEvent::PointerReleased {
                        position,
                        button: PointerEventButton::Left,
                    });
                    assert_eq!(
                        ui.get_last().as_str(),
                        if disabled { "" } else { "AlphaEdit" }
                    );
                } else {
                    win.dispatch_event(WindowEvent::PointerPressed {
                        position,
                        button: PointerEventButton::Left,
                    });
                }
            }
            assert_eq!(ui.get_action(), action);
            let image = win.take_snapshot()?;
            assert_eq!((image.width(), image.height()), (size.width, size.height));
            fs::write(dir.join(format!("{}.rgba", id)), image.as_bytes()).unwrap();
            id += 1;
        }
        ui.hide()?;
    }
    Ok(())
}
