use rufluent::branding::{FAVICON, ICON, MONO_ICON};

#[test]
fn artwork_is_embedded_and_distinct() {
    for svg in [ICON, MONO_ICON, FAVICON] {
        assert!(svg.trim_start().starts_with("<svg "));
        assert!(svg.trim_end().ends_with("</svg>"));
    }
    assert!(MONO_ICON.contains("currentColor"));
    assert_ne!(ICON, MONO_ICON);
    assert_ne!(ICON, FAVICON);
    assert_ne!(MONO_ICON, FAVICON);
}
