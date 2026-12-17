//! Feed the existing Winit event filter without consuming native text input.
use slint::winit_030::winit::event::{ElementState, MouseButton, WindowEvent};

pub fn observe(event: &WindowEvent, update: impl FnOnce(bool)) {
    match event {
        WindowEvent::MouseInput {
            button: MouseButton::Left,
            state,
            ..
        } => {
            update(*state == ElementState::Pressed);
        }
        WindowEvent::Focused(false) | WindowEvent::Destroyed => update(false),
        _ => {}
    }
}
