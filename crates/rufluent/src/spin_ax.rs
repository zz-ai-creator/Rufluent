/// Read-only numeric projection of a SpinButton accessibility snapshot.
///
/// The native number is already range-adjusted. A missing attribute and
/// an explicit zero remain distinguishable, even when a browser client
/// requests the same numeric representation for both.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct SpinButtonAxValue(Option<f64>);

impl SpinButtonAxValue {
    /// Pass the raw `ariaValueNow` and numeric `accessibleValueNow` of the
    /// same spinbutton. Reject incomplete pairs and non-finite numbers.
    /// An empty string is a present attribute.
    pub fn from_snapshot(raw: Option<&str>, accessible: Option<f64>) -> Option<Self> {
        match (raw, accessible) {
            (None, None) => Some(Self(None)),
            (Some(_), Some(value)) if value.is_finite() => Some(Self(Some(value))),
            _ => None,
        }
    }

    /// Return the original number without changing precision or presence.
    pub fn native(self) -> Option<f64> {
        self.0
    }

    /// Match the absent-value default alone, preserving numeric precision.
    pub fn or_zero(self) -> f64 {
        self.0.unwrap_or_default()
    }

    /// Match Chrome 159's AX number for the finite binary32 range.
    /// Absence maps to zero even when the minimum is positive. This value
    /// is for browser-facing snapshots only. Never write it to the editor.
    pub fn chrome(self) -> Option<f64> {
        let value = self.or_zero() as f32;
        value.is_finite().then(|| f64::from(value))
    }
}

#[cfg(test)]
mod tests {
    use super::SpinButtonAxValue as Ax;

    #[test]
    fn absence_is_distinct_from_zero() {
        let absent = Ax::from_snapshot(None, None).unwrap();
        let zero = Ax::from_snapshot(Some("0"), Some(0.0)).unwrap();
        assert_eq!(absent.native(), None);
        assert_eq!(zero.native(), Some(0.0));
        assert_ne!(absent, zero);
        assert_eq!(absent.chrome(), Some(0.0));
        assert_eq!(absent.or_zero(), zero.or_zero());
    }

    #[test]
    fn present_attributes_keep_the_native_range_adjustment() {
        for spelling in ["", " ", "abc", "0"] {
            for limit in [3.0, -3.0] {
                let snapshot = Ax::from_snapshot(Some(spelling), Some(limit)).unwrap();
                assert_eq!(snapshot.chrome(), Some(limit));
            }
        }
        let decimal = Ax::from_snapshot(Some("0.2"), Some(0.2)).unwrap();
        assert_eq!(decimal.chrome(), Some(0.20000000298023224));
        assert_eq!(decimal.or_zero(), 0.2);
        assert_eq!(decimal.native(), Some(0.2));
    }

    #[test]
    fn missing_telemetry_cannot_become_a_default() {
        assert!(Ax::from_snapshot(None, Some(0.0)).is_none());
        assert!(Ax::from_snapshot(Some(""), None).is_none());
        for n in [f64::NAN, f64::INFINITY, f64::NEG_INFINITY] {
            assert!(Ax::from_snapshot(Some("1"), Some(n)).is_none());
        }
        let large = Ax::from_snapshot(Some("1e100"), Some(1e100)).unwrap();
        assert_eq!(large.chrome(), None);
        assert_eq!(large.or_zero(), 1e100);
    }
}
