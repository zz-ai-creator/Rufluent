fn main() {
    println!("cargo:rerun-if-changed=src/build.rs");
    println!("cargo:rerun-if-env-changed=RUFLUENT_SELECTED_VIEWS");
    println!("cargo:rustc-check-cfg=cfg(selected_views)");
    println!("cargo:rerun-if-env-changed=CI");
    let selection =
        std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("target/ruvue/selected.rs");
    if std::env::var("PROFILE").as_deref() == Ok("debug")
        && std::env::var_os("CI").is_none()
        && std::env::var_os("RUFLUENT_SELECTED_VIEWS").map(std::path::PathBuf::from)
            == Some(selection)
    {
        println!("cargo:rustc-cfg=selected_views");
    }
}
