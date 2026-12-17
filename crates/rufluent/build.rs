// Leaf packages can expose their source root without compiling the UI compiler.
fn main() {
    let root = std::env::var("CARGO_MANIFEST_DIR").unwrap();
    assert!(!root.contains(['\r', '\n']));
    println!("cargo::rerun-if-changed=Cargo.toml");
    println!("cargo::metadata=ruvue_root={root}");
    println!(
        "cargo::metadata=ruvue_version={}",
        env!("CARGO_PKG_VERSION")
    );
}
