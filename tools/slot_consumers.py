"""Index literal Rufluent slot outlets and consumer bindings. No runtime pass is inferred."""
from collections import defaultdict
from html.parser import HTMLParser
import json
import re

from slot_inventory import ROOT, inventory


ATTR = re.compile(r"""([^\s="'<>/]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?""")
VOID = set("area base br col embed hr img input link meta param source track wbr".split())


class Template(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.stack = []
        self.outlets = defaultdict(list)
        self.bindings = defaultdict(list)
        self.feed(source)
        self.close()
        if self.stack:
            raise ValueError(f"Unclosed tags {self.stack}")

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            return
        raw = self.get_starttag_text()
        name = re.match(r"<([^\s/>]+)", raw)[1]
        # HTMLParser folds case, but slot and component names are case sensitive.
        keys = [m[1] for m in ATTR.finditer(raw[len(name)+1:])]
        if [k.lower() for k in keys] != [k for k, _ in attrs]:
            raise ValueError(f"Ambiguous attributes at {self.getpos()}: {raw}")
        line = self.getpos()[0]
        if name == "slot":
            self.outlets[dict(attrs).get("name", "default")].append(line)
        for key in keys:
            if key.startswith(("#", "v-slot:")):
                owner = self.stack[-1] if name == "template" and self.stack else name
                slot = key.removeprefix("#").removeprefix("v-slot:")
                self.bindings[owner, "slot", slot].append(line)
            elif name.startswith("R"):
                attr = key.removeprefix("v-bind:").removeprefix(":")
                attr = re.sub(r"-([a-z])", lambda m: m[1].upper(), attr)
                self.bindings[name, "input", attr].append(line)
        if name not in VOID and not raw.endswith("/>"):
            self.stack.append(name)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag not in ("script", "style") and (not self.stack or self.stack.pop().lower() != tag):
            raise ValueError(f"Unexpected </{tag}> at {self.getpos()}")


def collect(root):
    data = inventory(root)
    entries = data["entries"]
    contracts = json.loads((root / "docs/contracts.json").read_bytes())["components"]
    uses = defaultdict(list)
    for area in ("examples", "apps"):
        for path in sorted((root / area).glob("*/src/**/*.rv")):
            try:
                template = Template(path.read_text(encoding="utf-8"))
            except ValueError as exc:
                raise ValueError(f"{path}: {exc}") from exc
            for key, lines in template.bindings.items():
                uses[key].append(dict(file=path.relative_to(root).as_posix(), lines=lines))
    rows = []
    for component, entry in entries.items():
        if not entry.get("sameSlot") and not entry.get("sameInput"):
            continue
        source = contracts[component]["source"]
        template = Template((root / source).read_text(encoding="utf-8"))
        for kind, group in (("slot", "sameSlot"), ("input", "sameInput")):
            for name in entry[group]:
                item = dict(component=component, kind=kind, name=name, source=source,
                            consumers=uses[component, kind, name])
                if kind == "slot":
                    if not template.outlets.get(name):
                        raise ValueError(f"No outlet for {component}.{name}")
                    item["outlets"] = template.outlets[name]
                else:
                    item["input"] = contracts[component]["inputs"][name]
                rows.append(item)
    return rows


if __name__ == "__main__":
    print(json.dumps(collect(ROOT), indent=2))
