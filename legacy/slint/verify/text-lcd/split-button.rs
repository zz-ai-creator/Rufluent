use slint::platform::{Key, PointerEventButton, WindowEvent};
use slint::ComponentHandle;

slint::slint! {
    #[edition="1.19"]
    import { RSplitButton, ButtonSize } from "../../base/fluent-buttons.slint";
    import { RSpinner } from "../../base/spinner.slint";
    export component Variant inherits Window {
        width: 320px; height: 80px;
        in property <bool> rtl;
        in property <int> mode;
        in property <int> scale;
        out property <string> events;
        out property <string> focused: part.action-focused ? "A" : part.menu-focused ? "M" : "-";
        out property <[length]> metrics: [part.width,part.height,
            part.action-visible ? part.action-x : -1px,part.action-width,
            part.menu-visible ? part.menu-x : -1px,part.menu-width];
        part := RSplitButton {
            x: 40px; y:(parent.height - self.height)/2;
            width:self.preferred-width; height:self.preferred-height;
            size:[ButtonSize.small, ButtonSize.medium, ButtonSize.large][root.scale];
            rtl:root.rtl; label:"Save"; enabled:root.mode != 6;
            action-visible: root.mode != 1 && root.mode != 9 && root.mode != 10;
            menu-visible: root.mode != 2 && root.mode != 10;
            action-enabled:root.mode != 3; menu-enabled:root.mode != 5;
            action-disabled-focusable:root.mode == 4; menu-disabled-focusable:root.mode == 7;
            menu-icon-visible:root.mode != 8 && root.mode != 9;
            activate => {root.events += "A";}
            open-menu => {root.events += "M";}
        }
    }
    export component Probe inherits Window {
        width: 320px; height: 80px;
        in property <bool> rtl;
        in property <bool> disabled;
        in property <bool> attached;
        in property <bool> custom;
        in property <int> scale;
        out property <string> events;
        out property <bool> menu-focus: split.menu-focused;
        out property <length> ring-x: ring.absolute-position.x + ring.width/2;
        split := RSplitButton {
            x:40px; y: (parent.height - self.height)/2;
            width:240px; height:self.preferred-height;
            size:[ButtonSize.small, ButtonSize.medium, ButtonSize.large][root.scale];
            label:"Saving changes"; icon-slot:true; rtl:root.rtl; enabled:!root.disabled;
            menu-icon: root.custom ? @image-url("../../icons/fluent/MoreHorizontal20Regular.svg") :
                @image-url("../../icons/fluent/ChevronDown16Regular.svg");
            menu-trigger:root.attached;
            activate => { root.events += "A"; }
            open-menu => { root.events += "M"; }
            ring := RSpinner {width:16px; height:16px; size:extra-tiny; running:false;}
        }
    }
}

fn main() -> Result<(), slint::PlatformError> {
    assert_eq!(
        std::env::var("RUFLUENT_BACKGROUND_TEST").as_deref(),
        Ok("1")
    );
    for scale in 0..3 {
        for rtl in [false, true] {
            let ui = Probe::new()?;
            ui.set_rtl(rtl);
            ui.set_scale(scale);
            ui.show()?;
            let window = ui.window();
            let original = window.take_snapshot()?;
            ui.set_custom(true);
            let custom = window.take_snapshot()?;
            let stride = original.width() as usize;
            let mut changed = 0;
            for (index, (a, b)) in original
                .as_bytes()
                .chunks_exact(4)
                .zip(custom.as_bytes().chunks_exact(4))
                .enumerate()
            {
                if a == b {
                    continue;
                }
                changed += 1;
                let x = (index % stride) as f32 / window.scale_factor();
                assert!(if rtl {
                    x >= 40. && x < 71.
                } else {
                    x >= 249. && x < 280.
                });
            }
            assert!(changed > 0);
            let key = |key: Key| {
                window.dispatch_event(WindowEvent::KeyPressed { text: key.into() });
                window.dispatch_event(WindowEvent::KeyReleased { text: key.into() });
            };
            let click = |x: f32| {
                let button = PointerEventButton::Left;
                let position = slint::LogicalPosition::new(x, 40.);
                window.dispatch_event(WindowEvent::PointerPressed { position, button });
                window.dispatch_event(WindowEvent::PointerReleased { position, button });
            };
            key(Key::Tab);
            for menu in [false, true] {
                assert_eq!(ui.get_menu_focus(), menu);
                key(Key::DownArrow);
                key(Key::Return);
                key(Key::Space);
                assert_eq!(ui.get_events().as_str(), if menu { "AAMM" } else { "AA" });
                if !menu {
                    key(Key::Tab);
                }
            }
            ui.set_attached(true);
            key(Key::DownArrow);
            assert_eq!(ui.get_events().as_str(), "AAMMM");
            click(ui.get_ring_x());
            click(if rtl { 52. } else { 268. });
            assert_eq!(ui.get_events().as_str(), "AAMMMAM");
            ui.set_disabled(true);
            window.take_snapshot()?;
            click(ui.get_ring_x());
            click(if rtl { 52. } else { 268. });
            assert_eq!(ui.get_events().as_str(), "AAMMMAM");
            ui.hide()?;
        }
    }
    use slint::Model;
    let states = std::fs::read_to_string(std::env::args_os().nth(1).unwrap()).unwrap();
    assert_eq!(states.lines().count(), 66);
    for line in states.lines() {
        let fields: Vec<_> = line.split_whitespace().collect();
        let ui = Variant::new()?;
        ui.set_rtl(fields[0] == "1");
        ui.set_scale(fields[1].parse().unwrap());
        ui.set_mode(fields[2].parse().unwrap());
        ui.show()?;
        let window = ui.window();
        window.take_snapshot()?;
        let geometry: Vec<_> = ui.get_metrics().iter().collect();
        let expected: Vec<f32> = fields[3..9].iter().map(|s| s.parse().unwrap()).collect();
        assert_eq!(geometry, expected, "{line}");
        for id in fields[9].chars() {
            window.dispatch_event(WindowEvent::KeyPressed {
                text: Key::Tab.into(),
            });
            window.dispatch_event(WindowEvent::KeyReleased {
                text: Key::Tab.into(),
            });
            assert_eq!(ui.get_focused().as_str(), id.to_string(), "{line}");
        }
        for pair in geometry[2..].chunks(2) {
            if pair[1] == 0. {
                continue;
            }
            let position = slint::LogicalPosition::new(40. + pair[0] + pair[1] / 2., 40.);
            let button = PointerEventButton::Left;
            window.dispatch_event(WindowEvent::PointerPressed { position, button });
            window.dispatch_event(WindowEvent::PointerReleased { position, button });
        }
        assert_eq!(
            ui.get_events().as_str(),
            fields[10].trim_matches('-'),
            "{line}"
        );
        ui.hide()?;
    }
    Ok(())
}
