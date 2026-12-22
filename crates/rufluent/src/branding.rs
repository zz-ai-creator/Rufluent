//! SVG artwork embedded at compile time.

/// Full-color application icon.
pub const ICON: &str = include_str!("../assets/branding/icon.svg");

/// Inline icon that inherits the surrounding text color.
pub const MONO_ICON: &str = include_str!("../assets/branding/icon-mono.svg");

/// Small icon for browser tabs.
pub const FAVICON: &str = include_str!("../assets/branding/favicon.svg");
