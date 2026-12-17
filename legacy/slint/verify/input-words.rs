#[path = "../host/clicks.rs"]
mod clicks;
#[path = "../host/words.rs"]
mod words;
fn main() {
    let clicks = clicks::click_settings();
    println!(
        "[{},{},{}]",
        clicks.interval_ms, clicks.width_px, clicks.height_px
    );
    for text in std::env::args().skip(1) {
        let offsets = words::boundaries(&text);
        println!(
            "[{:?},{:?}]",
            offsets,
            words::selection_ends(&text, &offsets)
        );
    }
}
