//! Call from the host's existing Winit event filter before propagation.
use slint::winit_030::winit::event::{TouchPhase, WindowEvent};

pub fn observe(event: &WindowEvent, cancel: impl FnOnce()) {
    if let WindowEvent::Touch(touch) = event {
        observe_phase(touch.phase, cancel);
    }
}

pub fn observe_phase(phase: TouchPhase, cancel: impl FnOnce()) {
    if phase == TouchPhase::Cancelled {
        cancel();
    }
}
