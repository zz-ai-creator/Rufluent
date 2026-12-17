"""Check ink bounds in the mixed-script data fixture on a private desktop."""
import os, subprocess, sys, csv
import numpy as np
from pathlib import Path
from PIL import Image
from hidden_viewer import run_hidden

repo = Path(__file__).resolve().parents[1]
subprocess.run([sys.executable, "-I", "tools/windows-lcd.py"], cwd=repo, check=True)
subprocess.run(["cargo", "build", "--manifest-path", "verify/text-lcd/Cargo.toml", "--bin", "locale-probe",
                "--locked", "--target-dir", ".local/text-cargo", "-j", "6"], cwd=repo, check=True, timeout=210)
os.environ.update(RUFLUENT_BACKGROUND_TEST="1", SLINT_BACKEND="winit-skia-software")
subprocess.run(["node","reference/locale-data.cjs"], cwd=repo, check=True, timeout=40)
scores = []
regions = [(36, 14, 180, 44), (104, 56, 210, 76), (104, 76, 210, 96)]
regions.extend((284, y, 530, y+20) for y in (18, 38, 58))
for top in (110, 234):
    for offset, height in ((0, 33), (33, 45), (78, 45)):
        for x in (16, 192, 368):
            regions.append((x, top+offset, x+176, top+offset+height))

regions.extend([(50,372,230,408), (24,414,230,434)])
regions.extend([(315,370,474,414), (284,414,474,454)])
regions.extend([(16,470,220,514), (16,514,256,554), (280,470,436,514), (280,514,472,534)])
regions.extend([(50,580,210,624), (24,624,220,644), (24,664,220,684), (50,684,156,728)])
for percent in (100, 125, 150):
    scale = percent / 100
    os.environ["SLINT_SCALE_FACTOR"] = str(scale)
    output = repo / f".local/locale-data-{percent}.png"
    run_hidden(repo / ".local/text-cargo/debug/locale-probe.exe", output, "data")
    size = tuple(map(int, output.with_suffix(".size").read_text().split()))
    assert size[0] == round(560*scale) and abs(size[1]-750*scale)<=0.5, size
    with Image.frombytes("RGBA", size, output.with_suffix(".rgba").read_bytes()) as image:
        image.save(output)
        with Image.open(repo / f".local/locale-react-{percent}.png") as ref:
            assert ref.width == size[0] and abs(ref.height-size[1])<=1
            # Both wrapped blocks must contain two lines with matching ink bounds.
            blank = tuple(round(n*scale) for n in (24,644,280,664))
            for sample in (image,ref):
                assert sample.crop(blank).convert("L").getextrema()==(255,255), (percent,blank)
            def lines(image):
                pixels = np.asarray(image.convert("L"))
                block = pixels[round(370*scale):round(465*scale),round(315*scale):]
                ys = np.flatnonzero((block < 180).any(axis=1))
                bands = np.split(ys, np.flatnonzero(np.diff(ys)>1)+1)
                assert len(bands)==4, (percent, bands)
                return np.array([(band[0],band[-1],np.where(block[band]<180)[1].max()) for band in bands])
            actual, expected = lines(image), lines(ref)
            assert np.abs(actual-expected).max()<=1, (percent,actual,expected)
            diff = np.abs(np.asarray(ref.convert("RGB"),float)[:size[1]] - np.asarray(image.convert("RGB"),float))
        ink = image.convert("L").point(lambda v: 255 if v < 180 else 0)
        for rect in [(16,12,272,44),(56,44,272,100)]:
            x,y,right,bottom = (round(v*scale) for v in rect)
            scores.append((percent,*rect,round(float(diff[y:bottom,x:right].mean()),4)))
        for rect in regions:
            box = tuple(round(v*scale) for v in rect)
            x,y,right,bottom = box
            scores.append((percent,*rect,round(float(diff[y:bottom,x:right].mean()),4)))
            crop = ink.crop(box)
            bounds = crop.getbbox()
            assert bounds, (percent, rect, "empty")
            l,t,r,b = bounds
            assert min(l,t,crop.width-r,crop.height-b) > 0, (percent, rect, bounds)
    print(percent, len(regions), "nonempty regions with clear margins")

with (repo / ".local/locale-data-scores.csv").open("w",newline="",encoding="utf8") as f:
    writer = csv.writer(f)
    writer.writerow(["percent","x","y","right","bottom","rgb_mae"])
    writer.writerows(scores)
print("Worst regions",sorted(scores,key=lambda row:-row[-1])[:5])
assert len(scores)==114 and all(row[-1]<10 for row in scores)
