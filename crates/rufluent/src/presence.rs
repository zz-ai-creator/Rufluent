//! Retain keyed content until the caller's motion finishes.
//! Ordering follows Fluent PresenceGroup. See licenses/react-motion.txt.

use std::sync::atomic::{AtomicU64, Ordering};

use std::collections::{HashMap, HashSet};

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Exit {
    key: String,
    generation: u64,
}

impl Exit {
    pub fn key(&self) -> &str {
        &self.key
    }
}

#[derive(Debug)]
pub struct Entry<T> {
    pub key: String,
    pub value: T,
    pub appear: bool,
    pub exit: Option<Exit>,
}

#[derive(Debug)]
pub struct PresenceGroup<T> {
    rows: Vec<Entry<T>>,
    initialized: bool,
}

impl<T> Default for PresenceGroup<T> {
    fn default() -> Self {
        Self {
            rows: Vec::new(),
            initialized: false,
        }
    }
}

impl<T> PresenceGroup<T> {
    pub fn rows(&self) -> &[Entry<T>] {
        &self.rows
    }

    /// Reject duplicate keys before changing any retained content.
    pub fn update(&mut self, next: Vec<(String, T)>) -> Result<(), String> {
        let mut wanted = HashSet::new();
        for (key, _) in &next {
            if !wanted.insert(key.as_str()) {
                return Err(key.clone());
            }
        }
        let mut anchored = HashMap::new();
        let mut pending = Vec::new();
        for mut row in self.rows.drain(..) {
            if wanted.contains(row.key.as_str()) {
                anchored.insert(row.key, std::mem::take(&mut pending));
            } else {
                if row.exit.is_none() {
                    static NEXT: AtomicU64 = AtomicU64::new(1);
                    row.exit = Some(Exit {
                        key: row.key.clone(),
                        generation: NEXT.fetch_add(1, Ordering::Relaxed),
                    });
                }
                pending.push(row);
            }
        }
        for (key, value) in next {
            let before = anchored.remove(&key);
            let appear = self.initialized && before.is_none();
            if let Some(mut entries) = before {
                self.rows.append(&mut entries);
            }
            self.rows.push(Entry {
                key,
                value,
                appear,
                exit: None,
            });
        }
        self.rows.append(&mut pending);
        self.initialized = true;
        Ok(())
    }

    /// Accept only the currently pending exit for this key and generation.
    pub fn finish(&mut self, exit: &Exit) -> bool {
        let Some(index) = self
            .rows
            .iter()
            .position(|row| row.exit.as_ref() == Some(exit))
        else {
            return false;
        };
        self.rows.remove(index);
        true
    }

    pub fn keys(&self) -> Vec<String> {
        self.rows.iter().map(|r| r.key.clone()).collect()
    }

    pub fn visible(&self) -> Vec<String> {
        self.rows
            .iter()
            .filter(|r| r.exit.is_none())
            .map(|r| r.key.clone())
            .collect()
    }

    pub fn appearing(&self) -> Vec<String> {
        self.rows
            .iter()
            .filter(|r| r.appear)
            .map(|r| r.key.clone())
            .collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn stale_completion_and_duplicate_keys() {
        let mut group = PresenceGroup::default();
        group.update(vec![("x".into(), 1)]).unwrap();
        assert!(group.appearing().is_empty());
        group.update(vec![]).unwrap();
        let old = group.rows()[0].exit.clone().unwrap();
        group.update(vec![("x".into(), 2)]).unwrap();
        assert!(
            group
                .update(vec![("x".into(), 0), ("x".into(), 1)])
                .is_err()
        );
        group.update(vec![]).unwrap();
        assert!(!group.finish(&old));
        assert_eq!(group.rows()[0].value, 2);
        let current = group.rows()[0].exit.clone().unwrap();
        group.update(vec![]).unwrap();
        assert!(group.finish(&current));
        assert!(!group.finish(&current));
    }

    #[test]
    fn reject_completion_after_remount() {
        let leaving = || {
            let mut group = PresenceGroup::default();
            group.update(vec![("x".into(), ())]).unwrap();
            group.update(vec![]).unwrap();
            group
        };
        let old = leaving().rows()[0].exit.clone().unwrap();
        assert!(!leaving().finish(&old));
    }

    #[test]
    fn retain_before_next_survivor_or_at_end() {
        let mut group = PresenceGroup::default();
        let rows = |s: &str| s.chars().map(|k| (k.to_string(), k)).collect();
        group.update(rows("abcd")).unwrap();
        group.update(rows("eca")).unwrap();
        assert_eq!(group.keys(), ["e", "b", "c", "a", "d"]);
        assert_eq!(group.visible(), ["e", "c", "a"]);
        assert_eq!(group.appearing(), ["e"]);
    }
}
