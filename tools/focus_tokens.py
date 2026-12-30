"""Check the public focus color contract in a keyboard walk, separate from pixel parity."""
import json

from PIL import Image

from visual_matrix import VisualMatrix, digest


LABELS = ("Calendar", "Files", "Hue", "Saturation", "View more people.", "Card", "Help",
          "Amber", "3", "First", "Dismiss", "Design", "Remove", "Notification")
WEB_TARGETS = ("NavItem", "ColorSlider__input", "ColorArea__inputX", "ColorArea__inputY",
               "AvatarGroupPopover__triggerButton", "Card__checkbox", "InfoButton", "ListItem",
               *["RatingItem__fullValueInput"] * 5, "TeachingPopoverCarouselNavButton",
               "TeachingPopoverHeader__dismissButton", "TreeItem", "Tag", "ToastContainer")


def reference(source):
    data = json.loads(source.read_bytes())
    assert data["version"] == "9.75.0" and data["browser"].startswith("159.")
    rows = data["rows"]
    assert rows[0]["label"] == "Calendar"
    assert [r["target"] for r in rows[1:]] == ["fui-" + name for name in WEB_TARGETS]
    for row in rows:
        marker, = row["matches"]
        assert marker["value"] == "2px solid rgb(205, 19, 111)"
    return digest(source)


def walk(matrix, theme, scale):
    key = f"{theme}-{scale}"
    actions = [{"advanceMs": 500}]

    def tab(name):
        actions.extend([{"key": "Tab"}, {"advanceMs": 400}, {"tree": True},
                        {"screenshot": (matrix.root / f"{key}-{name}.png").as_posix()}])

    for i in range(18):
        tab(i)
    actions.extend([{"pointerMove": [44, 34]}, {"pointerDown": [44, 34]},
                    {"pointerUp": [44, 34]}, {"pointerMove": [1, 1]}])
    for i in range(1, 15):
        tab(f"standard-{i}")
    matrix.add(key, theme, scale, actions, motion="reduce")


def geometry(nodes):
    return [(n.get("role"), n.get("label"), n.get("layoutBounds"), n.get("bounds"))
            for n in nodes]


def inspect(matrix, key, result):
    trees = [s["elements"] for s in result["steps"] if "elements" in s]
    assert len(trees) == 32
    cases = matrix.report["cases"][key] = []
    for i, label in enumerate(LABELS, 1):
        colors = []
        before, after = trees[i], trees[17 + i]
        if geometry(before) != geometry(after):
            matrix.report["issues"].append([key, label, "geometry"])
        # Hover and focus can mount a fresh tooltip. Check node lifetime separately
        # from ordered geometry, including every box of transient content.
        visible = [{n.get("id") for n in tree} for tree in trees[i:18 + i]]
        for a, b in zip(before, after):
            old, new = a.get("id"), b.get("id")
            if old == new:
                continue
            remounted = (old is not None and new is not None and old not in visible[-1]
                         and new not in visible[0] and any(not {old, new} & ids for ids in visible))
            if a.get("focused") or b.get("focused") or not remounted:
                matrix.report["issues"].append([key, label, "identity", old, new])
            matrix.report.setdefault("idChanges", []).append([key, label, old, new])
        for index, name in [(i, i), (17 + i, f"standard-{i}")]:
            focused = [e for e in trees[index] if e.get("focused")]
            if [e["label"] for e in focused] != [label]:
                matrix.report["issues"].append([key, name, label, "focus", [e["label"] for e in focused]])
            with Image.open(matrix.root / f"{key}-{name}.png") as image:
                colors.append(sum(n for n, color in image.convert("RGB").getcolors(image.width * image.height)
                                  if color == (205, 19, 111)))
        if not colors[0] or colors[1]:
            matrix.report["issues"].append([key, label, "focus token", colors])
        cases.append([label, colors])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    m = VisualMatrix("themes", prefix="focus-token")
    m.report["reference"] = {}
    for theme in ("light", "dark"):
        m.report["reference"][theme] = reference(m.args.reference / f"{theme}.json")
        for scale in (1, 2):
            walk(m, theme, scale)
    for key, result in m.run(source="examples/themes/src/FocusTokens.rv").items():
        inspect(m, key, result)
    (m.out / "report.json").write_text(json.dumps(m.report, indent=2), encoding="utf-8")
    print("Issues", len(m.report["issues"]), m.report["issues"][:3])
    raise SystemExit(int(bool(m.report["issues"])))
