//! Only the local development command supplies a stable host table.
#[cfg(split_host)]
include!("../target/hosts.rs");

#[cfg(split_host)]
#[macro_export]
macro_rules! prepared {
    () => {
        include!(concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/target/ruvue/launch.rs"
        ));
    };
}

// Keep ordinary all-features builds on the standard delivery path.
#[cfg(not(split_host))]
#[macro_export]
macro_rules! prepared {
    () => {
        ::ruvue::prepared!();
    };
}
