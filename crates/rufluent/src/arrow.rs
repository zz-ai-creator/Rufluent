use ruvue_runtime::app::DomRect;
use ruvue_runtime::tasks::{Tasks, WebSource};
use std::{cell::RefCell, rc::Rc};

pub(crate) fn stop<S>(tasks: &mut Tasks<S>) {
    tasks.cancel("anchor");
    tasks.cancel("viewport");
    tasks.cancel("ancestor-scroll");
}

/// Re-read both rectangles after placement. Only ancestors of this anchor
/// can move it by scrolling. Dropping the tasks also drops their listeners.
pub(crate) fn watch<S: 'static>(
    tasks: &mut Tasks<S>,
    surface: fn(&S) -> Option<&str>,
    watch_scroll: bool,
    update: impl Fn(&mut S, DomRect, DomRect) + Clone + 'static,
) {
    stop(tasks);
    let doc = tasks.host().document();
    let measure = move |s: &mut S| {
        let layer = doc.get_element_by_id(surface(s)?)?.parent_element()?;
        let anchor = layer.parent_element()?;
        let a = anchor.get_bounding_client_rect()?;
        let b = layer.get_bounding_client_rect()?;
        update(s, a, b);
        Some(anchor)
    };
    let first = measure.clone();
    let scrolls = Rc::new(RefCell::new(Vec::new()));
    let watch = scrolls.clone();
    tasks
        .after_frame("anchor", move |s| {
            let Some(anchor) = first(s) else {
                return;
            };
            if !watch_scroll {
                return;
            }
            let mut ancestor = anchor.parent_element();
            while let Some(node) = ancestor {
                if let Some(sub) =
                    node.add_event_listener(ruvue_runtime::events::Kind::Scroll, Default::default())
                {
                    watch.borrow_mut().push(sub);
                }
                ancestor = node.parent_element();
            }
        })
        .expect("valid overlay frame");
    if watch_scroll {
        let refresh = measure.clone();
        tasks
            .on_web_ready("ancestor-scroll", &[WebSource::Input], move |s| {
                let mut moved = false;
                for sub in scrolls.borrow().iter() {
                    moved |= !sub.drain().is_empty();
                }
                if moved {
                    refresh(s);
                }
            })
            .expect("valid overlay scroll subscription");
    }
    tasks
        .on_web_ready("viewport", &[WebSource::Viewport], move |s| {
            measure(s);
        })
        .expect("valid overlay viewport subscription");
}

/// CSS insets relative to the padding box of the settled overlay.
pub(crate) fn position(
    a: DomRect,
    b: DomRect,
    align: &str,
    rtl: bool,
    small: bool,
) -> Option<(&'static str, f64, f64)> {
    if a.width <= 0. || a.height <= 0. || b.width <= 0. || b.height <= 0. {
        return None;
    }
    // Use the resolved edge, including a flip near a viewport boundary.
    let side = if b.y + b.height <= a.y {
        "above"
    } else if b.y >= a.y + a.height {
        "below"
    } else if b.x >= a.x + a.width {
        "right"
    } else if b.x + b.width <= a.x {
        "left"
    } else {
        return None;
    };

    // Floating UI computes the arrow before the final device-pixel snap.
    let (target, size, nominal) = if matches!(side, "above" | "below") {
        let start = (a.width - b.width) / 2.0;
        let ideal = match align {
            "above-center" => 0.0,
            "below-right" => -start,
            "below-left" => start,
            _ if rtl => -start,
            _ => start,
        };
        (a.x + a.width / 2.0 - b.x, b.width, ideal)
    } else {
        (
            a.y + a.height / 2.0 - b.y,
            b.height,
            (a.height - b.height) / 2.0,
        )
    };
    let measured = target - size / 2.0;
    let center = if (measured - nominal).abs() <= 0.5 {
        nominal
    } else {
        measured
    };
    // clientWidth excludes the two borders and rounds to CSS pixels.
    let client = size.round() - 2.0;
    // Half the layout edge of the 6px or 8px rotated square in overlay-arrow.css.
    let half = if small { 4.234375 } else { 5.6484375 };
    let limit = (client / 2.0 - 8.0 - half).max(1.0);
    let offset = client / 2.0 - half + center.clamp(-limit, limit);
    let (x, y) = match side {
        "above" => (offset, b.height - 2.0 - half),
        "below" => (offset, -half),
        "right" => (-half, offset),
        _ => (b.width - 2.0 - half, offset),
    };
    Some((side, x, y))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn vertical_flips_preserve_the_inline_anchor() {
        let trigger = DomRect::new(180., 356., 96., 32.);
        let panel = DomRect::new(154., 292., 122., 58.);
        let (side, x, y) = position(trigger, panel, "below-start", true, true).unwrap();
        assert_eq!(side, "above");
        assert_eq!(x + 4.234375 + 1., 74.);
        assert_eq!(y + 4.234375 + 1., 57.);
    }

    #[test]
    fn horizontal_flips_use_actual_edge_and_clamp_at_corners() {
        let trigger = DomRect::new(500., 10., 80., 32.);
        let panel = DomRect::new(392., 10., 100., 80.);
        let (side, x, y) = position(trigger, panel, "right-start", false, false).unwrap();
        assert_eq!(side, "left");
        assert_eq!(x + 5.6484375, 98.);
        assert_eq!(y + 5.6484375, 15.);
        let panel = DomRect::new(588., 10., 100., 28.);
        let (side, x, y) = position(trigger, panel, "right-start", false, true).unwrap();
        assert_eq!(side, "right");
        assert_eq!(x + 4.234375, 0.);
        assert_eq!(y + 4.234375, 14.);
    }

    #[test]
    fn center_uses_client_width_before_final_snap() {
        let trigger = DomRect::new(212., 12., 96., 32.);
        let panel = DomRect::new(211., 54., 97.515625, 28.);
        let (side, x, _) = position(trigger, panel, "above-center", false, true).unwrap();
        assert_eq!(side, "below");
        assert_eq!(x + 4.234375, 48.);
    }

    #[test]
    fn overlapping_or_empty_boxes_have_no_unambiguous_edge() {
        let trigger = DomRect::new(100., 100., 100., 32.);
        for bounds in [
            DomRect::new(130., 90., 90., 56.),
            DomRect::new(130., 140., 0., 56.),
        ] {
            assert!(position(trigger, bounds, "above-center", false, true).is_none());
        }
    }
}
