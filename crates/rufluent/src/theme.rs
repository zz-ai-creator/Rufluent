//! Values from the Fluent UI web and Teams themes. Lengths retain their CSS units.
//! Numeric weights are returned as decimal strings. See licenses/tokens.txt.

const TABLE: &str = include_str!("../themes/values.tsv");
const STYLES: &str = include_str!("../themes/typography.tsv");

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(usize)]
pub enum Theme {
    WebLight = 1,
    WebDark,
    TeamsLight,
    TeamsDark,
    TeamsLightV21,
    TeamsDarkV21,
    TeamsHighContrast,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Typography {
    pub font_family: &'static str,
    pub font_size: &'static str,
    pub font_weight: &'static str,
    pub line_height: &'static str,
}

impl Theme {
    pub const ALL: [Self; 7] = [
        Self::WebLight,
        Self::WebDark,
        Self::TeamsLight,
        Self::TeamsDark,
        Self::TeamsLightV21,
        Self::TeamsDarkV21,
        Self::TeamsHighContrast,
    ];

    /// The upstream React export name.
    pub fn name(self) -> &'static str {
        TABLE
            .lines()
            .next()
            .unwrap()
            .split('\t')
            .nth(self as usize)
            .unwrap()
    }

    /// Iterate all tokens, including ones without CSS Lite equivalents.
    pub fn tokens(self) -> impl Iterator<Item = (&'static str, &'static str)> {
        TABLE.lines().skip(1).map(move |line| {
            let mut columns = line.split('\t');
            let key = columns.next().unwrap();
            (key, columns.nth(self as usize - 1).unwrap())
        })
    }

    /// Resolve a case-sensitive token name. Cache frequently used values outside paint loops.
    pub fn token(self, key: &str) -> Option<&'static str> {
        let (_, values) = TABLE
            .lines()
            .skip(1)
            .filter_map(|line| line.split_once('\t'))
            .find(|(name, _)| *name == key)?;
        values.split('\t').nth(self as usize - 1)
    }

    pub fn typography(self, name: &str) -> Option<Typography> {
        let (_, keys) = STYLES
            .lines()
            .filter_map(|line| line.split_once('\t'))
            .find(|(style, _)| *style == name)?;
        let mut keys = keys.split('\t');
        Some(Typography {
            font_family: self.token(keys.next()?)?,
            font_size: self.token(keys.next()?)?,
            font_weight: self.token(keys.next()?)?,
            line_height: self.token(keys.next()?)?,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_theme_resolves_each_style() {
        assert_eq!(STYLES.lines().count(), 17);
        let names = [
            "webLightTheme",
            "webDarkTheme",
            "teamsLightTheme",
            "teamsDarkTheme",
            "teamsLightV21Theme",
            "teamsDarkV21Theme",
            "teamsHighContrastTheme",
        ];
        for (theme, name) in Theme::ALL.into_iter().zip(names) {
            assert_eq!(theme.name(), name);
            assert_eq!(theme.tokens().count(), 459);
            assert!(theme.token("missing").is_none());
            assert!(theme.typography("missing").is_none());
            for line in STYLES.lines() {
                let style = line.split_once('\t').unwrap().0;
                assert!(theme.typography(style).is_some());
            }
        }
    }

    #[test]
    fn values_preserve_units_and_themes() {
        assert_eq!(
            Theme::WebLight.token("colorBrandBackground"),
            Some("#0f6cbd")
        );
        assert_eq!(
            Theme::TeamsDarkV21.token("colorBrandBackground"),
            Some("#5a40db")
        );
        assert_eq!(
            Theme::TeamsHighContrast.token("colorNeutralBackground1"),
            Some("#000000")
        );
        let body = Theme::WebDark.typography("body1").unwrap();
        assert_eq!(
            (body.font_size, body.line_height, body.font_weight),
            ("14px", "20px", "400")
        );
    }
}
