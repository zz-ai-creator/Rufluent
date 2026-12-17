//! Optional mixed-script RText adapter. Supply Slint's Latin word advance
//! in logical pixels. Empty models clear prior segmentation on unsupported text.
use std::collections::HashMap;

include!("text-ranges.rs");

#[derive(Clone, Debug, PartialEq)]
pub struct Run {
    pub kind: i32,
    pub value: String,
}

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct LineBox {
    pub left: f32,
    pub top: f32,
    pub extent: f32,
}

#[derive(Default, Debug)]
pub struct Layout {
    pub runs: Vec<Run>,
    pub flow: Vec<Run>,
    pub boxes: Vec<LineBox>,
}

fn classify(ch: char) -> Option<i32> {
    if (' '..='~').contains(&ch) {
        return Some(0);
    }
    let n = ch as u32;
    let i = RANGES.partition_point(|&(_, end, _)| end <= n);
    let &(start, _, codes) = RANGES.get(i)?;
    let index = n.checked_sub(start)? as usize;
    Some((codes[if codes.len() == 1 { 0 } else { index }] - b'0') as i32)
}

pub fn layout(
    text: &str,
    lang: &str,
    width: f32,
    font_size: f32,
    line_height: f32,
    space: f32,
    mut measure: impl FnMut(&str) -> f32,
) -> Layout {
    let mut out = Layout::default();
    if !text.contains(' ') && text.is_ascii()
        || ![width, font_size, line_height, space]
            .iter()
            .all(|v| v.is_finite() && *v >= 0.)
        || font_size == 0.
        || line_height == 0.
    {
        return out;
    }
    let text = text.trim_matches(' ');
    const OPEN: &str = "（「『《【";
    const CLOSE: &str = "、，。！？：；）」』》】";
    if text.is_empty()
        || !text
            .chars()
            .any(|ch| ch.is_ascii() || OPEN.contains(ch) || CLOSE.contains(ch))
    {
        return out;
    }
    let mut previous = None;
    for ch in text.chars() {
        if ch == ' ' && previous == Some(' ') {
            continue;
        }
        let break_after_hyphen = ch.is_ascii_alphabetic()
            && previous == Some('-')
            && out.flow.last().is_some_and(|last| {
                last.value
                    .strip_suffix('-')
                    .and_then(|v| v.chars().next_back())
                    .is_some_and(|c| c.is_ascii_alphabetic())
            });
        previous = Some(ch);
        let Some(kind) = classify(ch) else {
            return Layout::default();
        };
        for (parts, wrap) in [(&mut out.runs, false), (&mut out.flow, true)] {
            if let Some(last) = parts.last_mut() {
                if wrap
                    && last.kind != 0
                    && kind != 0
                    && (CLOSE.contains(ch)
                        || last
                            .value
                            .chars()
                            .next_back()
                            .is_some_and(|c| OPEN.contains(c)))
                {
                    if !OPEN.contains(ch) && !CLOSE.contains(ch) {
                        last.kind = kind;
                    }
                    last.value.push(ch);
                    continue;
                }
                if last.kind == kind
                    && (!wrap
                        || (kind == 0
                            && ch != ' '
                            && !last.value.ends_with(' ')
                            && !break_after_hyphen))
                {
                    last.value.push(ch);
                    continue;
                }
            }
            parts.push(Run {
                kind,
                value: ch.to_string(),
            });
        }
    }
    let locale = lang.to_ascii_lowercase().replace('_', "-");
    let matches =
        |tag: &str| locale == tag || locale.strip_prefix(tag).is_some_and(|s| s.starts_with('-'));
    let korean = matches("ko");
    let compact =
        !korean && locale != "zh" && !matches("zh-cn") && !matches("zh-sg") && !matches("zh-hans");
    let mut cache = HashMap::new();
    let (mut edge, mut top, mut gap) = (0., 0., false);
    for part in &out.flow {
        if part.value == " " {
            gap = edge > 0.;
            out.boxes.push(LineBox {
                left: edge,
                top,
                extent: edge,
            });
            continue;
        }
        let advance = if part.kind == 0 {
            *cache
                .entry(part.value.as_str())
                .or_insert_with(|| measure(&part.value))
        } else {
            let full = part.value.chars().count() as f32 * font_size;
            let end = edge + if gap { space } else { 0. } + full;
            if korean {
                let brackets = part.value.matches(['「', '」']).count() as f32;
                full - brackets * font_size * 879. / 2048.
            } else if compact
                && part.value.ends_with('）')
                && end > width
                && end - font_size / 2. <= width
            {
                full - font_size / 2.
            } else {
                full
            }
        };
        if !advance.is_finite() || advance < 0. {
            return Layout::default();
        }
        let mut left = edge + if gap { space } else { 0. };
        if edge > 0. && left + advance > width {
            left = 0.;
            top += line_height;
        }
        edge = left + advance;
        gap = false;
        out.boxes.push(LineBox {
            left,
            top,
            extent: edge,
        });
    }
    for i in (1..out.boxes.len()).rev() {
        if out.boxes[i - 1].top == out.boxes[i].top {
            out.boxes[i - 1].extent = out.boxes[i].extent;
        }
    }
    out
}
