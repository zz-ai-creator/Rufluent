//! Transfer a provider preset, application palette key and direction between desktop documents.
//! Both documents declare the same application classes and @font-face resources.
use ruvue_runtime::app::Host;
use ruvue_runtime::electron::{BrowserWindow, BrowserWindowOptions, WindowId, WindowMessage};
use ruvue_runtime::electron::{NativeTheme, WindowEvent, WindowInfo};
use std::collections::BTreeMap;

/// A palette key selects an application-defined class, never executable CSS.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct WindowTheme {
    pub preset: String,
    pub palette: String,
    pub rtl: bool,
}

impl WindowTheme {
    fn valid(s: &str) -> bool {
        s.len() <= 128
            && s.bytes()
                .all(|c| c.is_ascii_alphanumeric() || matches!(c, b'-' | b'_'))
    }

    /// Pass this as BrowserWindowOptions.data, or put it inside the application's own envelope.
    pub fn encode(&self) -> Option<String> {
        (Self::valid(&self.preset) && Self::valid(&self.palette)).then(|| {
            format!(
                "rufluent-theme/1:{}:{}:{}",
                self.preset,
                self.palette,
                self.direction()
            )
        })
    }

    pub fn decode(data: &str) -> Option<Self> {
        let mut fields = data.strip_prefix("rufluent-theme/1:")?.split(':');
        let value = Self {
            preset: fields.next()?.into(),
            palette: fields.next()?.into(),
            rtl: fields.next()? == "rtl",
        };
        (value.encode()? == data).then_some(value)
    }

    pub fn direction(&self) -> &'static str {
        if self.rtl { "rtl" } else { "ltr" }
    }

    /// Send again on ChildReady if a preset changed while the child was opening.
    pub fn send(&self, host: &Host, child: WindowId) -> bool {
        self.encode().is_some_and(|body| {
            host.browser_window()
                .and_then(|w| w.post_message(child, WindowMessage::Text(body)))
                .is_ok()
        })
    }

    /// Call from the application's event loop. Leave unrelated events to its other handlers.
    pub fn from_event(info: &WindowInfo, event: &WindowEvent) -> Option<Self> {
        match event {
            WindowEvent::Message {
                from,
                body: WindowMessage::Text(body),
            } if info.opener.as_ref() == Some(from) => Self::decode(body),
            _ => None,
        }
    }
}

/// Independent overrides. None resumes inheritance, including future opener updates.
/// An explicit "auto" preset follows this window's native appearance.
#[derive(Default, Clone, Debug, PartialEq, Eq)]
pub struct ThemeOverrides {
    pub preset: Option<String>,
    pub palette: Option<String>,
    pub rtl: Option<bool>,
}

impl WindowTheme {
    fn resolve(&self, local: &ThemeOverrides, dark: Option<bool>) -> Self {
        let preset = local.preset.as_ref().unwrap_or(&self.preset);
        Self {
            preset: match preset.as_str() {
                "" | "auto" if dark == Some(true) => "webDark".into(),
                "" | "auto" => "webLight".into(),
                _ => preset.clone(),
            },
            palette: local
                .palette
                .clone()
                .unwrap_or_else(|| self.palette.clone()),
            rtl: local.rtl.unwrap_or(self.rtl),
        }
    }
}

/// Application-owned theme state for a native window and the flyouts it opens.
/// Feed events from the existing event loop. This object never drains the host queue.
pub struct ThemeWindows {
    source: WindowTheme,
    local: ThemeOverrides,
    native_dark: Option<bool>,
    current: WindowTheme,
    // True means only the latest theme still needs to be sent.
    children: BTreeMap<WindowId, bool>,
}

impl Default for ThemeWindows {
    fn default() -> Self {
        let source = WindowTheme::default();
        let local = ThemeOverrides::default();
        Self {
            current: source.resolve(&local, None),
            source,
            local,
            native_dark: None,
            children: BTreeMap::new(),
        }
    }
}

impl ThemeWindows {
    pub fn new(info: &WindowInfo, fallback: WindowTheme) -> Self {
        let inherited = info
            .opener
            .as_ref()
            .and_then(|_| WindowTheme::decode(&info.data));
        let mut state = Self {
            source: inherited.unwrap_or(fallback),
            ..Self::default()
        };
        state.refresh();
        state
    }

    /// Sample once at mount. Later observations arrive via NativeThemeUpdated.
    pub fn observe_native(&mut self, native: &NativeTheme) {
        if let Ok(dark) = native.should_use_dark_colors() {
            self.native_dark = Some(dark);
            self.refresh();
        }
    }

    fn refresh(&mut self) {
        let next = self.source.resolve(&self.local, self.native_dark);
        if self.current != next {
            self.current = next;
            self.children.values_mut().for_each(|dirty| *dirty = true);
        }
    }

    /// Replace only this window's overrides, retaining the latest inherited values.
    pub fn set_overrides(&mut self, local: ThemeOverrides) -> bool {
        if !local.preset.as_deref().is_none_or(WindowTheme::valid)
            || !local.palette.as_deref().is_none_or(WindowTheme::valid)
        {
            return false;
        }
        self.local = local;
        self.refresh();
        true
    }

    /// Use this for edits so changing font or direction preserves an automatic preset.
    pub fn source(&self) -> &WindowTheme {
        &self.source
    }

    /// Effective values to bind to the Provider and send to owned windows.
    pub fn current(&self) -> &WindowTheme {
        &self.current
    }

