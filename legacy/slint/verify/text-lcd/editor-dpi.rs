fn main() -> Result<(), slint::PlatformError> {
    let dir = PathBuf::from(std::env::args().nth(1).unwrap());
    let ui = Gallery::new()?;
    let weak = ui.as_weak();
    ui.window().on_winit_window_event(move |_, event| {
        if let Some(ui) = weak.upgrade() {
            editor_pointer::observe(event, |v| ui.global::<REditorPointer>().set_primary_down(v));
        }
        EventResult::Propagate
    });
    ui.show()?;
    let scale_factor: f32 = std::env::var("SLINT_SCALE_FACTOR")
        .unwrap()
        .parse()
        .unwrap();
    let size = LogicalSize::new(WIDTH, 600.).to_physical(scale_factor);
    ui.window()
        .dispatch_event(WindowEvent::ScaleFactorChanged { scale_factor });
    ui.window().set_size(size);
    for id in 0..18 {
        ui.set_scheme(id / 2);
        ui.set_rtl(id % 2 == 1);
        let image = ui.window().take_snapshot()?;
        assert_eq!((image.width(), image.height()), (size.width, size.height));
        fs::write(dir.join(format!("{id}.rgba")), image.as_bytes()).unwrap();
    }
    ui.global::<Tokens>().set_reduced_motion(true);
    use slint::{platform::PointerEventButton, LogicalPosition};
    let window = ui.window();
    window.dispatch_event(WindowEvent::WindowActiveChanged(true));
    for id in [0, 3, 12, 15] {
        ui.set_scheme(id / 2);
        ui.set_rtl(id % 2 == 1);
        for &item in ITEMS {
            let x = (item / 6) * 192;
            let y = (item % 6) * 100;
            let position = LogicalPosition::new(x as f32 + 90., y as f32 + 26.);
            let button = PointerEventButton::Left;
            let _ = window.take_snapshot()?;
            for (state, event) in [
                ("hover", WindowEvent::PointerMoved { position }),
                ("press", WindowEvent::PointerPressed { position, button }),
                ("focus", WindowEvent::PointerReleased { position, button }),
                (
                    "outside",
                    WindowEvent::PointerMoved {
                        position: LogicalPosition::new(2., 2.),
                    },
                ),
            ] {
                // dispatch_event bypasses the Winit filter, so replay both input layers.
                let button_state = match &event {
                    WindowEvent::PointerPressed { .. } => Some(ElementState::Pressed),
                    WindowEvent::PointerReleased { .. } => Some(ElementState::Released),
                    _ => None,
                };
                if let Some(state) = button_state {
                    editor_pointer::observe(
                        &NativeEvent::MouseInput {
                            device_id: DeviceId::dummy(),
                            state,
                            button: MouseButton::Left,
                        },
                        |v| ui.global::<REditorPointer>().set_primary_down(v),
                    );
                }
                window.dispatch_event(event);
                let image = window.take_snapshot()?;
                let scale = |i: i32| (i as f32 * scale_factor).round() as usize;
                let mut pixels = Vec::new();
                for row in scale(y)..scale(y + 100) {
                    let start = (row * size.width as usize + scale(x)) * 4;
                    pixels.extend_from_slice(&image.as_bytes()[start..start + scale(192) * 4]);
                }
                fs::write(dir.join(format!("{id}-{item}-{state}.rgba")), pixels).unwrap();
            }
        }
    }
    ui.hide()
}
