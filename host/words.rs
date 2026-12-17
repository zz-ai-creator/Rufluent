//! Optional Windows word boundaries for RInput. Recompute on value changes.
//! Returns UTF-8 byte offsets, including zero and the end of the string.
//! On failure or for long runs return an empty model to keep native editing.
#[cfg(windows)]
mod windows {
    use std::ffi::{c_char, c_void};
    #[link(name = "icu")]
    unsafe extern "C" {
        fn ubrk_open(
            kind: i32,
            locale: *const c_char,
            text: *const u16,
            len: i32,
            status: *mut i32,
        ) -> *mut c_void;
        fn ubrk_next(iterator: *mut c_void) -> i32;
        fn ubrk_close(iterator: *mut c_void);
    }

    pub fn boundaries(text: &str) -> Vec<i32> {
        segments(text, 1)
    }

    pub(super) fn segments(text: &str, kind: i32) -> Vec<i32> {
        if text.is_empty() || text.len() > 65535 {
            return Vec::new();
        }
        let wide: Vec<_> = text.encode_utf16().collect();
        let mut status = 0;
        // UBRK_CHARACTER = 0, UBRK_WORD = 1. The UTF-16 buffer remains live through ubrk_close.
        let iter = unsafe {
            ubrk_open(
                kind,
                c"und".as_ptr(),
                wide.as_ptr(),
                wide.len() as i32,
                &mut status,
            )
        };
        if iter.is_null() {
            return Vec::new();
        }
        let mut offsets = vec![0];
        if status <= 0 {
            let mut stop = unsafe { ubrk_next(iter) };
            let mut units = 0;
            for (byte, ch) in text.char_indices() {
                units += ch.len_utf16() as i32;
                if units == stop {
                    offsets.push((byte + ch.len_utf8()) as i32);
                    stop = unsafe { ubrk_next(iter) };
                }
            }
        }
        unsafe { ubrk_close(iter) };
        if offsets.last() == Some(&(text.len() as i32)) {
            offsets
        } else {
            Vec::new()
        }
    }
}
#[cfg(windows)]
pub use windows::boundaries;

/// Windows double-click selection includes following horizontal whitespace.
/// Keep distinct boundaries so clicking whitespace still selects just that run.
#[cfg(windows)]
pub fn selection_ends(text: &str, offsets: &[i32]) -> Vec<i32> {
    offsets
        .iter()
        .skip(1)
        .map(|&end| {
            let Some(suffix) = text.get(end as usize..) else {
                return end;
            };
            end + (suffix.len() - suffix.trim_start_matches([' ', '\t']).len()) as i32
        })
        .collect()
}

/// Register on RTextEditing before dispatching keyboard events.
#[cfg(windows)]
pub fn emoji_backspace(value: &str, caret: i32) -> i32 {
    if !(2..=65535).contains(&caret) {
        return 0;
    }
    let Some(prefix) = value.get(..caret as usize) else {
        return 0;
    };
    if prefix.as_bytes()[prefix.len()-1].is_ascii() {
        return 0;
    }
    // A length limit can leave an unfinished emoji sequence.
    if prefix.ends_with('\u{200d}') {
        return 3;
    }
    let offsets = windows::segments(prefix, 0);
    let Some(&start) = offsets.iter().rev().nth(1) else {
        return 0;
    };
    let cluster = &prefix[start as usize..];
    if cluster.chars().nth(1).is_some() && cluster.chars().any(|c| matches!(c as u32,
        0x200d | 0xfe0f | 0x20e3 | 0x1f3fb..=0x1f3ff | 0x1f1e6..=0x1f1ff | 0xe007f))
    {
        caret - start
    } else {
        0
    }
}

