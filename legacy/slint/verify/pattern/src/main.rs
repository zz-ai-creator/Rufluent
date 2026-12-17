use rufluent_pattern_check::PatternValidator;
use std::io::{self, Read};

fn main() -> io::Result<()> {
    let mut data = String::new();
    io::stdin().read_to_string(&mut data)?;
    let mut validator = PatternValidator::default();
    let mut fields = data.split('\0');
    while let Some(pattern) = fields.next() {
        let value = fields.next().expect("missing input value");
        println!("{}", validator.mismatch(pattern, value));
    }
    Ok(())
}
