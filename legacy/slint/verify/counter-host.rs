#[path = "../host/counter.rs"]
mod counter;

fn main() {
    use std::io::{self, Write};
    let mut out = io::BufWriter::new(io::stdout().lock());
    for line in io::stdin().lines() {
        let line = line.unwrap();
        let (count, limit) = line.split_once(' ').unwrap();
        let decode = |s| f64::from_bits(u64::from_str_radix(s, 16).unwrap());
        let value = counter::counter_value(decode(count), decode(limit));
        writeln!(out, "{} {}", value.zero, value.display).unwrap();
    }
}
