#[path = "../../host/editor_pointer.rs"]
mod editor_pointer;
use slint::winit_030::{
    winit::event::{DeviceId, ElementState, MouseButton, WindowEvent as NativeEvent},
    EventResult, WinitWindowAccessor,
};
use slint::{platform::WindowEvent, ComponentHandle, LogicalSize};
use std::{fs, path::PathBuf};
slint::slint! {
    #[edition="1.19"]
    export { REditorPointer } from "../../base/inputs.slint";
    export { Tokens } from "../../tokens/theme.slint";
    export { InputGallery } from "../input-dpi.slint";
}
type Gallery = InputGallery;
const WIDTH: f32 = 1152.;
const ITEMS: &[i32] = &[1, 5, 7, 25, 31];
include!("editor-dpi.rs");
