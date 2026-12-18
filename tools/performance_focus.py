"""Compare the two pointer-activated rows with a stable React capture."""
import json

from PIL import Image, ImageChops
from performance_fixtures import ROOT, generate, sha
from performance_visual import verify_saved


def compare():
    folder = ROOT / "focus"
    web = json.loads((folder / "web.json").read_bytes())
    if web["version"] != "9.75.0" or set(web["frames"]) != {"batch", "recovery"}:
        raise ValueError("Unexpected browser workload")
    manifest = generate(check=True)
    results = {}
    for engine in ("quickjs", "v8"):
        archive = ROOT / ("visual-" + engine)
        rows = {}
        cli = None
        for variant in ("app", "baseline", "control"):
            record = json.loads((archive / variant / "result.json").read_bytes())
            expected = manifest["sources"] if variant == "app" else manifest["variants"][variant]
            if record["sources"] != expected or record["engine"] != engine:
                raise ValueError("Stale native frames")
            if cli is not None and record["cli"] != cli:
                raise ValueError("Mixed CLI versions")
            cli = record["cli"]
            verify_saved(archive, variant, engine, record)
            for frame, y in (("batch", 32), ("recovery", 568)):
                source = folder / (frame + ".png")
                entry = web["frames"][frame]
                state = entry["state"]
                if entry["hashes"] != [sha(source.read_bytes())] * 5:
                    raise ValueError("Unstable reference")
                if [state[k] for k in ("x", "y", "width", "height")] != [0, y, 800, 32]:
                    raise ValueError("Unexpected browser bounds")
                if not state["focused"] or state["hover"] or state["fluent"]:
                    raise ValueError("Pointer activation did not settle")
                box = (0, y, 800, y + 32)
                with Image.open(source) as ref, Image.open(archive / variant / (frame + ".png")) as image:
                    if ref.size != (800, 600) or image.size != ref.size:
                        raise ValueError("Different viewport")
                    diff = ImageChops.difference(ref.convert("RGB").crop(box), image.convert("RGB").crop(box))
                count = sum(n for n, rgb in diff.getcolors(800 * 32) if any(rgb))
                rows.setdefault(frame, {})[variant] = dict(pixels=count, peak=[hi for _, hi in diff.getextrema()])
                diff.save(folder / f"{engine}-{frame}-{variant}-diff.png")
        results[engine] = dict(cli=cli, rows=rows)
    report = dict(browser=web["browser"], engines=results)
    (folder / "comparison.json").write_bytes((json.dumps(report, indent=2) + "\n").encode())
    for engine, result in results.items():
        print(engine, result["rows"])
    return int(any(item["pixels"] for result in results.values()
                   for row in result["rows"].values() for item in row.values()))


if __name__ == "__main__":
    raise SystemExit(compare())
