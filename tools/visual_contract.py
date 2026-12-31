"""Portable Chrome baselines. Only the explicit authoring path writes manifests."""
import hashlib
import json
from pathlib import Path
import re

from PIL import Image, ImageFont

SCHEMA = "ru-visual-v1"
FONT = "visual/fonts/InterVariable.ttf"
LICENSE = "visual/fonts/Inter-LICENSE"
FAMILY = "Inter Variable"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode()


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate manifest key {key}")
        result[key] = value
    return result


def checked(root, name):
    if not re.fullmatch(r"[\w.-]+(?:/[\w.-]+)*", name) or any(
            part in (".", "..") for part in name.split("/")):
        raise ValueError(f"Invalid relative path {name}")
    path = root / name
    if not path.is_file() or path.resolve() != root.resolve() / name:
        raise ValueError(f"Missing or redirected baseline file {name}")
    return path


def inventory(tools, sources, states, environment):
    if not states or any(not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", key) for key in states):
        raise ValueError("Expected stable case IDs")
    if not sources:
        raise ValueError("Missing reference sources")
    hashes = {}
    for name in sorted({*sources, FONT, LICENSE}):
        path = checked(tools, name)
        # Reference sources are UTF-8 text. Git may check them out with CRLF.
        hashes[name] = digest(path) if name == FONT else hashlib.sha256(
            path.read_text(encoding="utf8").encode()).hexdigest()
    if ImageFont.truetype(str(tools / FONT), 16).getname()[0] != FAMILY:
        raise ValueError("Unexpected font family")
    if not all(isinstance(environment.get(k), str) and environment[k].strip()
               for k in ("chrome", "profile", "platform")):
        raise ValueError("Missing browser identity")
    if environment.get("fonts") != {FAMILY: hashes[FONT]}:
        raise ValueError("Font identity mismatch")
    if re.search(rb'(?:"/|[a-zA-Z]:[/\\]|\\\\)', encoded(environment)):
        raise ValueError("Non-portable environment")
    for key, row in states.items():
        if not all(type(row.get(k)) is int and row[k] > 0 for k in ("width", "height")):
            raise ValueError(f"Missing viewport for {key}")
        if type(row.get("scale")) not in (float, int) or row["scale"] <= 0 or not row.get("states"):
            raise ValueError(f"Invalid scale or empty state table for {key}")
        names = [s["id"] for s in row["states"]]
        if len(set(names)) != len(names) or not all(re.fullmatch(r"[a-z0-9_-]+", s) for s in names):
            raise ValueError(f"Invalid frame IDs for {key}")
    inputs = dict(sources=hashes, table=states, environment=environment)
    return dict(schema=SCHEMA, cases=list(states), inputsSha256=hashlib.sha256(encoded(inputs)).hexdigest(),
                **inputs)


def frames(root, states, records=()):
    result = {}
    for key, case in states.items():
        size = tuple(round(case[k] * case["scale"]) for k in ("width", "height"))
        for state in case["states"]:
            name = f"{key}/{state['id']}.png"
            path = checked(root, name)
            with Image.open(path) as image:
                if image.format != "PNG" or image.size != size or image.n_frames != 1:
                    raise ValueError(f"Incorrect frame {name}")
                image.verify()
            result[name] = digest(path)
    for name in records:
        result[name] = digest(checked(root, name))
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*")
              if p.is_file() and p != root / "manifest.json"}
    if actual != set(result):
        raise ValueError(f"Unexpected reference files {actual ^ set(result)}")
    return result


def seal(root, tools, sources, states, environment, records=()):
    manifest = inventory(tools, sources, states, environment)
    manifest["files"] = frames(root, states, records)
    with (root / "manifest.json").open("x", encoding="utf8", newline="\n") as out:
        json.dump(manifest, out, ensure_ascii=False, indent=2)
        out.write("\n")


def verify(root, tools, sources, states, environment, records=()):
    manifest = json.loads(checked(root, "manifest.json").read_text("utf8"), object_pairs_hook=unique)
    expected = inventory(tools, sources, states, environment)
    for key, value in expected.items():
        if manifest.get(key) != value:
            raise ValueError(f"Stale visual baseline field {key}")
    if manifest.get("files") != frames(root, states, records):
        raise ValueError("Reference image digest mismatch")
    return manifest
