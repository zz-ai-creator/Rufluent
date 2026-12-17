use slint::ComponentHandle;
use std::path::PathBuf;

slint::slint! {
    #[edition="1.19"]
    export { Sample } from "../../.local/avatar-members/native.slint";
}

fn main() -> Result<(), slint::PlatformError> {
    let dir = PathBuf::from(std::env::args_os().nth(1).unwrap());
    let ui = Sample::new()?;
    ui.show()?;
    let window = ui.window();
    for percent in [100, 125, 150] {
        let scale_factor = percent as f32 / 100.;
        window.dispatch_event(slint::platform::WindowEvent::ScaleFactorChanged { scale_factor });
        window.set_size(slint::LogicalSize::new(768., 480.).to_physical(scale_factor));
        for theme in 0..7 {
            ui.set_theme(theme);
            let image = window.take_snapshot()?;
            assert_eq!(
                (image.width(), image.height()),
                (768 * percent / 100, 480 * percent / 100)
            );
            std::fs::write(
                dir.join(format!("native-{percent}-{theme}.rgba")),
                image.as_bytes(),
            )
            .unwrap();
        }
    }
    ui.hide()?;
    let probe = overflow::OverflowProbe::new()?;
    probe.show()?;
    probe.set_amount(250);
    probe.invoke_show_list();
    let snapshot = || probe.window().take_snapshot().unwrap();
    let full = snapshot();
    assert!(probe.get_expanded());
    assert_eq!(probe.get_rows(), 3);
    probe.set_limit(1);
    let reduced = snapshot();
    // The counter stays the same. Check the popup below the trigger.
    let offset = 64 * full.width() as usize * 4;
    assert!(full.as_bytes()[offset..] != reduced.as_bytes()[offset..]);
    probe.set_amount(0);
    snapshot();
    assert!(probe.get_expanded());
    assert_eq!(probe.get_rows(), 1);

    probe
        .window()
        .dispatch_event(slint::platform::WindowEvent::KeyPressed {
            text: slint::platform::Key::Escape.into(),
        });
    snapshot();
    assert!(!probe.get_expanded());
    assert!(probe.get_focused());
    probe.invoke_show_list();
    snapshot();
    assert!(probe.get_expanded());
    probe.invoke_hide_list();
    snapshot();
    assert!(!probe.get_expanded());
    probe.invoke_show_list();
    snapshot();
    assert!(probe.get_expanded());
    probe.set_limit(0);
    snapshot();
    assert_eq!(probe.get_rows(), 0);
    assert!(!probe.get_expanded());
    probe.set_controlled(true);
    probe.set_limit(12);
    snapshot();
    let before = probe.get_events();
    probe.invoke_show_list();
    snapshot();
    assert!(!probe.get_expanded());
    assert_eq!(probe.get_events(), before + 1);
    assert!(probe.get_requested());
    probe.set_external_open(true);
    snapshot();
    assert!(probe.get_expanded());
    assert_eq!(probe.get_events(), before + 1);
    probe
        .window()
        .dispatch_event(slint::platform::WindowEvent::KeyPressed {
            text: slint::platform::Key::Escape.into(),
        });
    snapshot();
    assert!(probe.get_expanded());
    assert!(!probe.get_requested());
    assert_eq!(probe.get_events(), before + 2);
    let start = snapshot();
    probe
        .window()
        .dispatch_event(slint::platform::WindowEvent::KeyPressed {
            text: slint::platform::Key::End.into(),
        });
    let scrolled = snapshot();
    assert!(start.as_bytes() != scrolled.as_bytes());
    let click = |x, y| {
        use slint::platform::{PointerEventButton, WindowEvent};
        let position = slint::LogicalPosition::new(x, y);
        let button = PointerEventButton::Left;
        probe
            .window()
            .dispatch_event(WindowEvent::PointerPressed { position, button });
        probe
            .window()
            .dispatch_event(WindowEvent::PointerReleased { position, button });
        snapshot();
    };
    click(240., 150.);
    assert_eq!(probe.get_events(), before + 2);
    click(10., 10.);
    assert!(probe.get_visible_on_request());
    assert!(
        scrolled.as_bytes() == snapshot().as_bytes(),
        "Rejected dismissal changed the viewport"
    );
    assert!(probe.get_expanded());
    assert_eq!(probe.get_events(), before + 3);
    assert!(!probe.get_requested());
    probe.set_external_open(false);
    snapshot();
    assert!(!probe.get_expanded());
    assert_eq!(probe.get_events(), before + 3);
    probe.set_bottom(true);
    probe.set_external_open(true);
    snapshot();
    click(240., 120.);
    assert_eq!(
        probe.get_events(),
        before + 3,
        "Bottom trigger did not flip"
    );
    probe.set_external_open(false);
    snapshot();
    probe.set_bottom(false);
    probe.set_controlled(false);
    probe.invoke_show_list();
    snapshot();
    click(10., 10.);
    assert!(!probe.get_expanded());
    assert_eq!(probe.get_events(), before + 5);
    probe.hide()?;
    let initial = overflow::DefaultProbe::new()?;
    initial.show()?;
    initial.window().take_snapshot()?;
    assert!(initial.get_expanded());
    initial.invoke_dismiss();
    initial.window().take_snapshot()?;
    assert!(!initial.get_expanded());
    Ok(())
}

mod overflow {
    slint::slint! {
        #[edition="1.19"]
        import { RAvatarGroupPopover, RAvatarGroup } from "../../base/avatar.slint";
        export component DefaultProbe inherits Window {
            width: 480px; height: 360px;
            out property <bool> expanded: group.expanded;
            public function dismiss() { group.close(); }
            group := RAvatarGroup {
                x: 224px; y: 24px; default-open: true; max-inline: 2;
                members: [{name:"Ada"},{name:"Grace"},{name:"Alan"}];
            }
        }
        export component OverflowProbe inherits Window {
            width: 480px; height: 360px;
            in property <bool> controlled;
            in property <bool> bottom;
            in property <bool> external-open;
            out property <int> events;
            out property <bool> requested;
            out property <bool> visible-on-request;
            in property <int> amount;
            in property <int> limit: 3;
            out property <bool> expanded: trigger.expanded;
            out property <int> rows: trigger.row-count;
            out property <bool> focused: trigger.trigger-focused;
            public function show-list() { trigger.open(); }
            public function hide-list() { trigger.close(); }
            trigger := RAvatarGroupPopover {
                x: 224px; y: root.bottom ? 312px : 24px;
                viewport-width: root.width; viewport-height: root.height;
                controlled: root.controlled; external-open: root.external-open;
                open-change(value) => { root.visible-on-request = self.expanded; root.events += 1; root.requested = value; }
                count: root.amount; member-limit: root.limit;
                members: [{name:"Ada Lovelace",initials:"AL"},
                          {name:"Grace Hopper",initials:"GH"},
                          {name:"Alan Turing",initials:"AT"},
                          {name:"Barbara",initials:"B"},{name:"Chris",initials:"C"},
                          {name:"Drew",initials:"D"},{name:"Evan",initials:"E"},
                          {name:"Fran",initials:"F"},{name:"Gill",initials:"G"},
                          {name:"Helen",initials:"H"},{name:"Iris",initials:"I"},
                          {name:"Jill",initials:"J"}];
            }
        }
    }
}
