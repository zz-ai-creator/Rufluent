ruvue::prepared!();

fn main() {
    run();
}

#[test]
fn prepared_gallery_round_trips() {
    use ruvue::ruvue_runtime::view::binary;

    // The debug desktop host loads this archive separately from the generated Rust.
    let path = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("target/ruvue/app.rvui");
    let bytes = std::fs::read(path).expect("prepare rufluent-gallery before running tests");
    let view = binary::decode(&bytes).expect("decode the prepared Gallery");
    let encoded = binary::encode(view).expect("encode the decoded Gallery");
    assert!(encoded == bytes, "Gallery archive changed on round trip");
}
