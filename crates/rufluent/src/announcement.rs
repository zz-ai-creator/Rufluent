//! Announcement policy for direct notifications and a shared live region.
//! See licenses/react-aria.txt and licenses/react-utilities.txt.

/// A single announcement. Explicit priority takes precedence over both flags.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct Announcement {
    pub message: String,
    pub priority: Option<i32>,
    pub alert: bool,
    pub polite: bool,
    pub batch_id: Option<String>,
}

impl Announcement {
    /// Whether the native notification should interrupt a polite one.
    pub fn assertive(&self) -> bool {
        self.priority.map_or(self.alert && !self.polite, |p| p > 1)
    }
}

/// Messages pending the next live-region update. A nonempty batch ID
/// replaces an earlier entry only within the same update.
#[derive(Default, Debug)]
pub struct LiveBatch {
    pending: Vec<(usize, Announcement)>,
    order: usize,
}

impl LiveBatch {
    fn before(&self, a: usize, b: usize) -> bool {
        let rank = |i: usize| {
            let (order, item) = &self.pending[i];
            (std::cmp::Reverse(item.priority.unwrap_or_default()), *order)
        };
        rank(a) < rank(b)
    }

    /// Keep the heap's level order. The DOM renderer reads its entire array
    /// without first sorting it or repeatedly removing the highest priority.
    pub fn push(&mut self, item: Announcement) {
        if let Some(id) = item.batch_id.as_deref().filter(|s| !s.is_empty())
            && let Some(mut i) = self
                .pending
                .iter()
                .position(|(_, m)| m.batch_id.as_deref() == Some(id))
        {
            self.pending.swap_remove(i);
            let len = self.pending.len();
            while 2 * i + 1 < len {
                let left = 2 * i + 1;
                let child = if left + 1 < len && self.before(left + 1, left) {
                    left + 1
                } else {
                    left
                };
                if !self.before(child, i) {
                    break;
                }
                self.pending.swap(i, child);
                i = child;
            }
        }
        let mut i = self.pending.len();
        self.pending.push((self.order, item));
        self.order += 1;
        while i > 0 && self.before(i, (i - 1) / 2) {
            self.pending.swap(i, (i - 1) / 2);
            i = (i - 1) / 2;
        }
    }

    /// Drain one update. A whitespace-only batch produces an empty string,
    /// while no messages at all produces `None`.
    pub fn take(&mut self) -> Option<String> {
        if self.pending.is_empty() {
            return None;
        }
        let mut text = String::new();
        for (_, m) in self.pending.drain(..) {
            if !m.message.trim().is_empty() {
                text.push_str(&m.message);
                text.push_str(". ");
            }
        }
        self.order = 0;
        Some(text)
    }
}

impl Announcement {
    /// Text detail of a bubbling announcement event. Length-prefix the
    /// batch key so punctuation and multibyte characters are unambiguous.
    pub fn detail(&self) -> String {
        let id = self.batch_id.as_deref().unwrap_or_default();
        format!(
            "{}:{}:{}:{}:{}{}",
            self.priority.map(|p| p.to_string()).unwrap_or_default(),
            self.alert,
            self.polite,
            id.len(),
            id,
            self.message
        )
    }

    /// Ignore unrelated or malformed details without changing the queue.
    pub fn from_detail(s: &str) -> Option<Self> {
        let mut fields = s.splitn(5, ':');
        let priority = match fields.next()? {
            "" => None,
            n => Some(n.parse().ok()?),
        };
        let alert = fields.next()?.parse().ok()?;
        let polite = fields.next()?.parse().ok()?;
        let len = fields.next()?.parse().ok()?;
        let (key, text) = fields.next()?.split_at_checked(len)?;
        Some(Self {
            priority,
            alert,
            polite,
            batch_id: (!key.is_empty()).then(|| key.into()),
            message: text.into(),
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn msg(text: &str, priority: Option<i32>, batch: &str) -> Announcement {
        Announcement {
            message: text.into(),
            priority,
            batch_id: Some(batch.into()),
            ..Default::default()
        }
    }

    #[test]
    fn detail_roundtrip_and_invalid_boundaries() {
        let item = msg("a:\n\u{1f680}", Some(-1), ":\u{4e2d}");
        assert_eq!(Announcement::from_detail(&item.detail()), Some(item));
        for invalid in ["", "::", ":true:false:1:\u{4e2d}", ":true:false:9:short"] {
            assert_eq!(Announcement::from_detail(invalid), None);
        }
    }

    #[test]
    fn chrome_notify_priority() {
        let mut a = msg("Saved", None, "");
        assert!(!a.assertive());
        a.alert = true;
        assert!(a.assertive());
        a.polite = true;
        assert!(!a.assertive());
        a.priority = Some(2);
        assert!(a.assertive());
        a.priority = Some(1);
        assert!(!a.assertive());
    }

    #[test]
    fn chrome_dom_updates() {
        let mut q = LiveBatch::default();
        assert_eq!(q.take(), None);
        for m in [
            msg("Inbox", None, ""),
            msg("Expired", None, "save"),
            msg("Retry", None, ""),
            msg("Done", Some(2), "save"),
            msg("   ", None, ""),
            msg("Urgent", Some(3), ""),
            msg("Both", None, ""),
        ] {
            q.push(m);
        }
        assert_eq!(
            q.take().as_deref(),
            Some("Urgent. Done. Inbox. Retry. Both. ")
        );
        q.push(msg("Export", Some(1), ""));
        q.push(msg("Share", Some(1), ""));
        q.push(msg("Done", Some(2), "save"));
        assert_eq!(q.take().as_deref(), Some("Done. Share. Export. "));
        q.push(msg("Old", None, "x"));
        q.push(msg(" ", None, "x"));
        assert_eq!(q.take(), Some(String::new()));
        assert_eq!(q.take(), None);
    }
}
