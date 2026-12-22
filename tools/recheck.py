"""Run independent native comparison suites serially against existing Web captures."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from evidence import digest


DUAL = {
    "cards": ["cards"],
    "split": ["split_button"],
    "compound": ["compound"],
    "toggle": ["toggle"],
    "menus": ["menu", "menu_keys", "menu_button", "groups", "menu_choices"],
    "selection": ["menu_advanced " + mode for mode in ("nested", "controlled", "locked", "local")],
    "fields": ["relations", "field", "field_links", "checkbox_field binary", "checkbox_field mixed"],
    "forms": ["labels", "label_association", "choices", "switch", "radio_group", "progress"],
    "type": ["typography", "typography text", "foundations", "divider"],
    "badges": ["badge", "avatar", "avatar_icon", "counter_badge"],
    "presence": ["presence_badge", "presence_slot", "presence_updates"],
    "navigation": ["tabs", "breadcrumb", "accordion", "accordion multiple", "accordion_motion"],
    "overlays": ["dialog", "drawer", "popover"],
    "models": ["events", "contracts"],
}
SINGLE = {
    "controls": ["sizes", "sizes --fields", "appearances", "field_appearances", "icons", "names"],
    "metrics": ["font_weight"],
    "painting": ["paint", "paint --border", "check_stroke", "curved_stroke", "round_fill", "inline_widths"],
    "input": ["keys", "select_tab", "popup", "editor", "context"],
    "themes": ["themes", "contrast", "locales"],
}


def commands(group, cli, renderer):
    if group == "keyboard":
        for control in ("button", "input", "select"):
            for engine in ("quickjs", "v8"):
                yield ["keyboard", "--cli", cli, "--ruvis", renderer, "--control", control, "--engine", engine]
        return
    for item in DUAL.get(group) or SINGLE[group]:
        name, *args = item.split()
        for engine in (["quickjs", "v8"] if group in DUAL else [None]):
            yield [name, cli, renderer, *([engine] if engine else []), *args]
    if group == "controls":
        yield ["field_ink"]
    if group == "cards":
        yield ["card_pixels"]
    if group == "fields":
        yield ["checkbox_samples"]
    if group == "badges":
        yield ["badge_edges"]
        yield ["avatar_edges"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("renderer", type=Path)
    parser.add_argument("group", choices=[*DUAL, *SINGLE, "keyboard"])
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    cli = str(args.cli.resolve(strict=True))
    renderer = str(args.renderer.resolve(strict=True))
    root = Path(".local/recheck") / args.group
    root.mkdir(parents=True, exist_ok=True)
    report = {"cli": digest(Path(cli)), "runs": [], "complete": False}
    target = root / "summary.json"
    env = dict(os.environ, CARGO_NET_OFFLINE="true", RUFLUENT_REUSE_PREVIEW="1")
    # Direct replays require a compiled application. Shared hosts read a fresh IR on stdin.
    env["RUVUE_DEV_HOST"] = "off"
    env["RUVUE_CACHE_DIR"] = str(Path("target/ruvue").resolve())
    def save():
        target.write_bytes(json.dumps(report, indent=2).encode())
    save()
    for index, (name, *params) in enumerate(commands(args.group, cli, renderer)):
        script = Path("tools") / (name + ".py")
        if digest(Path(cli)) != report["cli"]:
            raise RuntimeError("CLI changed during replay")
        result = subprocess.run([sys.executable, str(script), *params], env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        log = root / f"{index:02}-{name}.log"
        log.write_bytes(result.stdout)
        report["runs"].append(dict(tool=name, args=params, exit=result.returncode, log=log.name))
        save()
        print(log.name, result.returncode, result.stdout.decode(errors="replace")[-180:], flush=True)
    report["complete"] = True
    save()
    return int(any(item["exit"] for item in report["runs"]))


if __name__ == "__main__":
    sys.exit(main())
