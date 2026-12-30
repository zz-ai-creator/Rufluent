"""Test the batch pixel checker on small synthetic frames. No renderer is needed."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import gallery_pixels as pixels
from visual_matrix import region_from_crop

from PIL import Image


class GalleryPixelsTest(unittest.TestCase):
    def setUp(self):
        root = Path("target/rust")
        root.mkdir(parents=True, exist_ok=True)
        self.folder = Path(tempfile.mkdtemp(dir=root, prefix="gallery-pixel-test-"))
        self.web = self.folder / "web.png"
        self.native = self.folder / "native.png"
        self.log = self.folder / "web.json"
        self.pairs = self.folder / "pairs.json"
        self.image = Image.new("RGB", (200, 200), "white")
        self.image.save(self.web)
        digest = hashlib.sha256(self.web.read_bytes()).hexdigest()
        self.log.write_text(json.dumps({"frames": [digest] * 5}))
        self.pair = dict(id="buttons", web=str(self.web), native=str(self.native),
                         state=f"{self.log}#/frames", scale=2)

    def test_direction_crop_has_one_focus_margin_and_preserves_probe_rounding(self):
        for scale in (1, 2):
            with self.subTest(scale=scale):
                # 49 pixels exceed 1% of 104x40, but would pass with a second 4px margin.
                diff = Image.new("L", (200 * scale, 100 * scale))
                diff.paste(9, (24 * scale, 24 * scale, 31 * scale, 31 * scale))
                zone = region_from_crop("label", [16, 16, 120, 56],
                                        [[24 - 0.25 / scale, 24]], round_at_scale=scale)
                item, = pixels.regions(dict(regions=[zone], scale=scale), diff)
                self.assertEqual(item["bounds"], [v * scale for v in (16, 16, 120, 56)])
                self.assertEqual(item["pixels"], 104 * 40 * scale**2)
                self.assertEqual(item["over8"], 49 * scale**2)
                self.assertEqual(item["flatPeak"], 9)
                del zone["probes"]
                self.assertTrue(pixels.regions(dict(regions=[zone], scale=scale), diff)[0]["flagged"])

    def test_editor_margin_samples_stay_inside_the_single_scored_crop(self):
        from editor_direction import editor_region

        for scale in (1, 2):
            with self.subTest(scale=scale):
                diff = Image.new("L", (160 * scale, 80 * scale))
                zone = editor_region("editor", [20, 12, 100, 32], scale, True)
                pair = dict(regions=[zone], scale=scale)
                diff.putpixel((21 * scale, 10 * scale), 2)
                item, = pixels.regions(pair, diff)
                self.assertEqual(item["bounds"], [n * scale for n in (16, 8, 124, 48)])
                self.assertEqual(item["pixels"], 108 * 40 * scale**2)
                self.assertEqual((item["over8"], item["flatPeak"], item["flagged"]), (0, 2, True))
                diff.putpixel((21 * scale, 10 * scale), 1)
                self.assertFalse(pixels.regions(pair, diff)[0]["flagged"])
                for key, point in [("probes", [21, 10]), ("marginProbes", [21, 7]),
                                   ("marginProbes", [21, 48]), ("marginProbes", [21, 12])]:
                    zone[key].append(point)
                    with self.assertRaises(ValueError):
                        pixels.regions(pair, diff)
                    zone[key].pop()

    def test_direction_state_requires_a_single_complete_frame_series(self):
        sha = hashlib.sha256(self.web.read_bytes()).hexdigest()
        path = self.folder / "direction.json"
        pair = dict(self.pair, state=f"{path}#/states/0")
        for data, valid in [({"hashes": [sha] * 5, "groups": []}, True),
                            ({"frames": [sha] * 5}, True), ({"hashes": [sha] * 4}, False),
                            ({"hashes": [sha] * 4 + ["0" * 64]}, False),
                            ({"hashes": [sha] * 5, "frames": []}, False), ({}, False)]:
            with self.subTest(data=data):
                path.write_text(json.dumps({"states": [data]}))
                pixels.read.cache_clear()
                if valid:
                    pixels.stable(pair, self.web, sha)
                else:
                    with self.assertRaises(ValueError):
                        pixels.stable(pair, self.web, sha)

    def test_desktop_moved_and_removed_regions(self):
        old, new = self.folder / "old", self.folder / "new"
        key = "light-2"
        page = key + "-demo.png"

        def save(folder, shift):
            folder.mkdir()
            image = Image.new("RGB", (1760, 1280), "white")
            if shift:
                image.putpixel((2, 2), (254, 255, 255))
            image.save(folder / page)
            digest = hashlib.sha256((folder / page).read_bytes()).hexdigest()
            (folder / "report.json").write_text(json.dumps({key: {"demo": digest}}))
            nodes = [
                dict(id=1, type="div", layoutBounds=dict(x=0, y=0, width=100, height=100)),
                dict(id=2, type="span", layoutBounds=dict(x=shift, y=0, width=10, height=10)),
                dict(id=3, type="span", layoutBounds=dict(x=-50, y=0, width=10, height=10)),
            ]
            shape = dict(id=None, type=None, template=None, accessibilityHidden=True, role=None,
                         elementId=None, focused=False, layoutBounds=dict(x=40, y=20, width=2, height=2))
            nodes.extend([shape, shape.copy()])
            if not shift:
                nodes.append(dict(id=4, type="span", layoutBounds=dict(x=0, y=0, width=1, height=1)))
            (folder / (key + ".regions.json")).write_text(json.dumps({page: dict(sha256=digest, nodes=nodes)}))

        save(old, 0)
        save(new, 50)
        command = [sys.executable, "-B", Path(__file__).with_name("gallery_pixels.py"),
                   "--desktop", old, new, "--regions"]
        result = subprocess.run(command, capture_output=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        path = Path(result.stdout.decode().splitlines()[0])
        report = json.loads((path / "report.json").read_bytes())
        self.assertEqual(report["summary"]["regions"], 6)
        self.assertEqual(report["summary"]["flaggedRegions"], 3)
        zones = {r["name"]: r for r in report["frames"][0]["regions"]}
        self.assertIn("Paint shape @3 (old/new)", zones)
        self.assertIn("Paint shape @4 (old/new)", zones)
        self.assertEqual(zones["span #2 (old)"]["bounds"], [0, 0, 28, 28])
        self.assertEqual(zones["span #2 (new)"]["different"], 0)
        self.assertEqual(zones["span #4 (old)"]["peak"], 1)
        self.assertEqual(zones["div #1 (old/new)"]["over8"], 0)
        file = new / (key + ".regions.json")
        frame = json.loads(file.read_bytes())[page]
        invalid = dict(frame["nodes"][-1], focused=True)
        for bad in [{page: dict(frame, nodes=[invalid])}, {}, {page: dict(frame, sha256="changed")}, {page: dict(frame, nodes=frame["nodes"] * 2)}]:
            file.write_text(json.dumps(bad))
            self.assertEqual(subprocess.run(command, capture_output=True).returncode, 2)

    def compare(self, code):
        self.image.save(self.native)
        self.pairs.write_text(json.dumps([self.pair]))
        proc = subprocess.run([sys.executable, "-B", Path(__file__).with_name("gallery_pixels.py"),
                               "--pairs", self.pairs], capture_output=True)
        self.assertEqual(proc.returncode, code, proc.stderr)
        output = Path(proc.stdout.decode().splitlines()[0])
        return json.loads((output / "report.json").read_bytes())

    def test_local_failure_passes_full_frame(self):
        # At 2x a 2x2 CSS box plus 4px margins is 20x20 physical pixels.
        self.pair["regions"] = [dict(name="first", box=[10, 10, 2, 2]),
                                dict(name="second", box=[40, 10, 2, 2], probes=[[41, 11]])]
        for i in range(4):
            self.image.putpixel((20 + i, 20), (255, 246, 255))
        self.image.putpixel((22, 21), (247, 255, 255))
        self.image.putpixel((82, 22), (255, 255, 254))
        frame, = self.compare(0)["frames"]
        first, second = frame["regions"]
        self.assertEqual((first["different"], first["over8"], first["ratio"]), (5, 4, 0.01))
        self.assertEqual(second["flatPeak"], 1)
        self.image.putpixel((12, 12), (246, 255, 255))
        self.image.putpixel((82, 22), (255, 255, 253))
        report = self.compare(1)
        self.assertEqual(report["summary"]["flaggedRegions"], 2)
        self.assertEqual(report["summary"]["flaggedFrames"], 0)
        self.assertTrue(report["frames"][0]["flagged"])

    def test_same_pixels_share_a_map_and_keep_independent_regions(self):
        self.image.putpixel((82, 22), (250, 255, 255))
        self.image.save(self.native)
        pairs = []
        for i in range(4):
            copy = self.folder / f"{i}.png"
            copy.write_bytes(self.native.read_bytes())
            pairs.append(dict(self.pair, id=f"p{i}", native=str(copy),
                              regions=[dict(name="local", box=[40, 10, 2, 2], probes=[[41, 11]])]))
        # Invalid and valid inputs with identical byte pairs must be checked independently.
        pairs[0]["state"] = str(self.log) + "#/missing"
        pairs[1]["regions"][0]["box"] = [10, 10, 2, 2]
        pairs[3]["scale"] = 1
        with patch.object(pixels, "frame_difference", wraps=pixels.frame_difference) as measure:
            summary = pixels.run(pairs, self.folder, False)
        self.assertEqual(measure.call_count, 1)
        self.assertEqual(summary["invalid"], 2)
        self.assertEqual(summary["uniqueFramePairs"], 1)
        report = json.loads((self.folder / "report.json").read_bytes())
        self.assertEqual([e["index"] for e in report["errors"]], [0, 1])
        a, b = report["frames"]
        self.assertTrue(a["flagged"])
        self.assertFalse(b["flagged"])
        self.assertEqual([a["id"], b["id"]], ["p2", "p3"])
        self.assertNotEqual(a["native"], b["native"])

    def test_bad_baseline_cannot_follow_good_copy(self):
        self.image.save(self.native)
        copy = self.folder / "copy.png"
        copy.write_bytes(self.native.read_bytes())
        wrong = self.folder / "different.json"
        wrong.write_text('{"frames":[]}')
        items = [self.pair, dict(self.pair, id="late", native=str(copy), state=f"{wrong}#/frames")]
        summary = pixels.run(items, self.folder, False)
        self.assertEqual((summary["compared"], summary["invalid"]), (1, 1))

    def test_different_reference_does_not_share_a_map(self):
        self.image.save(self.native)
        other = self.folder / "second.png"
        self.image.putpixel((15, 15), (255, 0, 0))
        self.image.save(other)
        state = self.folder / "other.json"
        state.write_text(json.dumps({"frames": [pixels.sha(other)] * 5}))
        pair = dict(self.pair, id="second", web=str(other), state=f"{state}#/frames")
        result = pixels.run([self.pair, pair], self.folder, False)
        self.assertEqual(result["uniqueFramePairs"], 2)
        self.assertEqual((result["identical"], result["over8"]), (1, 1))

    def test_viewport_edge_and_invalid_samples(self):
        self.pair["regions"] = [dict(name="edge", box=[0, 0, 1, 1])]
        region, = self.compare(0)["frames"][0]["regions"]
        self.assertEqual(region["bounds"], [0, 0, 10, 10])
        self.assertEqual(region["pixels"], 100)
        for invalid in [dict(name="edge", box=[40, 40, 4, 4]),
                        dict(name="offscreen", box=[0, 100, 4, 4]),
                        dict(name="bad probe", box=[5, 5, 1, 1], probes=[[0, 0]])]:
            with self.subTest(region=invalid):
                self.pair["regions"].append(invalid)
                self.assertEqual(self.compare(2)["summary"]["invalid"], 1)
                self.pair["regions"].pop()
        self.log.write_text('{"frames":[]}')
        self.assertEqual(self.compare(2)["summary"]["invalid"], 1)


if __name__ == "__main__":
    unittest.main()
