//! Checked state for a standalone or embedded toggle button.

#[derive(Default)]
pub(crate) struct Toggle(bool);

impl Toggle {
    pub(crate) fn initialize(&mut self, default: Option<bool>) {
        self.0 = default.unwrap_or_default();
    }

    pub(crate) fn selected(&self, checked: Option<bool>) -> bool {
        checked.unwrap_or(self.0)
    }

    pub(crate) fn request(&mut self, checked: Option<bool>) -> bool {
        let next = !self.selected(checked);
        if checked.is_none() {
            self.0 = next;
        }
        next
    }
}

#[cfg(test)]
mod tests {
    use super::Toggle;

    #[test]
    fn a_controlled_request_leaves_local_state_intact() {
        let mut state = Toggle::default();
        state.initialize(Some(true));
        assert!(!state.request(Some(true)));
        assert!(!state.request(Some(true)));
        assert!(state.selected(None));
        assert!(!state.request(None));
        assert!(state.request(None));
    }
}
