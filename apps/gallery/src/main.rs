// Ruvue resolves the component imports in App.ruvue through this Cargo dependency.
use rufluent as _;
use std::process::{Command, ExitCode};

fn main() -> ExitCode {
    let cli = std::env::var_os("RUVUE").unwrap_or_else(|| "ruvue".into());
    let mut command = Command::new(cli);
    command
        .arg(std::env::args().nth(1).unwrap_or_else(|| "check".into()))
        .arg("--manifest-path")
        .arg(concat!(env!("CARGO_MANIFEST_DIR"), "/Cargo.toml"));
    if let Some(path) = std::env::var_os("RUVIS") {
        command.arg("--ruvis-path").arg(path);
    }
    match command.args(std::env::args_os().skip(2)).status() {
        Ok(status) if status.success() => ExitCode::SUCCESS,
        Ok(_) => ExitCode::FAILURE,
        Err(error) => {
            eprintln!("Cannot launch Ruvue CLI: {error}");
            ExitCode::FAILURE
        }
    }
}

#[cfg(test)]
mod tests {
    #[test]
    fn gallery_uses_the_cargo_dependency() {
        let app = include_str!("App.ruvue");
        assert!(app.contains(r#"from "rufluent""#));
        assert!(!app.contains("../"));
    }
}