#[cfg(all(windows, test))]
#[test]
fn backspace_span() {
    for (s, size) in [("👩‍💻",11),("🇨🇳",8),("👍🏽",8),("e\u{301}",0),("中",0),("😀",0),("1️⃣",7)] {
        assert_eq!(emoji_backspace(&format!("A{s}B"), 1+s.len() as i32), size);
    }
    assert_eq!(emoji_backspace("中👨\u{200d}", 10), 3);
    assert_eq!(emoji_backspace("😀", 2), 0);
    assert_eq!(emoji_backspace("", -1), 0);
}

/// Logical arrow movement in RTL fields. ICU returns UTF-8 offsets via segments.
#[cfg(windows)]
pub fn grapheme_span(value: &str, caret: i32, forward: bool) -> i32 {
    if !value.is_char_boundary(caret as usize) || value.len() > 65535 {
        return 0;
    }
    let offsets = windows::segments(value, 0);
    if forward {
        let i = offsets.partition_point(|&n| n <= caret);
        offsets.get(i).map_or(0, |&n| n - caret)
    } else {
        let i = offsets.partition_point(|&n| n < caret);
        offsets.get(i.wrapping_sub(1)).map_or(0, |&n| caret - n)
    }
}

#[cfg(all(windows, test))]
#[test]
fn arrow_span() {
    for s in ["👩‍💻","🇨🇳","👍🏽","e\u{301}","中","😀","1️⃣","ש","م"] {
        let value = format!("A{s}B");
        let len = s.len() as i32;
        assert_eq!(grapheme_span(&value, 1, true), len);
        assert_eq!(grapheme_span(&value, 1 + len, false), len);
        assert_eq!(grapheme_span(&value, 0, false), 0);
        assert_eq!(grapheme_span(&value, len + 2, true), 0);
    }
}

/// Resolve both caret directions with Windows ICU, including neutral emoji.
#[cfg(windows)]
pub fn opposite_run(value: &str, rtl: bool, start: i32, end: i32) -> bool {
    use std::ffi::c_void;
    #[link(name = "icu")]
    unsafe extern "C" {
        fn ubidi_open() -> *mut c_void;
        fn ubidi_close(bidi: *mut c_void);
        fn ubidi_setPara(bidi: *mut c_void, text: *const u16, len: i32,
                         level: u8, levels: *mut u8, status: *mut i32);
        fn ubidi_getLevelAt(bidi: *const c_void, index: i32) -> u8;
    }
    if value.len() > 65535 || start < 0 || end <= start {
        return false;
    }
    let Some(a) = value.get(..start as usize) else { return false };
    let Some(b) = value.get(..end as usize) else { return false };
    let text: Vec<_> = value.encode_utf16().collect();
    let len = text.len() as i32;
    let first = a.encode_utf16().count() as i32;
    let last = (b.encode_utf16().count() as i32).min(len - 1);
    let mut status = 0;
    // The backing buffer stays live until close. ICU owns the level array.
    unsafe {
        let bidi = ubidi_open();
        if bidi.is_null() { return false; }
        ubidi_setPara(bidi, text.as_ptr(), len, rtl as u8, std::ptr::null_mut(), &mut status);
        let result = status <= 0 && ubidi_getLevelAt(bidi, first) & 1 != rtl as u8
            && ubidi_getLevelAt(bidi, last) & 1 != rtl as u8;
        ubidi_close(bidi);
        result
    }
}

#[cfg(all(windows, test))]
#[test]
fn selection_direction() {
    for text in ["Review","A中B","A👩‍💻B","A🇨🇳B","A😀B"] {
        assert!(opposite_run(text,true,0,1));
        assert!(!opposite_run(text,false,0,1));
    }
    for text in ["שלום","مرحبا"] {
        assert!(opposite_run(text,false,0,2));
        assert!(!opposite_run(text,true,0,2));
        let mixed = format!("A{text}B");
        let end = mixed.len() as i32;
        assert!(!opposite_run(&mixed,true,0,1));
        assert!(opposite_run(&mixed,true,end-1,end));
    }
    assert!(!opposite_run("😀",true,0,1));
}
