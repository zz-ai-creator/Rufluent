//! Read Windows double-click settings at startup and on WM_SETTINGCHANGE.
//! Distances are full rectangle dimensions in physical pixels.
#[cfg(windows)]
#[derive(Debug, Copy, Clone, PartialEq, Eq)]
pub struct ClickSettings {
    pub interval_ms: i32,
    pub width_px: i32,
    pub height_px: i32,
}

#[cfg(windows)]
pub fn click_settings() -> ClickSettings {
    const SM_CXDOUBLECLK: i32 = 36;
    const SM_CYDOUBLECLK: i32 = 37;
    #[link(name = "user32")]
    unsafe extern "system" {
        fn GetDoubleClickTime() -> u32;
        fn GetSystemMetrics(index: i32) -> i32;
    }
    // These read-only APIs take no pointers and do not retain state.
    unsafe {
        ClickSettings {
            interval_ms: GetDoubleClickTime() as i32,
            width_px: GetSystemMetrics(SM_CXDOUBLECLK),
            height_px: GetSystemMetrics(SM_CYDOUBLECLK),
        }
    }
}
