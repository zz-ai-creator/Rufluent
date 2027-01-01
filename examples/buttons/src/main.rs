#[cfg(not(feature = "dev-host"))]
ruvue::prepared!();
#[cfg(feature = "dev-host")]
rufluent_dev_host::prepared!();

fn main() {
    run();
}
