/// Convert Fluent HSV units (degrees and two fractions) to an opaque CSS color.
pub fn hsv_rgb(hue: f64, saturation: f64, value: f64) -> String {
    let hue = hue.clamp(0.0, 360.0);
    let saturation = saturation.clamp(0.0, 1.0);
    let value = value.clamp(0.0, 1.0);
    let channel = |shift: f64| {
        let k = (shift + hue / 60.0) % 6.0;
        (255.0 * value * (1.0 - saturation * k.min(4.0 - k).clamp(0.0, 1.0))).round() as u8
    };
    format!(
        "#{:02x}{:02x}{:02x}",
        channel(5.0),
        channel(3.0),
        channel(1.0)
    )
}

#[cfg(test)]
mod tests {
    use super::hsv_rgb;

    #[test]
    fn hue_sectors_and_wrap() {
        let colors = [
            "#ff0000", "#ffff00", "#00ff00", "#00ffff", "#0000ff", "#ff00ff", "#ff0000",
        ];
        for (sector, expected) in colors.into_iter().enumerate() {
            assert_eq!(hsv_rgb(60.0 * sector as f64, 1.0, 1.0), expected);
        }
    }

    #[test]
    fn channel_extremes_and_midpoint() {
        assert_eq!(hsv_rgb(210.0, 0.6, 0.8), "#528fcc");
        assert_eq!(hsv_rgb(78.0, 0.0, 0.5), "#808080");
        assert_eq!(hsv_rgb(45.0, 1.0, 0.0), "#000000");
        assert_eq!(hsv_rgb(360.0, -0.5, 2.0), "#ffffff");
    }
}
