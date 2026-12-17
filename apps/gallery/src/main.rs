use std::process::{Command, ExitCode};

fn main() -> ExitCode {
    let cli = std::env::var_os("RUVUE").unwrap_or_else(|| "ruvue".into());
    let mut command = Command::new(cli);
    command
        .arg(std::env::args().nth(1).unwrap_or_else(|| "check".into()))
        .arg(concat!(env!("CARGO_MANIFEST_DIR"), "/App.ruvue"))
        .args(["--backend", "ruvis"]);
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
    fn pilot_sources_have_templates_and_styles() {
        for component in [
            rufluent::BUTTON,
            rufluent::INPUT,
            rufluent::SELECT,
            rufluent::THEME,
            rufluent::FIELD_SURFACE,
        ] {
            assert!(component.contains("<template>"));
            assert!(component.contains("<style scoped>"));
        }
    }
}
