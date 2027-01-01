fn main() {
    println!("cargo:rerun-if-changed=build.rs");
    println!("cargo:rerun-if-env-changed=RUFLUENT_DEV_HOST");
    println!("cargo:rerun-if-env-changed=CI");
    println!("cargo:rustc-check-cfg=cfg(split_host)");
    let path = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("target/hosts.rs");
    if std::env::var("PROFILE").as_deref() == Ok("debug")
        && std::env::var_os("CI").is_none()
        && std::env::var_os("RUFLUENT_DEV_HOST").map(std::path::PathBuf::from) == Some(path)
    {
        println!("cargo:rustc-cfg=split_host");
    }
}
