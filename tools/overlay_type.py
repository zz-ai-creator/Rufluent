"""Measure live Fluent overlay text and avatar count typography under two providers."""
import json
from type_matrix import score_frame
from visual_matrix import VisualMatrix, digest

SURFACES = {
    "MenuPopover": "File actions",
    "PopoverSurface": "File details",
    "Tooltip__content": "Save a copy",
    "DialogSurface": "Report ready",
    "OverlayDrawer": "Project files",
}


def collect(matrix, variants):
    cases = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            for kind, column in variants:
                key = f"{theme}-{scale}-{kind}-{column}"
                source = matrix.args.reference / (key + ".json")
                data = json.loads(source.read_bytes())
                assert (data["version"],data["kind"],data["theme"],data["scale"]) == ("9.75.0",kind,theme,scale)
                assert data["hashes"] == [digest(source.with_suffix(".png"))] * 5
                rows = data["rows"]
                labels = [f"+{n}" for n in range(2,8)] * 2 if kind == "Counts" else [SURFACES[kind]]
                assert [r["label"] for r in rows] == labels
                assert all((r["fontFamily"] == "Arial") == bool(column or i>=6) for i,r in enumerate(rows))
                steps = []
                if kind == "Tooltip__content":
                    steps.append({"pointerMove":data["point"]})
                elif kind != "Counts":
                    steps.extend([{"clickAt":data["point"]}, {"pointerMove":[8,8]}])
                steps.extend([{"advanceMs":500}, {"tree":True},
                              {"screenshot":(matrix.root/(key+".png")).as_posix()}])
                matrix.add(key,theme,scale,steps,motion="reduce")
                cases[key] = source, kind, scale, rows, len(steps)
    return cases


def boxes(elements, kind):
    if kind == "Counts":
        buttons = [n for n in elements if n["role"] == "Button" and n["label"] == "View more people."]
        assert len(buttons) == 12
        return [n["layoutBounds"] for n in sorted(buttons,key=lambda n:n["id"])]
    nodes = sorted(elements,key=lambda n:n["id"])
    text = SURFACES[kind]
    assert any(n["label"] == text for n in nodes)
    if kind == "MenuPopover":
        i, = [i for i,n in enumerate(nodes) if n["label"] == text and n["type"]=="text"]
        assert i >= 2 and nodes[i-2]["type"] == "div"
        return [nodes[i-2]["layoutBounds"]]
    role = {"PopoverSurface":"Group", "Tooltip__content":"Tooltip",
            "DialogSurface":"Dialog", "OverlayDrawer":"Dialog"}[kind]
    name = {"PopoverSurface":"Status", "DialogSurface":"Report",
            "OverlayDrawer":"Files","Tooltip__content":text}[kind]
    return [n["layoutBounds"] for n in nodes if n["role"] == role and n["label"] == name]


def run(*, shadows=False):
    matrix = VisualMatrix("popovers", prefix="overlay-shadow" if shadows else "overlay-type")
    if shadows:
        # These use blurred box shadows. Tooltip and Popover use filter effects.
        variants = [(k, c) for c in range(2) for k in ("MenuPopover", "DialogSurface", "OverlayDrawer")]
    else:
        variants = [("Counts", 0)] + [(k, c) for c in range(2) for k in SURFACES]
    cases = collect(matrix, variants)
    results = matrix.run(source="examples/popovers/src/Typography.rv")
    issues = matrix.report["issues"]
    for key,(source,kind,scale,rows,count) in cases.items():
        steps = results[key]["steps"]
        assert len(steps) == count and all(s["ok"] for s in steps)
        actual = boxes(steps[-2]["elements"], kind)
        assert len(actual) == len(rows), (key,len(actual))
        score_frame(matrix, key, source, scale, (680,520), [dict(r,role=kind) for r in rows], actual)
    matrix.finish()
    print(len(issues),"issues")
    return int(bool(issues))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
