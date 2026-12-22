use rufluent::branding::{FAVICON, ICON, MONO_ICON};

fn main() {
    for (name, svg) in [("icon", ICON), ("mono", MONO_ICON), ("favicon", FAVICON)] {
        println!("{name}: {} bytes", svg.len());
    }
}
