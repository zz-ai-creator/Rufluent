//! Stream tab-separated native AX numbers and raw attributes through
//! the public adapter. A missing field is "-", a present raw string
//! starts with "+", including a present but empty "+".
use rufluent::SpinButtonAxValue;
use std::io::{self, BufRead};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    for line in io::stdin().lock().lines() {
        let line = line?;
        let (number, attr) = line.split_once('\t').ok_or("expected two fields")?;
        let native = match number {
            "-" => None,
            s => Some(s.parse::<f64>()?),
        };
        let raw = match attr {
            "-" => None,
            s => Some(s.strip_prefix('+').ok_or("invalid attribute")?),
        };
        let value = SpinButtonAxValue::from_snapshot(raw, native).ok_or("invalid spin snapshot")?;
        let chrome = value.chrome().ok_or("outside the finite binary32 range")?;
        let original = value
            .native()
            .map_or_else(|| "null".into(), |n| n.to_string());
        println!("[{original},{},{chrome}]", value.or_zero());
    }
    Ok(())
}
