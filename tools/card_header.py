"""Measure header grid, footer and action slots independently from the Gallery shell."""
import json
from type_matrix import score_frame
from visual_matrix import VisualMatrix, digest


def boxes(elements):
    nodes = sorted(elements, key=lambda n: n["id"])

    def index(role, label):
        i, = [i for i, n in enumerate(nodes) if (n["role"] or "", n["label"]) == (role, label)]
        return i

    def before(label):
        i = index("", label)
        assert nodes[i-1]["type"] == "div"
        return i-1

    ordered = []
    for name, title, description, action in [
        ("Launch brief", "Quarterly report", "Finance team", "View report"),
        ("Files", "Project", "Updated today", "Open"),
        ("Summary", "Roadmap", None, "Download report"),
        ("Details", "Release plan", "Approved", None),
    ]:
        group = index("Group", name)
        ordered.extend([group, group+1, before(title)])
        if description:
            ordered.append(before(description))
        if action:
            ordered.append(index("Button", action))
        if name == "Launch brief":
            save = index("Button", "Save report")
            ordered.extend([save-1, save, index("Button", "Share report")])
    return [nodes[i]["layoutBounds"] for i in ordered]


def run():
    matrix = VisualMatrix("cards", prefix="card-header")
    refs = {}
    for theme in ("light", "dark"):
        for scale in (1, 2):
            key = f"{theme}-{scale}"
            source = matrix.args.reference / (key+".json")
            data = json.loads(source.read_bytes())
            assert (data["version"],data["scale"],data["theme"]) == ("9.75.0",scale,theme)
            assert data["hashes"] == [digest(source.with_suffix(".png"))]*5
            rows = data["rows"]
            assert len(rows) == 21 and [r["label"] for r in rows if r["role"]=="fui-Button"] == [
                "View report", "Save report", "Share report", "Open", "Download report"]
            refs[key] = source, scale, rows
            matrix.add(key, theme, scale, [{"tree": True}, {"screenshot": (matrix.root / (key+".png")).as_posix()}])
    results = matrix.run(source="examples/cards/src/HeaderLayout.rv")
    for key, (source, scale, rows) in refs.items():
        steps = results[key]["steps"]
        assert len(steps) == 2 and all(s["ok"] for s in steps)
        score_frame(matrix, key, source, scale, (644,432), rows, boxes(steps[0]["elements"]))
    matrix.finish()
    issues = matrix.report["issues"]
    print(len(issues), "issues")
    return int(bool(issues))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    raise SystemExit(run())