    pub fn has_children(&self) -> bool {
        !self.children.is_empty()
    }

    /// Reserve this window's data field for the initial theme. For an application-specific
    /// data envelope, use WindowTheme::encode and WindowTheme::decode directly instead.
    pub fn open(&mut self, host: &Host, mut options: BrowserWindowOptions) -> Option<WindowId> {
        let opener = host.browser_window().ok()?;
        if options.parent != Some(opener.id()) || !options.data.is_empty() {
            return None;
        }
        options.data = self.current.encode()?;
        let id = BrowserWindow::new(&opener, options).ok()?.id();
        self.children.insert(id, false);
        Some(id)
    }

    /// Invalid palette keys leave the previous theme intact.
    pub fn set(&mut self, theme: WindowTheme) -> bool {
        if theme.encode().is_none() {
            return false;
        }
        self.source = theme;
        self.refresh();
        true
    }

    pub fn handle(&mut self, info: &WindowInfo, event: &WindowEvent) {
        if let Some(theme) = WindowTheme::from_event(info, event) {
            self.set(theme);
        }
        match event {
            WindowEvent::NativeThemeUpdated { dark } => {
                self.native_dark = Some(*dark);
                self.refresh();
            }
            WindowEvent::ChildReady { id } => {
                if let Some(dirty) = self.children.get_mut(id) {
                    *dirty = true;
                }
            }
            WindowEvent::ChildClosed { id } | WindowEvent::OpenFailed { id } => {
                self.children.remove(id);
            }
            _ => {}
        }
    }

    /// Call after updates and on each desktop tick. Retry only pending deliveries.
    pub fn flush(&mut self, host: &Host) {
        for (id, dirty) in &mut self.children {
            if *dirty && self.current.send(host, *id) {
                *dirty = false;
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn id() -> WindowId {
        let host = Host::default();
        let lease = ruvue_runtime::app::WindowLease::root(None);
        lease.bind(&host);
        host.browser_window().unwrap().id()
    }

    #[test]
    fn round_trip_and_reject_bad_payloads() {
        let theme = WindowTheme {
            preset: "webDark".into(),
            palette: "brand-2".into(),
            rtl: true,
        };
        assert_eq!(WindowTheme::decode(&theme.encode().unwrap()), Some(theme));
        for bad in [
            "",
            "rufluent-theme/1:a:b:unknown",
            "rufluent-theme/1:a:b:rtl:extra",
            "rufluent-theme/1:a:{css}:ltr",
        ] {
            assert!(WindowTheme::decode(bad).is_none());
        }
    }

    #[test]
    fn native_preference_is_lower_priority_than_explicit_values() {
        let mut windows = ThemeWindows::default();
        let info = WindowInfo {
            id: id(),
            opener: None,
            owned: false,
            modal: false,
            data: String::new(),
            desktop_events: true,
            pending_close: None,
        };
        assert_eq!(windows.current().preset, "webLight");
        windows.handle(&info, &WindowEvent::NativeThemeUpdated { dark: true });
        assert_eq!(windows.current().preset, "webDark");
        let theme = WindowTheme {
            preset: "teamsDark".into(),
            palette: "brand".into(),
            rtl: true,
        };
        assert!(windows.set(theme.clone()));
        windows.handle(&info, &WindowEvent::NativeThemeUpdated { dark: false });
        assert_eq!(windows.current(), &theme);
        assert!(windows.set_overrides(ThemeOverrides {
            preset: Some("auto".into()),
            ..Default::default()
        }));
        assert_eq!(windows.current().preset, "webLight");
        assert_eq!(windows.current().palette, "brand");
        assert!(windows.current().rtl);
        assert!(!windows.set_overrides(ThemeOverrides {
            palette: Some("a:b".into()),
            ..Default::default()
        }));
        assert_eq!(windows.current().preset, "webLight");
        windows.set_overrides(ThemeOverrides::default());
        assert_eq!(windows.current(), &theme);
    }

    #[test]
    fn only_the_opener_can_update_the_scope() {
        let (parent, popup) = (id(), id());
        let info = WindowInfo {
            id: id(),
            opener: Some(parent),
            owned: true,
            modal: false,
            data: "rufluent-theme/1:webDark:brand:rtl".into(),
            desktop_events: true,
            pending_close: None,
        };
        let mut windows = ThemeWindows::new(&info, WindowTheme::default());
        assert!(windows.current().rtl);
        windows.children.insert(popup, false);
        let event = |sender| WindowEvent::Message {
            from: sender,
            body: WindowMessage::Text("rufluent-theme/1:webLight:system:ltr".into()),
        };
        windows.handle(&info, &event(id()));
        assert_eq!(windows.current().preset, "webDark");
        assert!(!windows.children[&popup]);
        windows.set_overrides(ThemeOverrides {
            palette: Some("brand".into()),
            rtl: Some(true),
            ..Default::default()
        });
        windows.handle(&info, &event(parent));
        assert_eq!(windows.current().preset, "webLight");
        assert_eq!(windows.current().palette, "brand");
        assert!(windows.current().rtl);
        assert!(windows.children[&popup]);
        windows.children.insert(popup, false);
        windows.set_overrides(ThemeOverrides::default());
        assert!(!windows.current().rtl);
        assert_eq!(windows.current().palette, "system");
        assert!(windows.children[&popup]);
        windows.handle(&info, &WindowEvent::ChildClosed { id: popup });
        assert!(!windows.has_children());
    }
}
