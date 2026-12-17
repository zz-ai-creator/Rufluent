//! Optional startup adapter. No Slint linkage or font files required.
#![cfg(windows)]

use std::ffi::c_void;
type Handle = *mut c_void;

#[link(name = "kernel32")]
unsafe extern "system" {
    fn GetUserDefaultUILanguage() -> u16;
    fn LCIDToLocaleName(id: u32, name: *mut u16, count: i32, flags: u32) -> i32;
}
#[link(name = "gdi32")]
unsafe extern "system" {
    fn CreateCompatibleDC(dc: Handle) -> Handle;
    fn DeleteDC(dc: Handle) -> i32;
    fn CreateFontW(
        height: i32,
        width: i32,
        esc: i32,
        orientation: i32,
        weight: i32,
        italic: u32,
        underline: u32,
        strike: u32,
        charset: u32,
        out: u32,
        clip: u32,
        quality: u32,
        pitch: u32,
        name: *const u16,
    ) -> Handle;
    fn SelectObject(dc: Handle, obj: Handle) -> Handle;
    fn DeleteObject(obj: Handle) -> i32;
    fn GetTextFaceW(dc: Handle, count: i32, name: *mut u16) -> i32;
    fn GetGlyphIndicesW(dc: Handle, text: *const u16, count: i32, out: *mut u16, flags: u32)
        -> u32;
}

pub fn system_language() -> String {
    let mut name = [0u16; 85];
    // SAFETY: the caller-owned buffer is sized in UTF-16 units, including NUL.
    let n =
        unsafe { LCIDToLocaleName(GetUserDefaultUILanguage().into(), name.as_mut_ptr(), 85, 0) };
    if n > 1 {
        String::from_utf16_lossy(&name[..n as usize - 1])
    } else {
        String::new()
    }
}

/// Probe a BMP sample at startup. Reject a substituted face or missing glyphs.
/// For supplementary characters and shaping use the renderer's fallback.
pub fn supports(family: &str, sample: &str) -> bool {
    if family.is_empty()
        || family.contains('\0')
        || family.encode_utf16().count() >= 32
        || sample.encode_utf16().count() > 4096
        || sample.chars().any(|c| !c.is_ascii() && c as u32 > 0xffff)
    {
        return false;
    }
    let name: Vec<_> = family.encode_utf16().chain([0]).collect();
    let text: Vec<_> = sample.encode_utf16().collect();
    let mut glyphs = vec![0xffff; text.len()];
    let mut actual = [0u16; 64];
    // SAFETY: a private memory DC and font are created and released on this
    // thread. GDI receives bounded slices and no pointers escape this scope.
    unsafe {
        let dc = CreateCompatibleDC(std::ptr::null_mut());
        if dc.is_null() {
            return false;
        }
        let font = CreateFontW(-16, 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 0, 0, name.as_ptr());
        if font.is_null() {
            DeleteDC(dc);
            return false;
        }
        let old = SelectObject(dc, font);
        let ok = if old.is_null() {
            false
        } else {
            let n = GetTextFaceW(dc, 64, actual.as_mut_ptr());
            let end = actual.iter().position(|v| *v == 0).unwrap_or(actual.len());
            // GDI returns localized family names on localized Windows installations.
            let actual = String::from_utf16_lossy(&actual[..end]);
            let same = n > 0
                && (actual.eq_ignore_ascii_case(family)
                    || matches!(
                        (family, actual.as_str()),
                        ("Microsoft YaHei", "微软雅黑")
                            | ("Microsoft JhengHei", "微軟正黑體")
                            | ("SimSun", "宋体")
                            | ("Yu Gothic", "游ゴシック")
                            | ("Malgun Gothic", "맑은 고딕")
                    ));
            let found = same
                && (text.is_empty()
                    || (GetGlyphIndicesW(
                        dc,
                        text.as_ptr(),
                        text.len() as i32,
                        glyphs.as_mut_ptr(),
                        1,
                    ) == text.len() as u32
                        && glyphs.iter().all(|g| *g != 0xffff && *g != 0)));
            SelectObject(dc, old);
            found
        };
        DeleteObject(font);
        DeleteDC(dc);
        ok
    }
}

pub fn first_supported<'a>(preferred: &[&'a str], sample: &str) -> Option<&'a str> {
    preferred
        .iter()
        .copied()
        .find(|face| supports(face, sample))
}

#[derive(Debug)]
pub struct SystemText {
    pub language: String,
    pub simplified: &'static str,
    pub traditional: &'static str,
    pub japanese: &'static str,
    pub korean: &'static str,
}
impl SystemText {
    pub fn detect() -> Self {
        Self {
            language: system_language(),
            simplified: first_supported(
                &[
                    "Microsoft YaHei",
                    "Microsoft YaHei UI",
                    "Noto Sans SC",
                    "SimSun",
                ],
                "中文设置A",
            )
            .unwrap_or(""),
            traditional: first_supported(
                &[
                    "Microsoft JhengHei",
                    "Microsoft JhengHei UI",
                    "Noto Sans TC",
                    "PMingLiU",
                ],
                "繁體設定A",
            )
            .unwrap_or(""),
            japanese: first_supported(
                &["Yu Gothic", "Yu Gothic UI", "Meiryo", "Noto Sans JP"],
                "日本語かなA",
            )
            .unwrap_or(""),
            korean: first_supported(&["Malgun Gothic", "Noto Sans KR", "Gulim"], "한국어A")
                .unwrap_or(""),
        }
    }
}

/// Fallback hint for text in a Latin UI. Explicit CJK locales stay authoritative.
pub fn script_language(sample: &str) -> &'static str {
    let mut han = false;
    for c in sample.chars() {
        match c as u32 {
            0x3040..=0x30ff | 0xff66..=0xff9f => return "ja",
            0xac00..=0xd7a3 | 0x1100..=0x11ff | 0x3130..=0x318f => return "ko",
            0x3400..=0x9fff | 0xf900..=0xfaff | 0x20000..=0x323af => han = true,
            _ => (),
        }
    }
    if han {
        "zh-Hans"
    } else {
        ""
    }
}

/// Pass a generated FluentFonts global handle, not a window. Does not overwrite
/// app-lang, base or any explicit control setting.
macro_rules! install_system_text {
    ($fonts:expr,$settings:expr) => {{
        let fonts = $fonts;
        let settings = &$settings;
        fonts.set_system_lang(settings.language.as_str().into());
        fonts.set_simplified(settings.simplified.into());
        fonts.set_traditional(settings.traditional.into());
        fonts.set_japanese(settings.japanese.into());
        fonts.set_korean(settings.korean.into());
        fonts.on_script_language(|sample| $crate::locale::script_language(sample.as_str()).into());
    }};
}
pub(crate) use install_system_text;
