//! Read at startup and refresh on WM_SETTINGCHANGE and WM_SYSCOLORCHANGE.
//! No system settings are changed. RGB channels are in display order.
#![cfg(windows)]

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct SystemColors {
    pub active: bool,
    pub canvas: [u8; 3],
    pub canvas_text: [u8; 3],
    pub button_face: [u8; 3],
    pub gray_text: [u8; 3],
    pub highlight: [u8; 3],
}

#[repr(C)]
struct HighContrast {
    size: u32,
    flags: u32,
    scheme: *mut u16,
}

#[link(name = "user32")]
unsafe extern "system" {
    fn SystemParametersInfoW(action: u32, size: u32, value: *mut HighContrast, flags: u32) -> i32;
    fn GetSysColor(index: i32) -> u32;
}

fn rgb(color_ref: u32) -> [u8; 3] {
    let [r, g, b, _] = color_ref.to_le_bytes();
    [r, g, b]
}

pub fn system_colors() -> std::io::Result<SystemColors> {
    const SPI_GETHIGHCONTRAST: u32 = 66;
    const HCF_HIGHCONTRASTON: u32 = 1;
    let mut info = HighContrast {
        size: std::mem::size_of::<HighContrast>() as u32,
        flags: 0,
        scheme: std::ptr::null_mut(),
    };
    // SAFETY: SPI_GETHIGHCONTRAST writes a HIGHCONTRASTW of the supplied size.
    // The returned scheme pointer is never dereferenced or retained.
    if unsafe { SystemParametersInfoW(SPI_GETHIGHCONTRAST, info.size, &mut info, 0) } == 0 {
        return Err(std::io::Error::last_os_error());
    }
    // SAFETY: GetSysColor takes only a system color index and returns a COLORREF.
    let color = |index| rgb(unsafe { GetSysColor(index) });
    Ok(SystemColors {
        active: info.flags & HCF_HIGHCONTRASTON != 0,
        canvas: color(5),
        canvas_text: color(8),
        button_face: color(15),
        gray_text: color(17),
        highlight: color(13),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn color_ref_order() {
        assert_eq!(rgb(0x00332211), [17, 34, 51]);
    }

    #[test]
    fn query_current_palette() {
        println!("{:?}", system_colors().unwrap());
    }
}
