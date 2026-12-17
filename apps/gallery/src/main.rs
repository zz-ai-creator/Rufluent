fn main() {
    ruvue::run!();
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
