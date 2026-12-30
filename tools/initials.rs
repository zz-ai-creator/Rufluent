#[path = "../crates/rufluent/src/initials.rs"]
mod initials;

fn main() {
    for line in std::io::stdin().lines() {
        let line = line.expect("read name");
        let flags = line.as_bytes();
        println!(
            "{}",
            initials::initials(&line[2..], flags[0] == b'1', flags[1] == b'1')
        );
    }
}
