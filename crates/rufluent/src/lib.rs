//! Rufluent's Rust library.
//!
//! Prepare the Rust views before building this crate.

pub mod announcement;
pub mod window_theme;

pub mod presence;

#[cfg_attr(selected_views, allow(dead_code))]
mod arrow;
mod overflow;
pub use overflow::{OverflowItem, OverflowLayout, hidden_items};

#[cfg_attr(selected_views, allow(dead_code))]
mod picker;
#[cfg_attr(selected_views, allow(dead_code))]
mod spin;
mod spin_ax;
#[cfg_attr(selected_views, allow(dead_code))]
mod toggle;
pub use spin_ax::SpinButtonAxValue;

mod color;
pub use color::hsv_rgb;

mod avatar_colors;
mod avatar_partition;
pub use avatar_partition::{AvatarGroupLayout, AvatarGroupPartition, partition_avatar_group_items};
pub mod branding;

/// Map the UTF-16 identity to the Fluent colorful palette.
pub fn avatar_color(identity: &str) -> &'static str {
    let hash = identity
        .encode_utf16()
        .enumerate()
        .fold(0usize, |hash, (i, c)| {
            let shift = i % 8;
            let unit = usize::from(c);
            hash ^ ((unit << shift) + (unit >> (8 - shift)))
        });
    avatar_colors::AVATAR_COLORS[hash % avatar_colors::AVATAR_COLORS.len()]
}

mod presence_icons;
#[doc(hidden)]
pub use presence_icons::path as presence_path;

mod initials;
pub use initials::initials;

// Fluent UI System Icons, ArrowUpRegular and ArrowDownRegular. See licenses/fluent-icons.txt.
#[cfg_attr(selected_views, allow(dead_code))]
pub(crate) fn table_sort_icon(direction: Option<&str>) -> String {
    if direction == Some("descending") {
        "M16.87 10.84a.5.5 0 1 0-.74-.68l-5.63 6.17V2.5a.5.5 0 0 0-1 0v13.83l-5.63-6.17a.5.5 0 0 0-.74.68l6.31 6.91a.75.75 0 0 0 1.11 0z".into()
    } else {
        "M3.13 9.16a.5.5 0 1 0 .74.68L9.5 3.67V17.5a.5.5 0 1 0 1 0V3.67l5.63 6.17a.5.5 0 0 0 .74-.68l-6.32-6.92a.75.75 0 0 0-1.1 0z".into()
    }
}

#[cfg(not(selected_views))]
include!("../ruvue-generated/views.rs");
#[cfg(selected_views)]
include!("../target/ruvue/selected.rs");

#[doc(hidden)]
pub fn avatar_group_spacing(size: i32, stack: bool) -> &'static str {
    if stack {
        match size {
            ..24 => "tight",
            24..48 => "close",
            48..56 => "wide",
            56..72 => "wider",
            72..96 => "widest",
            _ => "full",
        }
    } else {
        match size {
            ..20 => "small",
            20..32 => "nudge",
            32..64 => "large",
            _ => "xl",
        }
    }
}
