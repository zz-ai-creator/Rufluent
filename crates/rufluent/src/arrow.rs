use ruvue_runtime::app::OverlayGeometry;
use ruvue_runtime::tasks::{Tasks, WebSource};
use std::{cell::RefCell, rc::Rc};

pub(crate) fn stop<S>(tasks: &mut Tasks<S>) {
    tasks.cancel("anchor");
    tasks.cancel("viewport");
    tasks.cancel("ancestor-scroll");
}

#[derive(Clone, Copy)]
pub(crate) enum Alignment {
    Plain,
    Center,
    Start { rtl: bool },
}

/// Read the placed surface and its arrow before changing the insets.
/// A rotated arrow's client rectangle includes the transform.
pub(crate) fn watch<S: 'static>(
    tasks: &mut Tasks<S>,
    surface: fn(&S) -> Option<&str>,
    alignment: Alignment,
    update: impl Fn(&mut S, &'static str, Option<[f64; 2]>, f64) + Clone + 'static,
) {
    let watch_scroll = !matches!(alignment, Alignment::Plain);
    stop(tasks);
    let doc = tasks.host().document();
    let measure = move |s: &mut S| {
        let panel = doc.get_element_by_id(surface(s)?)?;
        let layer = panel.parent_element()?;
        let anchor = layer.parent_element()?;
        let placed = layer.overlay_geometry()?;
        let client = [panel.client_width()?, panel.client_height()?];
        if matches!(alignment, Alignment::Plain) {
            update(s, side(&placed)?, None, 0.);
        } else {
            let tip = panel.query_selector(".tip").ok()??;
            let edge = f64::from(tip.computed_style()?.width?);
            let shift = match alignment {
                Alignment::Start { rtl } => {
                    start_offset(&placed, client[0], panel.offset_width()?, edge, rtl)
                }
                _ => 0.,
            };
            let (side, x, y) = position(placed, client, edge)?;
            update(s, side, Some([x, y]), shift);
        }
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

fn side(placed: &OverlayGeometry) -> Option<&'static str> {
    match placed.side {
        "top" => Some("above"),
        "bottom" => Some("below"),
        "right" | "left" => Some(placed.side),
        _ => None,
    }
}

/// For a start-aligned popup, move the surface only when the anchor
/// cannot contain the padded arrow. The arrow itself can move on wide anchors.
fn start_offset(
    placed: &OverlayGeometry,
    client_width: u32,
    offset_width: u32,
    edge: f64,
    rtl: bool,
) -> f64 {
    let client = f64::from(client_width);
    let half = edge / 2.;
    let padding = 8f64.min(client / 2. - half - 1.);
    let available = placed.anchor.width / 2. - half - padding;
    // Floating UI aligns the border box by offsetWidth, then fits the arrow
    // within clientWidth. The layout box may have fractional CSS dimensions.
    let outer = f64::from(offset_width);
    let shift = if available < 0. {
        available - (outer - client) / 2.
    } else {
        0.
    };
    if rtl {
        placed.bounds.width - outer - shift
    } else {
        shift
    }
}

/// CSS insets relative to the padding box of the settled overlay.
fn position(
    placed: OverlayGeometry,
    client: [u32; 2],
    edge: f64,
) -> Option<(&'static str, f64, f64)> {
    let a = placed.anchor;
    let b = placed.bounds;
    if b.width <= 0. || b.height <= 0. || client.contains(&0) {
        return None;
    }
    // Floating UI shifts before snapping. A real shift can be smaller than
    // half a pixel, and an anchor can overlap the popup after clamping.
    let side = side(&placed)?;
    let [width, height] = client.map(f64::from);
    let (center, client) = if matches!(side, "above" | "below") {
        (a.x - b.x + (a.width - b.width) / 2., width)
    } else {
        (a.y - b.y + (a.height - b.height) / 2., height)
    };
    let half = edge / 2.;
    let limit = (client / 2.0 - 8.0 - half).max(1.0);
    let offset = client / 2.0 - half + center.clamp(-limit, limit);
    let (x, y) = match side {
        "above" => (offset, height - half),
        "below" => (offset, -half),
        "right" => (-half, offset),
        _ => (width - half, offset),
    };
    Some((side, x, y))
}

#[cfg(test)]
mod tests {
    use super::*;
    use ruvue_runtime::app::DomRect;

    fn placed(anchor: DomRect, bounds: DomRect, side: &'static str) -> OverlayGeometry {
        OverlayGeometry {
            anchor,
            bounds,
            side,
        }
    }

    #[test]
    fn a_custom_arrow_uses_its_own_edge() {
        let anchor = DomRect::new(0., 80., 50., 24.);
        let panel = DomRect::new(0., 0., 50., 42.);
        let (_, x, y) = position(placed(anchor, panel, "top"), [48, 40], 10.5).unwrap();
        assert_eq!([x, y], [18.75, 34.75]);
    }

    #[test]
    fn start_alignment_uses_the_measured_border_box_in_both_directions() {
        let popup = DomRect::new(0., 0., 61.765625, 42.);
        for (width, left) in [(16., -5.234375), (24., -1.234375), (48., 0.)] {
            let anchor = DomRect::new(0., 80., width, 24.);
            let p = placed(anchor, popup, "top");
            assert_eq!(start_offset(&p, 60, 62, 8.46875, false), left);
            assert_eq!(
                start_offset(&p, 60, 62, 8.46875, true),
                popup.width - 62. - left
            );
        }
    }

    #[test]
    fn vertical_flips_preserve_the_inline_anchor() {
        let trigger = DomRect::new(180., 356., 96., 32.);
        let panel = DomRect::new(154., 292., 122., 58.);
        let (side, x, y) = position(placed(trigger, panel, "top"), [120, 56], 8.46875).unwrap();
        assert_eq!(side, "above");
        assert_eq!(x + 4.234375 + 1., 74.);
        assert_eq!(y + 4.234375 + 1., 57.);
    }

    #[test]
    fn horizontal_flips_use_actual_edge_and_clamp_at_corners() {
        let trigger = DomRect::new(500., 10., 80., 32.);
        let panel = DomRect::new(392., 10., 100., 80.);
        let (side, x, y) = position(placed(trigger, panel, "left"), [98, 78], 11.296875).unwrap();
        assert_eq!(side, "left");
        assert_eq!(x + 5.6484375, 98.);
        assert_eq!(y + 5.6484375, 15.);
        let panel = DomRect::new(588., 10., 100., 28.);
        let (side, x, y) = position(placed(trigger, panel, "right"), [98, 26], 8.46875).unwrap();
        assert_eq!(side, "right");
        assert_eq!(x + 4.234375, 0.);
        assert_eq!(y + 4.234375, 14.);
    }

    #[test]
    fn center_uses_client_width_before_final_snap() {
        let trigger = DomRect::new(212., 12., 96., 32.);
        let panel = DomRect::new(211.2421875, 54., 97.515625, 28.);
        let (side, x, _) = position(placed(trigger, panel, "bottom"), [96, 26], 8.46875).unwrap();
        assert_eq!(side, "below");
        assert_eq!(x + 4.234375, 48.);
    }

    #[test]
    fn empty_boxes_or_unknown_side_provide_no_geometry() {
        let trigger = DomRect::new(100., 100., 100., 32.);
        let empty = DomRect::new(130., 140., 0., 56.);
        assert!(position(placed(trigger, empty, "top"), [88, 54], 8.46875).is_none());
        let overlap = DomRect::new(130., 90., 90., 56.);
        assert!(position(placed(trigger, overlap, ""), [88, 54], 8.46875).is_none());
        assert_eq!(
            position(placed(trigger, overlap, "left"), [88, 54], 8.46875)
                .unwrap()
                .0,
            "left"
        );
    }

    #[test]
    fn viewport_shift_is_preserved_before_device_snapping() {
        // The 48 independent Floating UI cases are generated by
        // tools/reference/overlay_arrow_geometry.cjs.
        let panel = DomRect::new(0., 52., 100., 28.);
        for (x, origin, expected) in [
            (1.25, 0.0, 44.015625),
            (1.5, 0.0, 44.265625),
            (1.75, 0.0, 44.515625),
            (2.0, 0.0, 44.765625),
            (2.25, 0.25, 44.765625),
            (2.5, 0.5, 44.765625),
            (25.25, 23.25, 44.765625),
            (101.75, 99.75, 44.765625),
            (102.0, 100.0, 44.765625),
            (102.25, 100.0, 45.015625),
            (102.5, 100.0, 45.265625),
            (102.75, 100.0, 45.515625),
        ] {
            let trigger = DomRect::new(x, 80., 96., 32.);
            let shifted = DomRect::new(origin, panel.y, panel.width, panel.height);
            let (_, left, _) =
                position(placed(trigger, shifted, "top"), [98, 26], 8.46875).unwrap();
            assert_eq!(left, expected);
        }
    }
}
